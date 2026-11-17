"""APOKET — ML territorial + diagnóstico comercial + PostGIS.

Treinar:
 python src/citizentech/ml/apoket_ml.py treinar

Recomendar:
 python src/citizentech/ml/apoket_ml.py recomendar --nivel taxonomia --categoria gym

Avaliar ponto:
 python src/citizentech/ml/apoket_ml.py ponto --lat LAT --lon LON --nivel taxonomia --categoria gym
"""

import argparse
import hashlib
import io
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.impute import SimpleImputer
from sklearn.metrics import (adjusted_rand_score, calinski_harabasz_score,
                             davies_bouldin_score, silhouette_score)
from sklearn.preprocessing import RobustScaler

try:
    from sklearn.cluster import HDBSCAN
except ImportError:
    HDBSCAN = None


ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data/exports/etl_v1"
PROCESSED = ROOT / "data/processed/ml"
MODELS = ROOT / "models/apoket_v1"
REPORTS = ROOT / "reports/ml"

SEED = 42

FONTES = {
    "perfil": "distritos_eda_ml.parquet",
    "oferta": "oferta_categorias.parquet",
    "historico": "observasampa_economia_historico.parquet",
    "cobertura": "cobertura_fontes_distritos.parquet",
}

# Experimentos de ablação previstos na documentação.
EXPERIMENTOS = {
    "A": ["log_pop", "log_renda"],
    "B": ["log_pop", "log_renda", "ipvs_alto_pct"],
    "C": [
        "log_pop",
        "log_renda",
        "ipvs_alto_pct",
        "participacao_empregos_comercio",
    ],
    "D": [
        "log_pop",
        "log_renda",
        "ipvs_alto_pct",
        "participacao_empregos_comercio",
        "oferta_10mil",
        "diversidade_comercial",
    ],
}


def garantir_pastas():
    for pasta in (PROCESSED, MODELS, REPORTS):
        pasta.mkdir(parents=True, exist_ok=True)


def carregar():
    bases = {}

    for nome, arquivo in FONTES.items():
        caminho = RAW / arquivo

        if not caminho.is_file():
            raise FileNotFoundError(caminho)

        bases[nome] = pd.read_parquet(caminho)

        bases[nome]["cd_dist"] = (
            bases[nome]["cd_dist"].astype("string").str.strip()
        )

    return bases


def hashes_fontes():
    resultado = {}

    for nome, arquivo in FONTES.items():
        caminho = RAW / arquivo
        h = hashlib.sha256()

        with caminho.open("rb") as f:
            for bloco in iter(lambda: f.read(1024 * 1024), b""):
                h.update(bloco)

        resultado[nome] = {
            "arquivo": arquivo,
            "sha256": h.hexdigest(),
        }

    return resultado


def numerico(serie):
    return pd.to_numeric(
        serie, errors="coerce"
    ).astype("float64")


