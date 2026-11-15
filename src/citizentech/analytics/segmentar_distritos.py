"""Segmentação (K-Means) do CONTEXTO SOCIAL dos distritos de São Paulo.

Descritivo: agrupa distritos com perfil social e populacional parecido. NÃO prevê lucro,
faturamento nem sucesso comercial, e não usa pontos comerciais.
Fonte: mart.perfil_socioeconomico_distritos + área de core.distritos (se a geometria estiver carregada).
Saída: data/exports/ml_v1/clusters_distritos.parquet e ml_metadata.json (fora do Git).

Uso (na raiz):  python -u src/citizentech/analytics/segmentar_distritos.py
Requer: scikit-learn e o banco rodando.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "data" / "exports" / "ml_v1"
FEATURES = ["log_populacao", "hab_por_domicilio", "log_renda", "pct_ipvs_alta_muito_alta", "log_densidade"]
KS = range(3, 9)  # K=2 quase sempre vence por silhouette e interpreta pouco; 3 a 8 é uma escolha declarada
N_RESAMPLES, FRACTION, SEED = 50, 0.8, 42
STABILITY_LOW = 0.6  # limiar arbitrário, declarado como tal
MIN_GROUP = 3  # grupo com menos distritos que isso na 1ª passada é tratado como atípico (limiar declarado)

SQL = """
SELECT p.cd_dist, p.nm_dist,
       p.populacao_censo_2022 AS populacao, p.domicilios_censo_2022 AS domicilios,
       p.renda_media_responsavel_2022 AS renda_media_responsavel,
       p.pct_ipvs_alta_muito_alta, a.area_km2
FROM mart.perfil_socioeconomico_distritos p
LEFT JOIN (SELECT cd_dist, ST_Area(ST_Transform(geom, 31983)) / 1e6 AS area_km2
           FROM core.distritos WHERE geom IS NOT NULL) a USING (cd_dist)
