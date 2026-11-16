"""APOKET — entrega analítica v2.

Reutiliza o apoket_ml.py v1 já implementado.

Comandos:
  python apoket_entrega_v2.py auditar
  python apoket_entrega_v2.py treinar
  python apoket_entrega_v2.py recomendar --nivel taxonomia --categoria gym
  python apoket_entrega_v2.py recomendar --nivel taxonomia --categoria gym --distrito "Cidade Tiradentes"
  python apoket_entrega_v2.py concorrencia --nivel taxonomia --categoria gym --lat -23.55 --lon -46.63

Não modifica arquivos do ETL ou tabelas do banco.
"""

import argparse
import io
import json
import re
import subprocess
import unicodedata
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import adjusted_rand_score

import apoket_ml as v1


ROOT = v1.ROOT
DEST = ROOT / "reports/ml_v2"
MODELOS = ROOT / "models/apoket_v2"
DADOS = ROOT / "data/processed/ml"

SEED = 42
N = 96

EXPERIMENTOS = {
    "A": list(v1.EXPERIMENTOS["A"]),
    "B": list(v1.EXPERIMENTOS["B"]),
    "C": list(v1.EXPERIMENTOS["C"]),
    "D_bruto": list(v1.EXPERIMENTOS["D"]),
    "D_log": [
        "log_pop", "log_renda", "ipvs_alto_pct",
        "participacao_empregos_comercio",
        "log_oferta_10mil", "diversidade_comercial",
    ],
    "D_confianca": [
        "log_pop", "log_renda", "ipvs_alto_pct",
        "participacao_empregos_comercio",
        "log_oferta_alta_10mil", "diversidade_comercial",
    ],
}


def preparar_pastas():
    for pasta in (DEST, MODELOS, DADOS):
        pasta.mkdir(parents=True, exist_ok=True)


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    return " ".join(texto.casefold().split())