def montar_features():
    bases = carregar()

    perfil = bases["perfil"].copy()
    oferta = bases["oferta"].copy()
    historico = bases["historico"].copy()

    if len(perfil) != 96 or perfil.cd_dist.nunique() != 96:
        raise ValueError("Esperados 96 distritos únicos no perfil.")

    if perfil.cd_dist.isna().any():
        raise ValueError("Identificadores distritais ausentes.")

    if len(oferta) != 148704:
        raise ValueError("Quantidade de linhas de oferta divergente.")

    chave = ["cd_dist", "nivel_categoria", "categoria"]

    if oferta.duplicated(chave).any():
        raise ValueError("Combinações comerciais duplicadas.")

    if len(historico) != 6144:
        raise ValueError("Histórico ObservaSampa divergente.")

    oferta["nivel_categoria"] = (
        oferta.nivel_categoria.astype("string").str.strip()
    )

    oferta["categoria"] = (
        oferta.categoria.astype("string").str.strip()
    )

    for coluna in ("pontos_mapeados", "pontos_confianca_alta"):
        oferta[coluna] = numerico(oferta[coluna])

    if oferta[["pontos_mapeados", "pontos_confianca_alta"]].isna().any().any():
        raise ValueError("Há contagens comerciais inválidas.")

    basica = oferta[
        oferta.nivel_categoria == "basica"
    ].copy()

    taxonomia = oferta[
        oferta.nivel_categoria == "taxonomia"
    ].copy()

    for nivel, parte in (
        ("basica", basica),
        ("taxonomia", taxonomia),
    ):
        if int(parte.pontos_mapeados.sum()) != 483250:
            raise ValueError(f"Total Overture divergente: {nivel}")

    colunas = [
        "cd_dist", "nm_dist",
        "populacao_censo_2022",
        "domicilios_censo_2022",
        "renda_media_responsavel_2022",
        "pct_ipvs_alta_muito_alta",
        "pontos_comerciais_mapeados",
        "empregos_formais_comercio",
        "empregos_formais_total",
        "estabelecimentos_formais_comercio",
        "estabelecimentos_formais_total",
    ]

    faltantes = set(colunas) - set(perfil.columns)

    if faltantes:
        raise ValueError(f"Colunas ausentes: {faltantes}")

    df = perfil[colunas].copy()

    for coluna in colunas[2:]:
        df[coluna] = numerico(df[coluna])

    totais = basica.groupby("cd_dist", as_index=False).agg(
        pontos=("pontos_mapeados", "sum"),
        pontos_alta_confianca=("pontos_confianca_alta", "sum"),
    )

    df = df.merge(
        totais,
        on="cd_dist",
        validate="one_to_one",
    )

    if not np.allclose(
        df.pontos.to_numpy(),
        df.pontos_comerciais_mapeados.to_numpy(),
        equal_nan=False,
    ):
        raise ValueError("Totais Overture divergentes do perfil.")

    if not df.populacao_censo_2022.gt(0).all():
        raise ValueError("População inválida para taxas.")

    if not df.renda_media_responsavel_2022.ge(0).all():
        raise ValueError("Renda negativa ou ausente.")

    # Diversidade da distribuição de categorias básicas.
    mix = basica.merge(
        totais[["cd_dist", "pontos"]],
        on="cd_dist",
        validate="many_to_one",
    )

    mix["parcela_quadrada"] = np.where(
        mix.pontos > 0,
        (mix.pontos_mapeados / mix.pontos) ** 2,
        np.nan,
    )

    diversidade = mix.groupby("cd_dist", as_index=False).agg(
        categorias_presentes=(
            "pontos_mapeados",
            lambda s: int((s > 0).sum()),
        ),
        hhi=("parcela_quadrada", "sum"),
    )

    df = df.merge(
        diversidade,
        on="cd_dist",
        validate="one_to_one",
    )

    df["diversidade_comercial"] = 1 - df.hhi

    # Engenharia de variáveis.
    df["log_pop"] = np.log1p(df.populacao_censo_2022)
    df["log_renda"] = np.log1p(
        df.renda_media_responsavel_2022
    )

    df["ipvs_alto_pct"] = df.pct_ipvs_alta_muito_alta

    df["oferta_10mil"] = (
        df.pontos / df.populacao_censo_2022 * 10000
    )

    df["participacao_empregos_comercio"] = np.where(
        df.empregos_formais_total > 0,
        100 * df.empregos_formais_comercio
        / df.empregos_formais_total,
        np.nan,
    )

    df["pct_pontos_alta_confianca"] = np.where(
        df.pontos > 0,
        100 * df.pontos_alta_confianca / df.pontos,
        np.nan,
    )

    for experimento, atributos in EXPERIMENTOS.items():
        matriz = df[atributos].to_numpy(dtype="float64")

        # Não imputar infinito: seria erro estrutural.
        if np.isinf(matriz).any():
            raise ValueError(
                f"Infinito nas features do experimento {experimento}"
            )

        if any(df[coluna].notna().sum() == 0 for coluna in atributos):
            raise ValueError(
                f"Variável sem observações no experimento {experimento}"
            )

    if df.cd_dist.nunique() != 96 or len(df) != 96:
        raise ValueError("A matriz perdeu distritos.")

    return df.sort_values("cd_dist").reset_index(drop=True)