ORDER BY p.cd_dist
"""


def build_features(df: pd.DataFrame):
    """Monta as variáveis. Distrito com variável ausente fica de fora (nada é imputado)."""
    num = {c: pd.to_numeric(df[c], errors="raise") for c in
           ["populacao", "domicilios", "renda_media_responsavel", "pct_ipvs_alta_muito_alta", "area_km2"]}
    pop = num["populacao"].where(num["populacao"] > 0)
    out = df[["cd_dist", "nm_dist"]].copy()
    out["log_populacao"] = np.log(pop)
    out["hab_por_domicilio"] = pop / num["domicilios"].where(num["domicilios"] > 0)
    out["log_renda"] = np.log(num["renda_media_responsavel"].where(num["renda_media_responsavel"] > 0))
    out["pct_ipvs_alta_muito_alta"] = num["pct_ipvs_alta_muito_alta"]
    out["log_densidade"] = np.log(pop / num["area_km2"].where(num["area_km2"] > 0))
    for k in ("populacao", "domicilios", "renda_media_responsavel", "area_km2"):
        out[k] = num[k]
    usadas = [f for f in FEATURES if out[f].notna().any()]  # descarta variável inteira ausente (ex.: sem geometria)
    completo = out[usadas].notna().all(axis=1)
    return out, usadas, completo


def stability(X: np.ndarray, k: int, full_labels: np.ndarray) -> float:
    """Índice de Rand ajustado médio entre o agrupamento completo e agrupamentos em 80% dos distritos."""
    rng = np.random.default_rng(SEED)
    n, aris = len(X), []
    for r in range(N_RESAMPLES):
        idx = rng.choice(n, int(FRACTION * n), replace=False)
        km = KMeans(n_clusters=k, n_init=10, random_state=r).fit(X[idx])
        aris.append(adjusted_rand_score(full_labels, km.predict(X)))
    return float(np.mean(aris))


def segment(X: np.ndarray, ks=KS):
    """Avalia os K dados; escolhe o de maior silhouette. Devolve a tabela de avaliação e o ajuste escolhido."""
    rows, fits = [], {}
    for k in ks:
        km = KMeans(n_clusters=k, n_init=20, random_state=SEED).fit(X)
        fits[k] = km
        rows.append({"k": k, "silhouette": float(silhouette_score(X, km.labels_)),
                     "davies_bouldin": float(davies_bouldin_score(X, km.labels_)),
                     "estabilidade_ari": stability(X, k, km.labels_),
                     "menor_grupo": int(np.bincount(km.labels_).min())})
    table = pd.DataFrame(rows)
    best = int(table.loc[table["silhouette"].idxmax(), "k"])
    return table, best, fits[best]


def engine():
    load_dotenv(ROOT / ".env")
    url = URL.create("postgresql+psycopg", username=os.environ["POSTGRES_USER"],
                     password=os.environ["POSTGRES_PASSWORD"], host="127.0.0.1",
                     port=int(os.environ.get("POSTGRES_PORT", "5432")), database=os.environ["POSTGRES_DB"])
    return create_engine(url)


def main() -> None:
    with engine().connect() as con:
        df = pd.read_sql(text(SQL), con)
    feats, usadas, completo = build_features(df)
    excluidos = feats.loc[~completo, ["cd_dist", "nm_dist"]].to_dict("records")
    if completo.sum() < 30:
        raise SystemExit(f"apenas {int(completo.sum())} distritos completos; não vou agrupar")
    base_all = feats[completo].reset_index(drop=True)

    # 1ª passada (K=3..8): grupos com menos de MIN_GROUP distritos são atípicos, não segmentos
    X0 = StandardScaler().fit_transform(base_all[usadas].to_numpy())
    _, _, km0 = segment(X0, KS)
    tamanhos = np.bincount(km0.labels_)
    pequenos = np.where(tamanhos < MIN_GROUP)[0]
    atipicos = base_all[np.isin(km0.labels_, pequenos)][["cd_dist", "nm_dist"]]
    base = base_all[~base_all["cd_dist"].isin(atipicos["cd_dist"])].reset_index(drop=True)

    # 2ª passada, sem os atípicos (K=2..6)
    X = StandardScaler().fit_transform(base[usadas].to_numpy())
    table, k, km = segment(X, range(2, 7))

    # rótulos numéricos ordenados pela renda mediana do grupo (só para leitura; o significado vem do perfil)
    ordem = base.assign(c=km.labels_).groupby("c")["renda_media_responsavel"].median().sort_values().index
    remap = {old: new for new, old in enumerate(ordem)}
    base["cluster"] = [remap[c] for c in km.labels_]
    pcs = PCA(n_components=2, random_state=SEED).fit(X)
    base[["pc1", "pc2"]] = pcs.transform(X)

    cols = ["populacao", "domicilios", "renda_media_responsavel", "pct_ipvs_alta_muito_alta", "hab_por_domicilio"]
    cols += ["area_km2"] if "log_densidade" in usadas else []
    perfil = base.groupby("cluster")[cols].median().round(2)
    perfil["distritos"] = base.groupby("cluster").size()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    keep = list(dict.fromkeys(["cd_dist", "nm_dist", "cluster", *cols, *usadas, "pc1", "pc2"]))
    atip = base_all[base_all["cd_dist"].isin(atipicos["cd_dist"])].copy()
    atip["cluster"] = -1  # -1 = atípico, fora do agrupamento
    pd.concat([base, atip], ignore_index=True)[keep].to_parquet(
        OUT_DIR / "clusters_distritos.parquet", index=False)
    meta = {
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fonte": "mart.perfil_socioeconomico_distritos (+ area de core.distritos)",
        "variaveis_usadas": usadas, "k_escolhido": k,
        "criterio": "maior silhouette na 2a passada (K=2..6), depois de retirar os atipicos",
        "criterio_atipico": f"grupo com menos de {MIN_GROUP} distritos no K escolhido na 1a passada (K=3..8)",
        "avaliacao_por_k": table.round(4).to_dict("records"),
        "estabilidade_baixa": bool(table.loc[table["k"] == k, "estabilidade_ari"].iloc[0] < STABILITY_LOW),
        "limiar_estabilidade_arbitrario": STABILITY_LOW,
        "distritos_agrupados": int(len(base)), "distritos_excluidos_por_dado_ausente": excluidos,
        "distritos_atipicos_fora_do_agrupamento": atipicos.to_dict("records"),
        "perfil_mediano_por_grupo": perfil.reset_index().to_dict("records"),
        "variancia_explicada_pca_2d": round(float(pcs.explained_variance_ratio_.sum()), 4),
        "limitacoes": [
            "Segmentação descritiva do contexto social; não prevê lucro, demanda nem sucesso comercial.",
            "96 distritos é amostra pequena: grupos podem ser instáveis (ver estabilidade_ari).",
            "Renda é o rendimento médio do RESPONSÁVEL pelo domicílio (V06004), não renda per capita.",
            "O IPVS classifica só parte da população censitária.",
            "Os números dos grupos são só ordem de leitura; o significado vem do perfil mediano.",
            "Distritos em grupos com menos de 3 membros na 1a passada foram tratados como atipicos (cluster -1).",
            "Silhouette modesta indica estrutura fraca: os grupos podem cortar um gradiente, nao tipos naturais.",
        ],
    }
    (OUT_DIR / "ml_metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    pd.set_option("display.width", 200)
    print("variáveis:", usadas)
    print("excluídos por dado ausente:", excluidos)
    print("atípicos (fora do agrupamento):", atipicos["nm_dist"].tolist())
    print("\navaliação por K:\n", table.round(3).to_string(index=False))
    print(f"\nK escolhido: {k} | estabilidade baixa? {meta['estabilidade_baixa']}")
    print("\nperfil mediano por grupo (ordenado por renda):\n", perfil.to_string())
    print("\nexemplos por grupo:")
    for c, g in base.groupby("cluster"):
        print(f"  grupo {c}: {', '.join(g['nm_dist'].head(8))}")


if __name__ == "__main__":
    main()
