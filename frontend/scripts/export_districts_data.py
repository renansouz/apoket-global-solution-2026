#!/usr/bin/env python3
"""Gera frontend/public/data/districts.json com os indicadores dos 96 distritos.

Entradas (todas reais, nada digitado à mão):
  data/exports/etl_v1/distritos_eda_ml.parquet
  data/exports/etl_v1/oferta_categorias.parquet
  data/exports/etl_v1/observasampa_economia_historico.parquet
  data/exports/etl_v1/cobertura_fontes_distritos.parquet
  data/exports/etl_v1/manifesto.json
  models/apoket_v2/clusters_v2.parquet

Uso (na raiz do repositório):
    python3 frontend/scripts/export_districts_data.py
    python3 frontend/scripts/export_districts_data.py --categories pharmacy gym

Valores ausentes viram null (nunca 0). Inconsistências interrompem o script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ETL = ROOT / "data" / "exports" / "etl_v1"
CLUSTERS = ROOT / "models" / "apoket_v2" / "clusters_v2.parquet"
TARGET = ROOT / "frontend" / "public" / "data" / "districts.json"

# Só categorias verificadas contra /api/lupa/categorias.
DEFAULT_CATEGORIES = ["pharmacy", "gym"]
CODE_RE = re.compile(r"^\d{7,12}$")

FORMAL_FIELDS = [
    ("estabelecimentos_total", "estabelecimentos_formais_total", "ano_estabelecimentos_formais_total"),
    ("estabelecimentos_comercio", "estabelecimentos_formais_comercio", "ano_estabelecimentos_formais_comercio"),
    ("empregos_comercio", "empregos_formais_comercio", "ano_empregos_formais_comercio"),
    ("empregos_total", "empregos_formais_total", "ano_empregos_formais_total"),
]

OFERTA_FIELDS = {
    "pontos_mapeados": "pontos_mapeados",
    "pontos_confianca_alta": "pontos_confianca_alta",
    "pontos_confianca_baixa": "pontos_confianca_baixa",
    "pontos_por_10mil_habitantes": "por_10mil",
    "pontos_alta_confianca_por_10mil": "alta_confianca_por_10mil",
}

COBERTURA_FIELDS = [
    "pct_setores_com_populacao",
    "pontos_overture",
    "pontos_overture_alta_confianca",
    "pct_overture_confianca_alta",
    "pct_observasampa_valores_preenchidos",
]

CATALOG = [
    {"chave": "populacao", "rotulo": "População", "unidade": "habitantes", "fonte": "IBGE, Censo 2022", "periodo": 2022},
    {"chave": "domicilios", "rotulo": "Domicílios", "unidade": "domicílios", "fonte": "IBGE, Censo 2022", "periodo": 2022},
    {"chave": "renda_media_responsavel", "rotulo": "Rendimento médio do responsável", "unidade": "R$/mês", "fonte": "IBGE, Censo 2022", "periodo": 2022},
    {"chave": "ipvs.pct_alta_muito_alta", "rotulo": "População em vulnerabilidade alta ou muito alta (IPVS)", "unidade": "% da população", "fonte": "Índice Paulista de Vulnerabilidade Social (IPVS)", "periodo": None},
    {"chave": "comercial.pontos_mapeados", "rotulo": "Pontos comerciais mapeados", "unidade": "pontos", "fonte": "Overture Maps", "periodo": None},
    {"chave": "oferta.por_10mil", "rotulo": "Pontos mapeados por 10 mil habitantes", "unidade": "pontos/10 mil hab.", "fonte": "Overture Maps; IBGE, Censo 2022 (calculado na exportação)", "periodo": None},
    {"chave": "formal.*", "rotulo": "Estabelecimentos e empregos formais", "unidade": "unidades", "fonte": None, "periodo": None},
]

AVISOS = [
    "Pontos mapeados não equivalem a estabelecimentos em funcionamento.",
    "Zero pontos mapeados não prova ausência de concorrência.",
    "Não há dados de faturamento (receita) nesta base.",
    "O score de triagem por categoria ainda não foi exportado para os 96 distritos; ele só aparece nas respostas da Lupa.",
]


def fail(message: str) -> None:
    print(f"ERRO: {message}", file=sys.stderr)
    raise SystemExit(1)


def clean(value):
    """Converte para tipos JSON; ausente (NaN/NA/None) vira None. Nunca vira 0."""
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return round(value, 4)
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_codes(df: pd.DataFrame, label: str) -> pd.DataFrame:
    if "cd_dist" not in df.columns:
        fail(f"{label}: coluna cd_dist ausente")
    df = df.copy()
    df["cd_dist"] = df["cd_dist"].astype(str).str.strip()
    bad = [c for c in df["cd_dist"].unique() if not CODE_RE.match(c)]
    if bad:
        fail(f"{label}: códigos distritais inválidos: {bad[:5]}")
    return df


def by_code(df: pd.DataFrame) -> dict:
    return {str(rec["cd_dist"]): rec for rec in df.to_dict("records")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--categories", nargs="+", default=DEFAULT_CATEGORIES, help="categorias de oferta a exportar")
    args = parser.parse_args()

    files = {
        "eda": ETL / "distritos_eda_ml.parquet",
        "oferta": ETL / "oferta_categorias.parquet",
        "hist": ETL / "observasampa_economia_historico.parquet",
        "cobertura": ETL / "cobertura_fontes_distritos.parquet",
        "manifesto": ETL / "manifesto.json",
        "clusters": CLUSTERS,
    }
    for label, path in files.items():
        if not path.exists():
            fail(f"arquivo não encontrado ({label}): {path}")

    manifest = json.loads(files["manifesto"].read_text(encoding="utf-8"))
    eda = read_codes(pd.read_parquet(files["eda"]), "distritos_eda_ml")
    oferta = read_codes(pd.read_parquet(files["oferta"]), "oferta_categorias")
    hist = read_codes(pd.read_parquet(files["hist"]), "observasampa_economia_historico")
    cobertura = read_codes(pd.read_parquet(files["cobertura"]), "cobertura_fontes_distritos")
    clusters = read_codes(pd.read_parquet(files["clusters"]), "clusters_v2")

    codes = sorted(eda["cd_dist"].unique())
    if len(codes) != 96 or eda["cd_dist"].duplicated().any():
        fail(f"distritos_eda_ml deveria ter 96 distritos únicos; tem {len(codes)}")
    for label, frame in (("cobertura", cobertura), ("clusters", clusters)):
        if set(frame["cd_dist"]) != set(codes) or frame["cd_dist"].duplicated().any():
            fail(f"{label}: o conjunto de distritos difere de distritos_eda_ml")
    extra_hist = set(hist["cd_dist"]) - set(codes)
    if extra_hist:
        fail(f"histórico com distritos fora da lista oficial: {sorted(extra_hist)[:5]}")

    eda_by = by_code(eda)
    cob_by = by_code(cobertura)
    clu_by = by_code(clusters)
    pop_total = int(eda["populacao_censo_2022"].sum())

    # ---------- oferta por categoria ----------
    found_categories = set(oferta["categoria"].unique())
    missing_categories = [c for c in args.categories if c not in found_categories]
    if missing_categories:
        print(f"Aviso: categorias ausentes em oferta_categorias: {missing_categories}")
    sub = oferta[oferta["categoria"].isin(args.categories)].copy()
    if sub.duplicated(["cd_dist", "categoria", "nivel_categoria"]).any():
        fail("oferta_categorias tem linhas duplicadas para (distrito, categoria, nível)")
    group = ["categoria", "nivel_categoria"]
    sub["posicao"] = sub.groupby(group)["pontos_por_10mil_habitantes"].rank(method="min", ascending=True)
    sub["total_com_dado"] = sub.groupby(group)["pontos_por_10mil_habitantes"].transform("count")

    oferta_by_district: dict = {code: {} for code in codes}
    for rec in sub.to_dict("records"):
        entry = {out: clean(rec[src]) for src, out in OFERTA_FIELDS.items()}
        posicao = clean(rec["posicao"])
        entry["posicao_por_10mil_crescente"] = int(posicao) if posicao is not None else None
        entry["total_com_dado"] = clean(rec["total_com_dado"])
        oferta_by_district[str(rec["cd_dist"])].setdefault(rec["categoria"], {})[rec["nivel_categoria"]] = entry

    municipal: dict = {}
    for (categoria, nivel), g in sub.groupby(group):
        pontos = int(g["pontos_mapeados"].sum())
        municipal.setdefault(categoria, {})[nivel] = {
            "pontos_mapeados": pontos,
            "por_10mil": round(pontos / pop_total * 10000, 4),
            "distritos_com_dado": int(g["cd_dist"].nunique()),
        }
        if int(g["cd_dist"].nunique()) != 96:
            print(f"Aviso: {categoria}/{nivel} tem dados para {g['cd_dist'].nunique()} de 96 distritos")

    # ---------- histórico ObservaSampa ----------
    indicator_names: dict = {}
    for codigo, g in hist.groupby("codigo_indicador"):
        unique_names = sorted(set(map(str, g["nome_indicador"])))
        if len(unique_names) > 1:
            print(f"Aviso: indicador {codigo} com mais de um nome: {unique_names}")
        indicator_names[str(codigo)] = unique_names[0]
    periods = {
        str(codigo): sorted(int(p) for p in g["periodo"].unique())
        for codigo, g in hist.groupby("codigo_indicador")
    }
    series: dict = {code: {} for code in codes}
    ordered = hist.sort_values(["cd_dist", "codigo_indicador", "periodo"])
    for (code, codigo), g in ordered.groupby(["cd_dist", "codigo_indicador"]):
        series[str(code)][str(codigo)] = [[int(p), clean(v)] for p, v in zip(g["periodo"], g["valor"])]

    # ---------- distritos ----------
    districts = []
    for code in codes:
        e = eda_by[code]
        cob = cob_by[code]
        clu = clu_by[code]
        cluster_id = clean(clu["cluster"])
        districts.append(
            {
                "cd_dist": code,
                "nm_dist": e["nm_dist"],
                "populacao": clean(e["populacao_censo_2022"]),
                "domicilios": clean(e["domicilios_censo_2022"]),
                "setores": clean(e["setores"]),
                "renda_media_responsavel": clean(e["renda_media_responsavel_2022"]),
                "ipvs": {
                    "pessoas_classificadas": clean(e["pessoas_classificadas_ipvs"]),
                    "pessoas_alta_muito_alta": clean(e["pessoas_alta_muito_alta"]),
                    "pct_alta_muito_alta": clean(e["pct_ipvs_alta_muito_alta"]),
                    "pct_media_alta_muito_alta": clean(e["pct_ipvs_media_alta_muito_alta"]),
                },
                "comercial": {
                    "pontos_mapeados": clean(e["pontos_comerciais_mapeados"]),
                    "pontos_confianca_alta": clean(e["pontos_comerciais_confianca_alta"]),
                },
                "formal": {
                    key: {"valor": clean(e[value_col]), "ano": clean(e[year_col])}
                    for key, value_col, year_col in FORMAL_FIELDS
                },
                "cluster": {
                    "id": int(cluster_id) if cluster_id is not None else None,
                    "caracteristicas": {
                        "populacao": clean(clu["populacao_censo_2022"]),
                        "renda_media_responsavel": clean(clu["renda_media_responsavel_2022"]),
                        "ipvs_alto_pct": clean(clu["ipvs_alto_pct"]),
                        "oferta_10mil": clean(clu["oferta_10mil"]),
                        "diversidade_comercial": clean(clu["diversidade_comercial"]),
                    },
                },
                "oferta": oferta_by_district[code],
                "cobertura": {field: clean(cob[field]) for field in COBERTURA_FIELDS},
                "historico": series[code],
            }
        )

    document = {
        "meta": {
            "projeto": manifest.get("projeto"),
            "versao_etl": manifest.get("versao"),
            "gerado_em_etl_utc": manifest.get("gerado_em_utc"),
            "gerado_em_export_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "n_distritos": len(districts),
            "populacao_total_censo_2022": pop_total,
            "categorias_oferta": list(args.categories),
            "categorias_ausentes": missing_categories,
            "catalogo_indicadores": CATALOG,
            "indicadores_observasampa": indicator_names,
            "periodos_observasampa": periods,
            "ml": {
                "modelo": "APOKET ML v2 (agrupamento K-Means)",
                "arquivo_clusters": str(CLUSTERS.relative_to(ROOT)),
                "scores_por_categoria": None,
            },
            "avisos": AVISOS,
            "arquivos_de_origem": {
                str(path.relative_to(ROOT)): sha256(path) for path in files.values()
            },
        },
        "municipal": {"oferta": municipal},
        "distritos": districts,
    }

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(
        json.dumps(document, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
        encoding="utf-8",
    )

    cluster_counts = pd.Series([d["cluster"]["id"] for d in districts]).value_counts(dropna=False).to_dict()
    print(f"Gerado: {TARGET.relative_to(ROOT)} ({TARGET.stat().st_size / 1024:,.0f} kB)")
    print(f"  distritos: {len(districts)} | população total: {pop_total:,}")
    print(f"  categorias: {args.categories} | níveis: { {c: sorted(v) for c, v in municipal.items()} }")
    print(f"  clusters: {cluster_counts}")
    print(f"  histórico ObservaSampa: {indicator_names}")
    print(f"  períodos por indicador: {periods}")
    for categoria, niveis in municipal.items():
        for nivel, ref in niveis.items():
            print(f"  referência municipal {categoria}/{nivel}: {ref['por_10mil']} pontos/10 mil hab. ({ref['pontos_mapeados']} pontos)")


if __name__ == "__main__":
    main()