def preparar_x(df, atributos):
    X = df[atributos].to_numpy(dtype="float64")

    imputador = SimpleImputer(strategy="median")
    X_imputado = imputador.fit_transform(X)

    escalador = RobustScaler(
        quantile_range=(10, 90)
    )
    X_escalado = escalador.fit_transform(X_imputado)

    if not np.isfinite(X_escalado).all():
        raise ValueError("Matriz transformada possui valores inválidos.")

    return X_escalado, imputador, escalador


def ajustar(algoritmo, parametro, X, seed=SEED):
    if algoritmo == "KMeans":
        modelo = KMeans(
            n_clusters=parametro,
            n_init=20,
            random_state=seed,
            max_iter=500,
        )
    elif algoritmo == "Aglomerativo":
        modelo = AgglomerativeClustering(
            n_clusters=parametro,
            linkage="ward",
        )
    elif algoritmo == "HDBSCAN":
        if HDBSCAN is None:
            raise RuntimeError(
                "HDBSCAN indisponível no scikit-learn instalado."
            )

        modelo = HDBSCAN(
            min_cluster_size=parametro,
            min_samples=3,
            allow_single_cluster=False,
        )
    else:
        raise ValueError("Algoritmo desconhecido.")

    rotulos = modelo.fit_predict(X)
    return modelo, np.asarray(rotulos)


def avaliar(X, rotulos):
    validos = rotulos >= 0
    grupos = np.unique(rotulos[validos])

    ruido = int((~validos).sum())

    if (
        len(grupos) < 2
        or int(validos.sum()) <= len(grupos)
    ):
        return None

    x_validos = X[validos]
    y_validos = rotulos[validos]

    tamanhos = pd.Series(y_validos).value_counts()

    return {
        "silhouette": float(
            silhouette_score(x_validos, y_validos)
        ),
        "davies_bouldin": float(
            davies_bouldin_score(x_validos, y_validos)
        ),
        "calinski_harabasz": float(
            calinski_harabasz_score(x_validos, y_validos)
        ),
        "grupos": int(len(grupos)),
        "menor_grupo": int(tamanhos.min()),
        "ruido": ruido,
        "pct_ruido": float(ruido / len(rotulos) * 100),
    }


def estabilidade(X, rotulos, algoritmo, parametro):
    resultados = []

    for rodada in range(5):
        rng = np.random.default_rng(1000 + rodada)

        # Perturbação pequena no espaço transformado.
        ruido = rng.normal(
            0, 0.03, size=X.shape
        )

        _, novos_rotulos = ajustar(
            algoritmo,
            parametro,
            X + ruido,
            seed=SEED + rodada + 1,
        )

        resultados.append(
            adjusted_rand_score(rotulos, novos_rotulos)
        )

    return float(np.mean(resultados))