def salvar_json(caminho, conteudo):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)

    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    temporario.write_text(
        json.dumps(
            conteudo,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )
    temporario.replace(caminho)


def preparar_dados():
    df = v1.montar_features().copy()

    if len(df) != N or df.cd_dist.nunique() != N:
        raise ValueError("São necessários 96 distritos únicos.")

    if df.populacao_censo_2022.le(0).any():
        raise ValueError("População inválida.")

    if df.oferta_10mil.lt(0).any():
        raise ValueError("Oferta negativa.")

    df["log_oferta_10mil"] = np.log1p(
        df["oferta_10mil"]
    )

    df["oferta_alta_10mil"] = (
        df.pontos_alta_confianca
        / df.populacao_censo_2022
        * 10000
    )

    df["log_oferta_alta_10mil"] = np.log1p(
        df["oferta_alta_10mil"]
    )

    for nome, colunas in EXPERIMENTOS.items():
        matriz = df[colunas].to_numpy(dtype="float64")

        if not np.isfinite(matriz).all():
            raise ValueError(
                f"Valores inválidos no experimento {nome}"
            )

    return df


def auditar():
    """EDA complementar: distribuição, redundância e extremos."""
    preparar_pastas()
    df = preparar_dados()
    bases = v1.carregar()

    oferta = bases["oferta"].copy()

    for nivel in ("basica", "taxonomia"):
        parte = oferta[
            oferta.nivel_categoria == nivel
        ]
        total = pd.to_numeric(
            parte.pontos_mapeados, errors="raise"
        ).sum()

        if int(total) != 483250:
            raise ValueError(
                f"Reconciliação Overture inválida: {nivel}"
            )

    if len(bases["historico"]) != 6144:
        raise ValueError("Histórico econômico incompleto.")

    if len(bases["cobertura"]) != N:
        raise ValueError("Cobertura distrital incompleta.")

    colunas = [
        "populacao_censo_2022",
        "renda_media_responsavel_2022",
        "ipvs_alto_pct",
        "participacao_empregos_comercio",
        "oferta_10mil",
        "oferta_alta_10mil",
        "diversidade_comercial",
    ]

    estatisticas = df[colunas].describe().T
    correlacoes = df[colunas].corr(method="spearman")

    estatisticas.to_csv(
        DEST / "eda_estatisticas.csv"
    )
    correlacoes.to_csv(
        DEST / "eda_correlacoes_spearman.csv"
    )

    outliers = []

    for coluna in colunas:
        serie = df[coluna]
        q1 = float(serie.quantile(.25))
        q3 = float(serie.quantile(.75))
        iqr = q3 - q1

        if not np.isfinite(iqr) or iqr <= 0:
            continue

        inferior = q1 - 1.5 * iqr
        superior = q3 + 1.5 * iqr

        extremos = df[
            (serie < inferior) | (serie > superior)
        ]

        for _, linha in extremos.iterrows():
            outliers.append({
                "cd_dist": str(linha.cd_dist),
                "distrito": str(linha.nm_dist),
                "indicador": coluna,
                "valor": float(linha[coluna]),
                "limite_inferior": inferior,
                "limite_superior": superior,
            })

    tabela_outliers = pd.DataFrame(
        outliers,
        columns=[
            "cd_dist", "distrito", "indicador",
            "valor", "limite_inferior", "limite_superior",
        ],
    )

    tabela_outliers.to_csv(
        DEST / "eda_outliers.csv",
        index=False,
    )

    resumo = {
        "versao": "apoket_eda_v2",
        "distritos": N,
        "registros_oferta": len(oferta),
        "registros_historico": len(bases["historico"]),
        "pontos_overture_por_nivel": 483250,
        "sinalizacoes_iqr": len(outliers),
        "distritos_com_sinalizacoes": int(
            tabela_outliers.cd_dist.nunique()
        ),
        "avisos": [
            "Categorias básicas e taxonômicas não são somadas.",
            "Valores extremos não foram eliminados.",
            "Correlações são descritivas e não causais.",
            "Referências temporais das fontes são diferentes.",
        ],
        "arquivos_origem_sha256": v1.hashes_fontes(),
    }

    salvar_json(DEST / "eda_auditoria.json", resumo)

    print("\n=== EDA V2 — AUDITORIA ===")
    print("Distritos:", N)
    print("Sinalizações IQR:", len(outliers))
    print("\nPrincipais extremos da oferta por habitante:")
    print(
        df.nlargest(10, "oferta_10mil")[
            ["nm_dist", "oferta_10mil", "oferta_alta_10mil"]
        ].round(2).to_string(index=False)
    )
    print("\n[OK] EDA exportada para", DEST)

    return resumo


def criterio_grupos(metricas, maior_grupo_pct):
    """Critério conservador de revisão, não regra universal."""
    return bool(
        metricas["silhouette"] >= .10
        and metricas["estabilidade_ari"] >= .70
        and metricas["menor_grupo"] >= 8
        and maior_grupo_pct <= 80
        and metricas["pct_ruido"] <= 10
    )


def treinar():
    preparar_pastas()
    auditar()

    df = preparar_dados()

    df.to_parquet(
        DADOS / "features_distritos_v2.parquet",
        index=False,
    )

    transformados = {
        nome: v1.preparar_x(df, colunas)
        for nome, colunas in EXPERIMENTOS.items()
    }

    configuracoes = (
        [("KMeans", k) for k in range(2, 9)]
        + [("Aglomerativo", k) for k in range(2, 9)]
    )

    if v1.HDBSCAN is not None:
        configuracoes += [
            ("HDBSCAN", k) for k in (5, 8, 12)
        ]

    resultados = []

    for exp, (X, _, _) in transformados.items():
        for algoritmo, parametro in configuracoes:

            registro = {
                "experimento": exp,
                "algoritmo": algoritmo,
                "parametro": parametro,
                "status": "INVALIDO",
                "aprovavel": False,
            }

            try:
                _, rotulos = v1.ajustar(
                    algoritmo, parametro, X, seed=SEED
                )

                metricas = v1.avaliar(X, rotulos)

                if metricas is None:
                    registro["observacao"] = (
                        "Não formou grupos avaliáveis."
                    )
                    resultados.append(registro)
                    continue

                metricas["estabilidade_ari"] = (
                    v1.estabilidade(
                        X, rotulos, algoritmo, parametro
                    )
                )

                contagens = pd.Series(
                    rotulos[rotulos >= 0]
                ).value_counts()

                maior_pct = (
                    100 * int(contagens.max()) / N
                )

                registro.update(metricas)
                registro["maior_grupo_pct"] = maior_pct
                registro["status"] = "AVALIADO"

                # Robustez da oferta Overture:
                # total versus apenas confiança alta.
                if exp == "D_log":
                    X_alta = transformados[
                        "D_confianca"
                    ][0]

                    _, rotulos_alta = v1.ajustar(
                        algoritmo,
                        parametro,
                        X_alta,
                        seed=SEED,
                    )

                    robustez = adjusted_rand_score(
                        rotulos, rotulos_alta
                    )
                    registro["robustez_confianca_ari"] = (
                        float(robustez)
                    )

                passou = criterio_grupos(
                    metricas, maior_pct
                )

                if exp == "D_log":
                    passou = (
                        passou
                        and registro["robustez_confianca_ari"] >= .65
                    )

                registro["aprovavel"] = bool(passou)

            except Exception as erro:
                registro["observacao"] = str(erro)

            resultados.append(registro)

            print(
                exp, algoritmo, parametro,
                registro["status"],
                "aprovável:", registro["aprovavel"],
                "silhouette:",
                round(registro.get("silhouette", -1), 3),
            )

    tabela = pd.DataFrame(resultados)

    tabela.to_csv(
        DEST / "experimentos_v2.csv",
        index=False,
    )

    validos = tabela[
        tabela.status == "AVALIADO"
    ].copy()

    if validos.empty:
        raise RuntimeError(
            "Nenhuma configuração produziu dois grupos válidos."
        )

    escolhido = None
    aprovado = False

    # Prioridade de fontes:
    # D_log (com robustez) -> C -> B -> A.
    # D_bruto e D_confianca são experimentos de sensibilidade.
    for exp in ("D_log", "C", "B", "A"):
        candidatos = validos[
            (validos.experimento == exp)
            & (validos.aprovavel == True)
        ].sort_values(
            ["estabilidade_ari", "silhouette"],
            ascending=[False, False],
        )

        if len(candidatos):
            escolhido = candidatos.iloc[0]
            aprovado = True
            break

    if escolhido is None:
        escolhido = validos.sort_values(
            ["estabilidade_ari", "silhouette"],
            ascending=[False, False],
        ).iloc[0]

    exp = str(escolhido.experimento)
    algoritmo = str(escolhido.algoritmo)
    parametro = int(escolhido.parametro)

    X, imputador, escalador = transformados[exp]

    modelo, labels = v1.ajustar(
        algoritmo, parametro, X, seed=SEED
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

    perfis["cluster"] = labels

    perfis.to_parquet(
        MODELOS / "clusters_v2.parquet",
        index=False,
    )

    perfil_clusters = (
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

    perfil_clusters.to_csv(
        DEST / "perfil_clusters_v2.csv",
        index=False,
    )

    # Mantém o candidato serializado apenas para revisão.
    joblib.dump({
        "modelo": modelo,
        "imputador": imputador,
        "escalador": escalador,
        "features": EXPERIMENTOS[exp],
    }, MODELOS / "candidato_clustering.joblib")

    metricas = {
        "silhouette": float(escolhido.silhouette),
        "estabilidade_ari": float(
            escolhido.estabilidade_ari
        ),
        "davies_bouldin": float(
            escolhido.davies_bouldin
        ),
        "calinski_harabasz": float(
            escolhido.calinski_harabasz
        ),
        "menor_grupo": int(escolhido.menor_grupo),
        "maior_grupo_pct": float(
            escolhido.maior_grupo_pct
        ),
        "pct_ruido": float(escolhido.pct_ruido),
    }

    metadata = {
        "versao": "apoket_ml_v2",
        "status": (
            "candidato_pendente_revisao_humana"
            if aprovado else
            "exploratorio_nao_publicar"
        ),
        "algoritmo": algoritmo,
        "experimento": exp,
        "parametro": parametro,
        "features": EXPERIMENTOS[exp],
        "distritos": N,
        "seed": SEED,
        "metricas": metricas,
        "fontes_sha256": v1.hashes_fontes(),
        "scikit_learn": sklearn.__version__,
        "observacoes": [
            "Não é predição de sucesso comercial.",
            "Grupos não representam regiões boas ou ruins.",
            "Indicadores econômicos chegam até 2021.",
            "Dados IBGE e Overture têm referências diferentes.",
            "Modelo pendente de interpretação humana.",
        ],
    }

    salvar_json(
        MODELOS / "metadata_v2.json",
        metadata,
    )

    relatorio = (
        "# APOKET — Relatório ML v2\n\n"
        f"Experimento: {exp}\n\n"
        f"Algoritmo: {algoritmo}\n\n"
        f"Parâmetro: {parametro}\n\n"
        f"Status: {metadata['status']}\n\n"
        f"Métricas:\n\n```json\n"
        f"{json.dumps(metricas, indent=2)}\n```\n\n"
        "## Perfil dos grupos\n\n```text\n"
        f"{perfil_clusters.to_string(index=False)}\n"
        "```\n\n"
        "## Interpretação\n\n"
        "O modelo descreve semelhanças territoriais. "
        "Não foi treinado para prever demanda ou lucro. "
        "A seleção considera equilíbrio e estabilidade "
        "além das métricas internas.\n\n"
        "## Sensibilidade\n\n"
        "Comparar os experimentos D_bruto, D_log e "
        "D_confianca no CSV de experimentos.\n"
    )

    (DEST / "relatorio_ml_v2.md").write_text(
        relatorio,
        encoding="utf-8",
    )

    print("\n=== MODELO CANDIDATO V2 ===")
    print("Experimento:", exp)
    print("Algoritmo:", algoritmo)
    print("Silhouette:", round(metricas["silhouette"], 4))
    print("Status:", metadata["status"])
    print(perfil_clusters.to_string(index=False))

    return metadata


def recomendar(
    nivel,
    categoria,
    distrito=None,
    top=10,
    pop_min=30000,
    salvar=True,
):
    if nivel not in ("basica", "taxonomia"):
        raise ValueError("Nível inválido.")

    df = preparar_dados()

    oferta = v1.carregar()["oferta"]

    parte = oferta[
        (oferta.nivel_categoria == nivel)
        & (oferta.categoria == categoria)
    ].copy()

    if len(parte) != N or parte.cd_dist.nunique() != N:
        raise ValueError(
            "Categoria inexistente ou sem cobertura completa."
        )

    for coluna in ("pontos_mapeados", "pontos_confianca_alta"):
        parte[coluna] = pd.to_numeric(
            parte[coluna], errors="raise"
        ).astype("float64")

    df = df.merge(
        parte[[
            "cd_dist",
            "pontos_mapeados",
            "pontos_confianca_alta",
        ]].rename(columns={
            "pontos_mapeados": "pontos_categoria",
            "pontos_confianca_alta": "pontos_alta_categoria",
        }),
        on="cd_dist",
        validate="one_to_one",
    )

    total = float(df.pontos_categoria.sum())
    distritos_positivos = int(df.pontos_categoria.gt(0).sum())

    if total < 50 or distritos_positivos < 5:
        raise ValueError(
            "Cobertura insuficiente para esta categoria."
        )

    taxa_municipal = (
        total / df.populacao_censo_2022.sum() * 10000
    )

    df["taxa_local"] = (
        df.pontos_categoria
        / df.populacao_censo_2022
        * 10000
    )

    df["lacuna"] = np.clip(
        1 - df.taxa_local / taxa_municipal,
        0, 1,
    )

    df["pop_relativa"] = (
        df.populacao_censo_2022.rank(pct=True)
    )

    # O terceiro fator da proposta (concorrência local)
    # não é estimado usando a média distrital.
    #
    # Enquanto não houver consulta espacial do endereço,
    # a triagem distrital usa apenas as duas dimensões
    # realmente observadas e renormaliza os pesos:
    #
    # 45 / (45 + 35) = 0.5625
    # 35 / (45 + 35) = 0.4375

    df["score_triagem"] = 100 * (
        .5625 * df.lacuna
        + .4375 * df.pop_relativa
    )

    if distrito:
        encontrados = df[
            df.nm_dist.map(normalizar)
            == normalizar(distrito)
        ]

        if len(encontrados) != 1:
            raise ValueError(
                f"Distrito não encontrado: {distrito}"
            )

        selecionados = encontrados.copy()
    else:
        selecionados = df[
            df.populacao_censo_2022 >= pop_min
        ].nlargest(top, "score_triagem")

    itens = []

    for _, linha in selecionados.iterrows():
        qtd = int(linha.pontos_categoria)
        alta = int(linha.pontos_alta_categoria)

        qualidade_pct = (
            round(100 * alta / qtd, 2)
            if qtd > 0 else None
        )

        avisos = [
            "Oferta mapeada não corresponde necessariamente "
            "ao total real de estabelecimentos.",
            "Índice exploratório não prevê lucro.",
            "Concorrência por raio não foi calculada "
            "neste diagnóstico distrital.",
        ]

        if qtd == 0:
            avisos.append(
                "Nenhum ponto mapeado: confirmar em campo."
            )
        elif qualidade_pct < 30:
            avisos.append(
                "Pouca oferta com confiança alta no ETL."
            )

        itens.append({
            "cd_dist": str(linha.cd_dist),
            "distrito": str(linha.nm_dist),
            "populacao_censo_2022": int(
                linha.populacao_censo_2022
            ),
            "pontos_categoria": qtd,
            "pontos_confianca_alta": alta,
            "percentual_confianca_alta": qualidade_pct,
            "oferta_por_10mil": round(
                float(linha.taxa_local), 4
            ),
            "referencia_municipal_por_10mil": round(
                float(taxa_municipal), 4
            ),
            "lacuna_relativa": round(
                float(linha.lacuna), 4
            ),
            "populacao_relativa": round(
                float(linha.pop_relativa), 4
            ),
            "score_triagem_0_100": round(
                float(linha.score_triagem), 3
            ),
            "avisos": avisos,
        })

    resultado = {
        "versao": "apoket_recomendacao_v2",
        "tipo": "triagem_distrital",
        "categoria": categoria,
        "nivel": nivel,
        "pesos_renormalizados": {
            "lacuna": .5625,
            "populacao": .4375,
        },
        "competitividade_local_disponivel": False,
        "total_pontos_categoria": int(total),
        "referencia_municipal_10mil": round(
            float(taxa_municipal), 4
        ),
        "resultados": itens,
    }

    if salvar:
        preparar_pastas()
        nome = re.sub(
            r"[^a-z0-9_-]+", "_", categoria.casefold()
        )
        salvar_json(
            DEST / f"triagem_{nivel}_{nome}.json",
            resultado,
        )

    return resultado


def concorrencia(lat, lon, nivel, categoria):
    """Consulta espacial direta. Requer PostGIS local."""
    if not (
        np.isfinite(lat) and np.isfinite(lon)
        and -90 <= lat <= 90
        and -180 <= lon <= 180
    ):
        raise ValueError("Latitude ou longitude inválida.")

    if nivel not in ("basica", "taxonomia"):
        raise ValueError("Nível inválido.")

    oferta = v1.carregar()["oferta"]

    catalogo = set(
        oferta.loc[
            oferta.nivel_categoria == nivel,
            "categoria",
        ].dropna().astype(str)
    )

    if categoria not in catalogo:
        raise ValueError("Categoria inexistente no snapshot.")

    coluna = (
        "categoria_basica"
        if nivel == "basica"
        else "categoria_taxonomia"
    )

    categoria_sql = categoria.replace("'", "''")

    # Não confundir distância geodésica com percurso viário.
    # Busca restrita a 2 km para evitar varredura desnecessária.
    sql = f"""
    WITH centro AS (
      SELECT ST_SetSRID(
          ST_MakePoint({lon:.8f}, {lat:.8f}), 4326
      ) AS geom
    ),
    pontos AS (
      SELECT
        p.confianca,
        ST_Distance(
          ST_Transform(p.geom, 4326)::geography,
          c.geom::geography
        ) AS distancia_m
      FROM mart.pontos_overture_consolidados p
      CROSS JOIN centro c
      WHERE p.{coluna} = '{categoria_sql}'
        AND ST_DWithin(
          ST_Transform(p.geom, 4326)::geography,
          c.geom::geography,
          2000
        )
    )
    SELECT
      (
        SELECT MIN(d.nm_dist::text)
        FROM core.distritos d
        CROSS JOIN centro c
        WHERE ST_Covers(
          ST_Transform(d.geom, 4326),
          c.geom
        )
      ) AS distrito,
      (SELECT COUNT(*) FROM pontos
       WHERE distancia_m <= 500) AS pontos_500m,
      (SELECT COUNT(*) FROM pontos
       WHERE distancia_m <= 1000) AS pontos_1000m,
      (SELECT COUNT(*) FROM pontos
       WHERE distancia_m <= 2000) AS pontos_2000m,
      (SELECT COUNT(*) FROM pontos
       WHERE distancia_m <= 1000
       AND confianca >= 0.7) AS pontos_1000m_confianca_alta,
      (SELECT MIN(distancia_m) FROM pontos)
         AS distancia_mais_proxima_ate_2km_m
    """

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
        capture_output=True,
        text=True,
        check=False,
    )

    if processo.returncode != 0:
        raise RuntimeError(
            "Consulta PostGIS falhou: "
            + processo.stderr
        )

    tabela = pd.read_csv(io.StringIO(processo.stdout))

    if len(tabela) != 1:
        raise RuntimeError("Resultado espacial inesperado.")

    linha = tabela.iloc[0]

    resultado = {
        "versao": "apoket_espacial_v2",
        "tipo": "competitividade_local_mapeada",
        "categoria": categoria,
        "nivel": nivel,
        "latitude": lat,
        "longitude": lon,
        "distrito": (
            None if pd.isna(linha.distrito)
            else str(linha.distrito)
        ),
        "pontos_500m": int(linha.pontos_500m),
        "pontos_1000m": int(linha.pontos_1000m),
        "pontos_2000m": int(linha.pontos_2000m),
        "pontos_1000m_confianca_alta": int(
            linha.pontos_1000m_confianca_alta
        ),
        "distancia_mais_proxima_ate_2km_m": (
            None
            if pd.isna(
                linha.distancia_mais_proxima_ate_2km_m
            )
            else round(
                float(
                    linha.distancia_mais_proxima_ate_2km_m
                ), 1
            )
        ),
        "avisos": [
            "Contagem de pontos Overture mapeados.",
            "Distâncias geodésicas em metros.",
            "Não representa trajeto por ruas.",
            "Nenhum ponto em 2 km não significa "
            "ausência comprovada de estabelecimentos.",
        ],
    }

    preparar_pastas()
    salvar_json(
        DEST / "ultima_consulta_espacial.json",
        resultado,
    )

    return resultado


def main():
    parser = argparse.ArgumentParser(
        description="APOKET — EDA e ML v2"
    )

    sub = parser.add_subparsers(
        dest="comando", required=True
    )

    sub.add_parser("auditar")
    sub.add_parser("treinar")

    rec = sub.add_parser("recomendar")
    rec.add_argument("--nivel", required=True)
    rec.add_argument("--categoria", required=True)
    rec.add_argument("--distrito", default=None)
    rec.add_argument("--top", type=int, default=10)
    rec.add_argument("--pop-min", type=int, default=30000)

    esp = sub.add_parser("concorrencia")
    esp.add_argument("--nivel", required=True)
    esp.add_argument("--categoria", required=True)
    esp.add_argument("--lat", type=float, required=True)
    esp.add_argument("--lon", type=float, required=True)

    args = parser.parse_args()

    if args.comando == "auditar":
        resultado = auditar()
    elif args.comando == "treinar":
        resultado = treinar()
    elif args.comando == "recomendar":
        resultado = recomendar(
            args.nivel,
            args.categoria,
            distrito=args.distrito,
            top=args.top,
            pop_min=args.pop_min,
        )
    else:
        resultado = concorrencia(
            args.lat, args.lon,
            args.nivel, args.categoria,
        )

    print("\n[OK] Operação concluída.")

    if isinstance(resultado, dict):
        print(json.dumps(
            resultado,
            ensure_ascii=False,
            indent=2,
        ))


if __name__ == "__main__":
    main()