def treinar():
    garantir_pastas()

    df = montar_features()

    df.to_parquet(
        PROCESSED / "features_distritos.parquet",
        index=False,
    )

    print("[OK] Dataset preparado:", df.shape)
    print("[OK] 96 distritos preservados")

    resultados = []

    for experimento, atributos in EXPERIMENTOS.items():
        X, _, _ = preparar_x(df, atributos)

        configuracoes = [
            ("KMeans", k) for k in range(2, 9)
        ] + [
            ("Aglomerativo", k) for k in range(2, 9)
        ]

        if HDBSCAN is not None:
            configuracoes += [
                ("HDBSCAN", m) for m in (5, 8, 12)
            ]

        for algoritmo, parametro in configuracoes:
            registro = {
                "experimento": experimento,
                "algoritmo": algoritmo,
                "parametro": parametro,
                "n_atributos": len(atributos),
                "status": "INVALIDO",
            }

            try:
                _, rotulos = ajustar(
                    algoritmo, parametro, X
                )

                metricas = avaliar(X, rotulos)

                if metricas is None:
                    registro["observacao"] = (
                        "Não formou dois grupos avaliáveis."
                    )
                else:
                    registro.update(metricas)
                    registro["estabilidade_ari"] = estabilidade(
                        X, rotulos, algoritmo, parametro
                    )
                    registro["status"] = "AVALIADO"

            except Exception as exc:
                registro["observacao"] = str(exc)

            resultados.append(registro)

            print(
                experimento, algoritmo, parametro,
                registro["status"],
                round(registro.get("silhouette", -1), 3),
            )

    tabela = pd.DataFrame(resultados)

    tabela.to_csv(
        REPORTS / "experimentos.csv",
        index=False,
    )

    validos = tabela[
        tabela.status == "AVALIADO"
    ].copy()

    if validos.empty:
        raise RuntimeError(
            "Nenhum modelo produziu grupos avaliáveis."
        )

    # Limiares operacionais exploratórios, não universais.
    aprovaveis = validos[
        (validos.silhouette >= 0.10)
        & (validos.estabilidade_ari >= 0.65)
        & (validos.menor_grupo >= 3)
        & (validos.pct_ruido <= 10)
    ].copy()

    selecionado = None
    aprovado = False

    # Prioriza o experimento mais completo se ele for consistente.
    # Evita declarar vencedor por Silhouette de espaços distintos.
    for experimento in ("D", "C", "B", "A"):
        candidatos = aprovaveis[
            aprovaveis.experimento == experimento
        ]

        if not candidatos.empty:
            selecionado = candidatos.sort_values(
                [
                    "estabilidade_ari",
                    "silhouette",
                    "davies_bouldin",
                ],
                ascending=[False, False, True],
            ).iloc[0]
            aprovado = True
            break

    # Se nada passar, salva somente uma configuração exploratória.
    if selecionado is None:
        selecionado = validos.sort_values(
            ["estabilidade_ari", "silhouette"],
            ascending=[False, False],
        ).iloc[0]

    experimento = str(selecionado.experimento)
    algoritmo = str(selecionado.algoritmo)
    parametro = int(selecionado.parametro)

    atributos = EXPERIMENTOS[experimento]

    X, imputador, escalador = preparar_x(
        df, atributos
    )

    modelo, rotulos = ajustar(
        algoritmo, parametro, X
    )

    perfis = df[[
        "cd_dist",
        "nm_dist",
        "populacao_censo_2022",
        "renda_media_responsavel_2022",
        "ipvs_alto_pct",
        "oferta_10mil",
        "diversidade_comercial",
    ]].copy()

    perfis["cluster"] = rotulos

    perfis.to_parquet(
        MODELS / "clusters.parquet",
        index=False,
    )

    resumo_clusters = (
        perfis.groupby("cluster")
        .agg(
            distritos=("cd_dist", "count"),
            populacao_mediana=(
                "populacao_censo_2022", "median"
            ),
            renda_mediana=(
                "renda_media_responsavel_2022", "median"
            ),
            ipvs_mediana=("ipvs_alto_pct", "median"),
            oferta_mediana=("oferta_10mil", "median"),
        )
        .reset_index()
    )

    # Arquivo joblib: carregar somente se for de fonte confiável.
    joblib.dump({
        "algoritmo": algoritmo,
        "experimento": experimento,
        "atributos": atributos,
        "imputador": imputador,
        "escalador": escalador,
        "modelo": modelo,
    }, MODELS / "clustering.joblib")

    metadata = {
        "versao": "apoket_ml_v1",
        "gerado_em_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "status": (
            "candidato_aprovado_para_revisao"
            if aprovado
            else "exploratorio_nao_publicar"
        ),
        "algoritmo": algoritmo,
        "experimento": experimento,
        "parametro": parametro,
        "atributos": atributos,
        "seed": SEED,
        "n_distritos": 96,
        "metricas": {
            "silhouette": float(
                selecionado.silhouette
            ),
            "davies_bouldin": float(
                selecionado.davies_bouldin
            ),
            "calinski_harabasz": float(
                selecionado.calinski_harabasz
            ),
            "estabilidade_ari": float(
                selecionado.estabilidade_ari
            ),
            "menor_grupo": int(
                selecionado.menor_grupo
            ),
            "pct_ruido": float(
                selecionado.pct_ruido
            ),
        },
        "fontes_sha256": hashes_fontes(),
        "bibliotecas": {
            "scikit_learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
        },
        "avisos": [
            "Clusters não indicam qualidade comercial.",
            "Não é um modelo de lucro ou demanda.",
            "Dados econômicos encerrados em 2021.",
            "Censo 2022 e Overture possuem datas diferentes.",
            "A aprovação definitiva requer revisão humana.",
        ],
    }

    (MODELS / "metadata.json").write_text(
        json.dumps(
            metadata, ensure_ascii=False, indent=2
        ),
        encoding="utf-8",
    )

    relatorio = f"""# APOKET — Avaliação dos modelos ML v1

## Dados e unidade de análise

- 96 distritos administrativos.
- Fontes: IBGE, IPVS, ObservaSampa e Overture.
- Snapshot e SHA-256 registrados em metadata.json.
- Sem variável-alvo comprovada de sucesso comercial.

## Experimentos

A: IBGE.
B: IBGE + IPVS.
C: IBGE + IPVS + estrutura econômica.
D: IBGE + IPVS + estrutura econômica + Overture.

K-Means e Aglomerativo foram avaliados com 2 a 8 grupos.
HDBSCAN foi incluído quando disponível.

## Critérios

Silhouette, Davies–Bouldin, Calinski–Harabasz,
estabilidade ARI sob pequenas perturbações,
tamanho de grupos e proporção de ruído.

O score de seleção não compara diretamente
Silhouette entre conjuntos de atributos diferentes.
Há preferência pelo experimento mais completo
que atenda aos critérios operacionais.

## Configuração selecionada para revisão

- Experimento: {experimento}
- Algoritmo: {algoritmo}
- Parâmetro: {parametro}
- Silhouette: {float(selecionado.silhouette):.4f}
- Davies–Bouldin: {float(selecionado.davies_bouldin):.4f}
- Calinski–Harabasz: {float(selecionado.calinski_harabasz):.4f}
- Estabilidade ARI: {float(selecionado.estabilidade_ari):.4f}
- Menor grupo: {int(selecionado.menor_grupo)}
- Ruído: {float(selecionado.pct_ruido):.2f}%
- Status: {metadata['status']}

## Perfil dos agrupamentos

```text
{resumo_clusters.to_string(index=False)}
```

## Limitações

O ajuste usa os 96 distritos disponíveis, portanto
as métricas internas não representam validação
supervisionada nem generalização para novas cidades.

A numeração dos clusters é arbitrária.
Nenhum distrito é classificado como bom ou ruim.

A seleção é um candidato técnico, ainda sujeito
à interpretação e aprovação humana.

Os indicadores de diferentes anos não devem ser
descritos como uma fotografia única de 2026.

## Artefatos

- `data/processed/ml/features_distritos.parquet`
- `models/apoket_v1/clusters.parquet`
- `models/apoket_v1/clustering.joblib`
- `models/apoket_v1/metadata.json`
- `reports/ml/experimentos.csv`

O recomendador comercial permanece separado do
modelo de agrupamento e não prevê lucro.
"""

    (REPORTS / "diagnostico_modelo.md").write_text(
        relatorio,
        encoding="utf-8",
    )

    print("\\n=== RESULTADO DO TREINAMENTO ===")
    print("Experimento:", experimento)
    print("Algoritmo:", algoritmo)
    print("Parâmetro:", parametro)
    print("Silhouette:", round(float(
        selecionado.silhouette
    ), 4))
    print("Estabilidade ARI:", round(float(
        selecionado.estabilidade_ari
    ), 4))
    print("Status:", metadata["status"])
    print("\\nPerfis encontrados:")
    print(resumo_clusters.to_string(index=False))

    return tabela, perfis, metadata


def recomendacoes(nivel, categoria, top=10, pop_min=30000):
    if nivel not in ("basica", "taxonomia"):
        raise ValueError("Nível deve ser basica ou taxonomia.")

    df = montar_features()
    oferta = carregar()["oferta"].copy()

    oferta["nivel_categoria"] = (
        oferta.nivel_categoria.astype("string").str.strip()
    )
    oferta["categoria"] = (
        oferta.categoria.astype("string").str.strip()
    )

    categoria = categoria.strip()

    parte = oferta[
        (oferta.nivel_categoria == nivel)
        & (oferta.categoria == categoria)
    ].copy()

    if parte.empty:
        exemplos = (
            oferta[
                oferta.nivel_categoria == nivel
            ].categoria.dropna().unique()[:15]
        )
        raise ValueError(
            f"Categoria não encontrada: {categoria}. "
            f"Exemplos disponíveis: {list(exemplos)}"
        )

    if len(parte) != 96 or parte.cd_dist.nunique() != 96:
        raise ValueError(
            "Categoria sem grade completa nos 96 distritos."
        )

    for coluna in ("pontos_mapeados", "pontos_confianca_alta"):
        parte[coluna] = numerico(parte[coluna])

    df = df.merge(
        parte[[
            "cd_dist",
            "pontos_mapeados",
            "pontos_confianca_alta",
        ]].rename(columns={
            "pontos_mapeados": "pontos_categoria",
            "pontos_confianca_alta": "pontos_categoria_confianca",
        }),
        on="cd_dist",
        validate="one_to_one",
    )

    total_categoria = df.pontos_categoria.sum()
    distritos_com_pontos = int(
        df.pontos_categoria.gt(0).sum()
    )

    # Regra de segurança da POC: evitar categorias pouco observadas.
    if total_categoria < 50 or distritos_com_pontos < 5:
        raise ValueError(
            "Cobertura insuficiente para comparação "
            "exploratória dessa categoria."
        )

    taxa_cidade = (
        total_categoria
        / df.populacao_censo_2022.sum()
        * 10000
    )

    parcela_cidade = total_categoria / df.pontos.sum()

    df["taxa_categoria_10mil"] = (
        df.pontos_categoria
        / df.populacao_censo_2022
        * 10000
    )

    df["parcela_categoria"] = np.where(
        df.pontos > 0,
        df.pontos_categoria / df.pontos,
        np.nan,
    )

    # Dimensão 1 — lacuna relativa da categoria.
    df["lacuna"] = np.clip(
        1 - df.taxa_categoria_10mil / taxa_cidade,
        0, 1,
    )

    # Dimensão 2 — população residente relativa aos 96 distritos.
    df["populacao_relativa"] = (
        df.populacao_censo_2022.rank(
            method="average", pct=True
        )
    )

    # Dimensão 3 — participação da categoria no mix comercial.
    # Não é competição empresarial individual.
    df["contexto_competitivo"] = np.clip(
        1 - df.parcela_categoria / parcela_cidade,
        0, 1,
    )

    df["indice_exploratorio"] = 100 * (
        .45 * df.lacuna
        + .35 * df.populacao_relativa
        + .20 * df.contexto_competitivo
    )

    df["pct_confianca_categoria"] = np.where(
        df.pontos_categoria > 0,
        100 * df.pontos_categoria_confianca
        / df.pontos_categoria,
        np.nan,
    )

    # Sensibilidade a pesos alternativos.
    cenarios = {
        "inicial": (.45, .35, .20),
        "mais_populacao": (.35, .45, .20),
        "mais_lacuna": (.55, .30, .15),
    }

    for nome, (w_lacuna, w_pop, w_comp) in cenarios.items():
        df[f"score_{nome}"] = 100 * (
            w_lacuna * df.lacuna
            + w_pop * df.populacao_relativa
            + w_comp * df.contexto_competitivo
        )

    elegiveis = df[
        df.populacao_censo_2022 >= pop_min
    ].copy()

    if elegiveis.empty:
        raise ValueError("Nenhum distrito elegível.")

    # Preservar o perfil ML apenas se foi validado/revisado.
    metadata_path = MODELS / "metadata.json"
    clusters_path = MODELS / "clusters.parquet"

    if metadata_path.exists() and clusters_path.exists():
        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        if metadata["status"] == "candidato_aprovado_para_revisao":
            clusters = pd.read_parquet(clusters_path)

            elegiveis = elegiveis.merge(
                clusters[["cd_dist", "cluster"]],
                on="cd_dist",
                how="left",
                validate="one_to_one",
            )

    elegiveis = elegiveis.sort_values(
        "indice_exploratorio", ascending=False
    )

    selecionados = elegiveis.head(top).copy()

    top_inicial = set(
        elegiveis.nlargest(10, "score_inicial").cd_dist
    )

    sensibilidades = {}

    for nome in ("mais_populacao", "mais_lacuna"):
        outros = set(
            elegiveis.nlargest(
                10, f"score_{nome}"
            ).cd_dist
        )

        sensibilidades[nome] = len(
            top_inicial & outros
        )

    selecionados["explicacao"] = selecionados.apply(
        lambda r: (
            f"Taxa local: {r.taxa_categoria_10mil:.2f} "
            f"pontos/10 mil moradores; "
            f"referência municipal: {taxa_cidade:.2f}; "
            f"população: {int(r.populacao_censo_2022):,}; "
            f"lacuna relativa: {r.lacuna:.2f}; "
            f"mix competitivo: {r.contexto_competitivo:.2f}. "
            "Resultado exploratório, não previsão de lucro."
        ),
        axis=1,
    )

    selecionados["alerta_fonte"] = np.where(
        selecionados.pontos_categoria.eq(0),
        "Nenhum ponto mapeado; verificar em campo.",
        np.where(
            selecionados.pct_confianca_categoria.lt(30),
            "Baixa proporção de confiança alta; verificar a fonte.",
            "Confirmar funcionamento e cobertura no local.",
        ),
    )

    print("\\n=== APOKET | DIAGNÓSTICO COMERCIAL ===")
    print("Categoria:", categoria)
    print("Taxonomia:", nivel)
    print("Pontos mapeados na cidade:", int(total_categoria))
    print("Distritos com pontos:", distritos_com_pontos)
    print("Referência municipal/10 mil:", round(taxa_cidade, 3))
    print("Pesos: lacuna 45%, população 35%, contexto 20%")
    print("Sensibilidade — top 10 compartilhados:", sensibilidades)
    print("Índice não equivale à chance de sucesso.")

    colunas = [
        "nm_dist", "populacao_censo_2022",
        "pontos_categoria", "taxa_categoria_10mil",
        "lacuna", "populacao_relativa",
        "contexto_competitivo", "indice_exploratorio",
        "pct_confianca_categoria", "alerta_fonte",
    ]

    if "cluster" in selecionados.columns:
        colunas.append("cluster")

    print(
        selecionados[colunas]
        .round(3)
        .to_string(index=False)
    )

    destino = REPORTS / (
        f"recomendacoes_{nivel}_{categoria}.json"
    )

    # Não permitir categorias contendo caminhos na saída.
    if "/" not in categoria and "\\\\" not in categoria:
        garantir_pastas()
        destino.write_text(
            selecionados.to_json(
                orient="records",
                force_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    return selecionados, sensibilidades


def consultar_postgis(sql):
    # Reutiliza o container existente, sem criar outro banco.
    comando = (
        "COPY (" + sql.strip().rstrip(";")
        + ") TO STDOUT WITH (FORMAT CSV, HEADER TRUE)"
    )

    processo = subprocess.run(
        [
            "docker", "exec", "-i", "apoket-db",
            "psql", "-U", "apoket", "-d", "apoket",
            "-X", "-q", "-v", "ON_ERROR_STOP=1",
            "-c", comando,
        ],
        text=True,
        capture_output=True,
        check=False,
    )

    if processo.returncode:
        raise RuntimeError(
            "Falha na consulta espacial PostGIS:\\n"
            + processo.stderr
        )

    return pd.read_csv(io.StringIO(processo.stdout))


def avaliar_ponto(lat, lon, nivel, categoria, raio):
    if not (
        np.isfinite(lat) and np.isfinite(lon)
        and -90 <= lat <= 90
        and -180 <= lon <= 180
    ):
        raise ValueError("Coordenadas geográficas inválidas.")

    if not 100 <= raio <= 10000:
        raise ValueError("Raio permitido: 100 a 10.000 metros.")

    if nivel not in ("basica", "taxonomia"):
        raise ValueError("Nível inválido.")

    # Validar categoria contra o snapshot antes de construir SQL.
    oferta = carregar()["oferta"]

    permitidas = set(
        oferta.loc[
            oferta.nivel_categoria == nivel,
            "categoria"
        ].dropna().astype(str)
    )

    if categoria not in permitidas:
        raise ValueError("Categoria não disponível na base.")

    nome_categoria_sql = categoria.replace("'", "''")
    coluna = (
        "categoria_basica"
        if nivel == "basica"
        else "categoria_taxonomia"
    )

    ponto = (
        "ST_SetSRID(ST_MakePoint("
        f"{lon:.8f}, {lat:.8f}),4326)"
    )

    geog = f"{ponto}::geography"

    # Esta consulta utiliza as geometrias do Overture no PostGIS.
    # Distância geodésica em metros, não percurso de caminhada.
    condicao = f"""
        p.{coluna} = '{nome_categoria_sql}'
        AND ST_DWithin(
            p.geom::geography,
            {geog},
            {int(raio)}
        )
    """

    sql_resumo = f"""
        SELECT
            COUNT(*) AS pontos_proximos,
            MIN(
                ST_Distance(p.geom::geography, {geog})
            ) AS distancia_mais_proxima_m
        FROM mart.pontos_overture_consolidados p
        WHERE {condicao}
    """

    sql_proximos = f"""
        SELECT
            COALESCE(
                to_jsonb(p)->>'nome',
                to_jsonb(p)->>'nome_principal',
                to_jsonb(p)->>'name',
                'Nome indisponível'
            ) AS nome,
            ROUND(
                ST_Distance(
                    p.geom::geography,
                    {geog}
                )::numeric,
                1
            ) AS distancia_m,
            ST_Y(p.geom) AS latitude,
            ST_X(p.geom) AS longitude
        FROM mart.pontos_overture_consolidados p
        WHERE {condicao}
        ORDER BY ST_Distance(p.geom::geography, {geog})
        LIMIT 15
    """

    sql_distrito = f"""
        SELECT cd_dist, nm_dist
        FROM core.distritos
        WHERE ST_Covers(geom, {ponto})
        LIMIT 1
    """

    distrito = consultar_postgis(sql_distrito)
    resumo = consultar_postgis(sql_resumo)
    proximos = consultar_postgis(sql_proximos)

    print("\\n=== APOKET | ANÁLISE ESPACIAL REAL ===")
    print("Categoria:", categoria)
    print("Raio:", raio, "metros")
    print("Distrito identificado:")
    print(distrito.to_string(index=False))
    print("\\nConcorrentes mapeados no entorno:")
    print(resumo.to_string(index=False))
    print("\\nPontos mais próximos:")
    print(proximos.to_string(index=False))

    print(
        "\\nDistâncias geodésicas em metros; "
        "não equivalem a trajetos de caminhada."
    )

    # Combinar o diagnóstico distrital com a consulta de ponto.
    if not distrito.empty:
        tabela, _ = recomendacoes(
            nivel, categoria,
            top=96, pop_min=0
        )

        codigo = str(distrito.iloc[0]["cd_dist"])

        linha = tabela[
            tabela.cd_dist.astype(str) == codigo
        ]

        if not linha.empty:
            print("\\nDiagnóstico distrital de contexto:")
            print(
                linha[[
                    "nm_dist",
                    "indice_exploratorio",
                    "taxa_categoria_10mil",
                ]].round(3).to_string(index=False)
            )

    return distrito, resumo, proximos


def main():
    parser = argparse.ArgumentParser(
        description="APOKET — ML e recomendação territorial"
    )

    sub = parser.add_subparsers(
        dest="comando", required=True
    )

    sub.add_parser("treinar")

    rec = sub.add_parser("recomendar")
    rec.add_argument("--nivel", choices=["basica", "taxonomia"], required=True)
    rec.add_argument("--categoria", required=True)
    rec.add_argument("--top", type=int, default=10)
    rec.add_argument("--pop-min", type=int, default=30000)

    ponto = sub.add_parser("ponto")
    ponto.add_argument("--lat", type=float, required=True)
    ponto.add_argument("--lon", type=float, required=True)
    ponto.add_argument("--nivel", choices=["basica", "taxonomia"], required=True)
    ponto.add_argument("--categoria", required=True)
    ponto.add_argument("--raio", type=int, default=1000)

    args = parser.parse_args()

    if args.comando == "treinar":
        treinar()
    elif args.comando == "recomendar":
        recomendacoes(
            args.nivel, args.categoria,
            top=args.top,
            pop_min=args.pop_min,
        )
    elif args.comando == "ponto":
        avaliar_ponto(
            args.lat, args.lon, args.nivel,
            args.categoria, args.raio,
        )


if __name__ == "__main__":
    main()
