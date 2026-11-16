
"""
APOKET — Validação territorial e espacial do ML v2.

Comandos:
    python src/citizentech/ml/validar_territorio_v2.py clusters
    python src/citizentech/ml/validar_territorio_v2.py espacial
    python src/citizentech/ml/validar_territorio_v2.py tudo

Saídas:
    reports/ml_v2/lista_clusters_v2.csv
    reports/ml_v2/perfis_clusters_detalhados.csv
    reports/ml_v2/mapa_clusters_v2.png
    reports/ml_v2/mapa_cluster_<id>.png
    reports/ml_v2/diagnosticos_espaciais_v2.json
    reports/ml_v2/validacao_espacial_v2.csv
    reports/ml_v2/RELATORIO_VALIDACAO_TERRITORIAL.md

Não treina novamente nem altera as tabelas do banco.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DIRETORIO_ML = Path(__file__).resolve().parent
sys.path.insert(0, str(DIRETORIO_ML))

import apoket_ml_v2 as ml

ROOT = ml.ROOT
DEST = ROOT / "reports/ml_v2"
MODELOS = ROOT / "models/apoket_v2"
GPKG = ROOT / "data/raw/ibge/SP_distritos_CD2022.gpkg"


def salvar_json(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(
        json.dumps(
            dados,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )


def carregar_resultados():
    """Carrega clusters e acrescenta somente features ausentes."""
    metadata_path = MODELOS / "metadata_v2.json"
    clusters_path = MODELOS / "clusters_v2.parquet"

    for caminho in (metadata_path, clusters_path):
        if not caminho.is_file():
            raise FileNotFoundError(
                f"Artefato ausente: {caminho}"
            )

    metadata = json.loads(
        metadata_path.read_text(encoding="utf-8")
    )

    if metadata.get("versao") != "apoket_ml_v2":
        raise ValueError("Metadados incompatíveis com ML v2.")

    clusters = pd.read_parquet(clusters_path).copy()
    dados = ml.preparar_dados().copy()

    for tabela in (clusters, dados):
        tabela["cd_dist"] = (
            tabela["cd_dist"].astype("string").str.strip()
        )

        if (
            len(tabela) != 96
            or tabela.cd_dist.isna().any()
            or tabela.cd_dist.duplicated().any()
        ):
            raise ValueError(
                "A base deve conter 96 distritos únicos."
            )

    if set(clusters.cd_dist) != set(dados.cd_dist):
        raise ValueError(
            "Os distritos do modelo não coincidem com o ETL."
        )

    # Verificar se atributos compartilhados são consistentes.
    comuns = [
        coluna for coluna in dados.columns
        if coluna in clusters.columns
        and coluna not in ("cd_dist", "nm_dist")
    ]

    original = clusters.set_index("cd_dist")
    atual = dados.set_index("cd_dist")

    for coluna in comuns:
        if (
            pd.api.types.is_numeric_dtype(original[coluna])
            and pd.api.types.is_numeric_dtype(atual[coluna])
        ):
            a = original.loc[
                sorted(original.index), coluna
            ].to_numpy(dtype="float64")

            b = atual.loc[
                sorted(atual.index), coluna
            ].to_numpy(dtype="float64")

            if not np.allclose(
                a, b, rtol=1e-6, atol=1e-8,
                equal_nan=True
            ):
                raise ValueError(
                    f"Divergência entre modelo e ETL: {coluna}. "
                    "Não misture snapshots de versões diferentes."
                )

    # Solução: importar apenas variáveis que ainda não existem.
    novas = [
        coluna for coluna in dados.columns
        if coluna != "cd_dist"
        and coluna not in clusters.columns
    ]

    base = clusters.merge(
        dados[["cd_dist"] + novas],
        on="cd_dist",
        how="inner",
        validate="one_to_one",
    )

    if len(base) != 96:
        raise ValueError("A integração perdeu distritos.")

    features = metadata.get("features", [])
    faltantes = sorted(set(features) - set(base.columns))

    if faltantes:
        raise ValueError(
            f"Features realmente ausentes: {faltantes}"
        )

    print("[OK] 96 distritos integrados.")
    print("[OK] Features disponíveis:", features)
    print("[OK] Sem colunas duplicadas por merge.")

    return metadata, base


def carregar_malha():
    """Obtém 96 polígonos via GeoPackage ou PostGIS."""

    import io
    import subprocess
    import geopandas as gpd
    from shapely import wkb

    _, base = carregar_resultados()

    codigos = set(base.cd_dist.astype(str))
    nomes = base.set_index("cd_dist")["nm_dist"]

    def finalizar(malha, origem):
        malha = malha.copy()

        malha["cd_dist"] = (
            malha["cd_dist"]
            .astype("string")
            .str.strip()
            .str.replace(r"\\.0$", "", regex=True)
        )

        # O arquivo pode conter mais distritos que a cidade.
        malha = malha[
            malha.cd_dist.isin(codigos)
        ].copy()

        # Se houver múltiplas partes por distrito,
        # agregar as geometrias pelo código oficial.
        if malha.cd_dist.duplicated().any():
            malha = (
                malha[["cd_dist", "geometry"]]
                .dissolve(by="cd_dist", as_index=False)
            )

        if malha.crs is None:
            raise ValueError(
                f"{origem}: CRS não declarado."
            )

        faltantes = codigos - set(malha.cd_dist)

        if len(malha) != 96 or faltantes:
            raise ValueError(
                f"{origem}: {len(malha)} distritos encontrados; "
                f"códigos ausentes: {sorted(faltantes)[:10]}"
            )

        if (
            malha.geometry.isna().any()
            or malha.geometry.is_empty.any()
            or not malha.geometry.is_valid.all()
        ):
            raise ValueError(
                f"{origem}: geometrias nulas, vazias "
                "ou inválidas."
            )

        # Nomes padronizados conforme o ML v2.
        malha["CD_DIST"] = malha["cd_dist"]
        malha["NM_DIST"] = malha.cd_dist.map(nomes)

        malha = malha.to_crs("EPSG:4326")

        print(f"[OK] Malha obtida de: {origem}")
        print("[OK] Distritos:", len(malha))
        print("[OK] CRS:", malha.crs)

        return malha

    # --------------------------------------------------------
    # OPÇÃO 1 — GEOPACKAGE
    # --------------------------------------------------------

    motivo_gpkg = "GeoPackage não encontrado."

    if GPKG.is_file():
        try:
            malha = gpd.read_file(GPKG)

            campo_codigo = next(
                (
                    coluna for coluna in malha.columns
                    if coluna.upper() == "CD_DIST"
                ),
                None,
            )

            if campo_codigo is None:
                raise ValueError(
                    "GeoPackage sem coluna CD_DIST."
                )

            print(
                "[INFO] Registros originais do GeoPackage:",
                len(malha)
            )

            malha["cd_dist"] = malha[campo_codigo]

            return finalizar(malha, "GeoPackage")

        except Exception as erro:
            motivo_gpkg = str(erro)

    print(
        "[ATENÇÃO] Não foi possível usar a malha local:",
        motivo_gpkg
    )
    print("[INFO] Tentando core.distritos no PostGIS...")

    # --------------------------------------------------------
    # OPÇÃO 2 — POSTGIS
    # --------------------------------------------------------

    sql = """
    COPY (
        SELECT
            cd_dist::text AS cd_dist,
            nm_dist::text AS "NM_DIST",
            encode(
                ST_AsBinary(
                    ST_Transform(geom, 4326)
                ),
                'hex'
            ) AS geom_wkb
        FROM core.distritos
        WHERE geom IS NOT NULL
        ORDER BY cd_dist
    ) TO STDOUT WITH (FORMAT CSV, HEADER TRUE)
    """

    comando = [
        "docker", "exec", "-i", "apoket-db",
        "psql",
        "-U", "apoket",
        "-d", "apoket",
        "-X", "-q",
        "-v", "ON_ERROR_STOP=1",
        "-c", sql,
    ]

    try:
        processo = subprocess.run(
            comando,
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError as erro:
        raise RuntimeError(
            "Não consegui executar Docker/PostGIS."
        ) from erro

    if processo.returncode != 0:
        raise RuntimeError(
            "Falha no GeoPackage e no PostGIS.\\n"
            f"GeoPackage: {motivo_gpkg}\\n"
            f"PostGIS: {processo.stderr}"
        )

    dados = pd.read_csv(
        io.StringIO(processo.stdout),
        dtype={"cd_dist": "string"},
    )

    if dados.empty:
        raise ValueError(
            "PostGIS não retornou geometrias distritais."
        )

    geometrias = dados["geom_wkb"].map(
        lambda valor: wkb.loads(
            bytes.fromhex(str(valor))
        )
    )

    malha = gpd.GeoDataFrame(
        dados.drop(columns=["geom_wkb"]),
        geometry=gpd.GeoSeries(
            geometrias,
            crs="EPSG:4326",
        ),
        crs="EPSG:4326",
    )

    return finalizar(malha, "PostGIS core.distritos")


def investigar_clusters():
    """
    Descreve cada grupo e encontra distritos representativos.

    Representatividade: menor distância ao centro do grupo
    no espaço de atributos transformados.

    Não significa o melhor distrito para empreender.
    """
    from sklearn.preprocessing import RobustScaler
    import matplotlib.pyplot as plt

    DEST.mkdir(parents=True, exist_ok=True)

    metadata, base = carregar_resultados()
    atributos = metadata["features"]

    faltantes = set(atributos) - set(base.columns)

    if faltantes:
        raise ValueError(
            f"Features ausentes: {sorted(faltantes)}"
        )

    X = base[atributos].to_numpy(dtype="float64")

    if not np.isfinite(X).all():
        raise ValueError("Features inválidas ou ausentes.")

    # Apenas para análise dos representantes.
    # O modelo já foi treinado e não é ajustado aqui.
    X = RobustScaler(
        quantile_range=(10, 90)
    ).fit_transform(X)

    base["distancia_centro"] = np.nan

    for grupo in sorted(base.cluster.unique()):
        indices = np.flatnonzero(
            base.cluster.to_numpy() == grupo
        )

        if grupo == -1:
            continue

        centro = X[indices].mean(axis=0)

        distancias = np.linalg.norm(
            X[indices] - centro,
            axis=1,
        )

        base.loc[
            base.index[indices], "distancia_centro"
        ] = distancias

    colunas = [
        "cd_dist",
        "nm_dist",
        "cluster",
        "distancia_centro",
        "populacao_censo_2022",
        "renda_media_responsavel_2022",
        "ipvs_alto_pct",
        "participacao_empregos_comercio",
        "oferta_10mil",
    ]

    lista = base[colunas].sort_values(
        ["cluster", "distancia_centro", "nm_dist"]
    )

    lista.to_csv(
        DEST / "lista_clusters_v2.csv",
        index=False,
        encoding="utf-8-sig",
    )

    perfis = base.groupby("cluster").agg(
        distritos=("cd_dist", "count"),
        populacao_mediana=(
            "populacao_censo_2022", "median"
        ),
        renda_mediana=(
            "renda_media_responsavel_2022", "median"
        ),
        ipvs_mediana=("ipvs_alto_pct", "median"),
        participacao_comercio_mediana=(
            "participacao_empregos_comercio", "median"
        ),
        oferta_mediana=("oferta_10mil", "median"),
        oferta_minima=("oferta_10mil", "min"),
        oferta_maxima=("oferta_10mil", "max"),
    ).reset_index()

    perfis.to_csv(
        DEST / "perfis_clusters_detalhados.csv",
        index=False,
        encoding="utf-8-sig",
    )

    linhas_relatorio = [
        "# APOKET — Validação territorial do ML v2",
        "",
        f"Modelo: {metadata['algoritmo']}",
        f"Experimento: {metadata['experimento']}",
        f"Status: {metadata['status']}",
        "",
        "## Perfis estatísticos",
        "",
        "```text",
        perfis.round(2).to_string(index=False),
        "```",
        "",
        "## Distritos de cada grupo",
        "",
    ]

    for grupo, parte in lista.groupby("cluster"):
        print(f"\n{'=' * 60}")
        print(f"CLUSTER {grupo} — {len(parte)} distritos")
        print(f"{'=' * 60}")

        print(parte[
            ["nm_dist", "distancia_centro"]
        ].to_string(index=False))

        representantes = parte.head(5).nm_dist.tolist()

        print("\nMais representativos:", representantes)

        linhas_relatorio += [
            f"### Cluster {grupo}",
            "",
            f"Quantidade: {len(parte)} distritos.",
            "",
            "**Distritos mais próximos do centro:** "
            + ", ".join(representantes) + ".",
            "",
            "**Todos os distritos:** "
            + ", ".join(sorted(parte.nm_dist.tolist())) + ".",
            "",
        ]

    # Mapa coroplético baseado nos polígonos oficiais.
    malha = carregar_malha()

    mapa = malha.merge(
        base[["cd_dist", "cluster"]],
        on="cd_dist",
        how="left",
        validate="one_to_one",
    )

    if mapa.cluster.isna().any():
        raise ValueError("Existem distritos sem cluster no mapa.")

    mapa_plot = mapa.to_crs("EPSG:31983")

    fig, ax = plt.subplots(figsize=(12, 12))

    mapa_plot.plot(
        column="cluster",
        categorical=True,
        legend=True,
        edgecolor="white",
        linewidth=.35,
        ax=ax,
    )

    ax.set_title(
        "APOKET — Perfis territoriais do ML v2"
    )
    ax.set_axis_off()

    fig.tight_layout()
    fig.savefig(
        DEST / "mapa_clusters_v2.png",
        dpi=180,
        bbox_inches="tight",
    )
    plt.close(fig)

    for grupo in sorted(base.cluster.unique()):
        fig, ax = plt.subplots(figsize=(12, 12))

        mapa_plot.plot(
            color="#e2e8f0",
            edgecolor="white",
            linewidth=.3,
            ax=ax,
        )

        mapa_plot[
            mapa_plot.cluster == grupo
        ].plot(
            color="#2563eb",
            edgecolor="white",
            linewidth=.4,
            ax=ax,
        )

        ax.set_title(
            f"APOKET — Distritos do cluster {grupo}"
        )
        ax.set_axis_off()

        fig.tight_layout()
        fig.savefig(
            DEST / f"mapa_cluster_{grupo}.png",
            dpi=180,
            bbox_inches="tight",
        )
        plt.close(fig)

    linhas_relatorio += [
        "## Interpretação e limites",
        "",
        "A proximidade ao centro identifica membros típicos "
        "do agrupamento, não melhores pontos comerciais.",
        "",
        "Os polígonos indicam limites administrativos, "
        "não zonas de demanda comercial.",
        "",
        "O modelo não prevê lucro, vendas ou sucesso.",
        "",
        "A oferta Overture é característica externa "
        "quando o experimento C é selecionado.",
    ]

    (DEST / "RELATORIO_VALIDACAO_TERRITORIAL.md").write_text(
        "\n".join(linhas_relatorio) + "\n",
        encoding="utf-8",
    )

    print("\n[OK] Relatório, CSV e mapas produzidos.")
    return base


def pontos_de_teste():
    """
    Sé: ponto anteriormente verificado no PostGIS.
    Cidade Tiradentes: ponto interno representativo
    do polígono oficial, apenas para teste espacial.
    """
    malha = carregar_malha()

    codigo_nome = (
        "NM_DIST" if "NM_DIST" in malha.columns
        else None
    )

    if codigo_nome is None:
        raise ValueError(
            "A malha precisa informar NM_DIST."
        )

    cidade = malha[
        malha[codigo_nome].map(ml.normalizar)
        == "cidade tiradentes"
    ]

    if len(cidade) != 1:
        raise ValueError(
            "Não identifiquei unicamente Cidade Tiradentes."
        )

    # O cálculo geométrico é realizado em UTM,
    # antes de voltar para latitude/longitude.
    interior = (
        cidade.to_crs("EPSG:31983")
        .representative_point()
        .to_crs("EPSG:4326")
        .iloc[0]
    )

    return [
        {
            "local": "Sé",
            "lat": -23.5505,
            "lon": -46.6333,
            "tipo_ponto": "Coordenada do teste anterior",
        },
        {
            "local": "Cidade Tiradentes",
            "lat": float(interior.y),
            "lon": float(interior.x),
            "tipo_ponto": "Ponto interno representativo da malha",
        },
    ]


def validar_espacial():
    """Compara duas regiões e duas categorias comerciais."""
    DEST.mkdir(parents=True, exist_ok=True)

    casos = pontos_de_teste()

    categorias = [
        ("taxonomia", "gym"),
        ("basica", "restaurant"),
    ]

    resultados = []

    for local in casos:
        for nivel, categoria in categorias:
            print(
                f"\n[TESTE] {local['local']} | {categoria}"
            )

            espacial = ml.concorrencia(
                local["lat"],
                local["lon"],
                nivel,
                categoria,
            )

            esperado = ml.normalizar(local["local"])
            obtido = ml.normalizar(espacial["distrito"])

            if esperado != obtido:
                raise AssertionError(
                    f"Distrito divergente: "
                    f"esperado {local['local']}, "
                    f"recebido {espacial['distrito']}"
                )

            a = espacial["pontos_500m"]
            b = espacial["pontos_1000m"]
            c = espacial["pontos_2000m"]
            alta = espacial[
                "pontos_1000m_confianca_alta"
            ]

            # Teste fundamental: aumentar o raio
            # não pode reduzir a quantidade acumulada.
            if not (0 <= a <= b <= c):
                raise AssertionError(
                    "Contagens espaciais não monotônicas."
                )

            if not (0 <= alta <= b):
                raise AssertionError(
                    "Confiança alta excede o total do raio."
                )

            distrito = ml.recomendar(
                nivel,
                categoria,
                distrito=local["local"],
                salvar=False,
            )["resultados"][0]

            # População distrital é apenas contexto.
            # NÃO é população estimada dentro do raio.
            item = {
                "local": local["local"],
                "tipo_ponto": local["tipo_ponto"],
                "latitude": float(local["lat"]),
                "longitude": float(local["lon"]),
                "categoria": categoria,
                "nivel": nivel,
                "populacao_distrital_contexto": distrito[
                    "populacao_censo_2022"
                ],
                "oferta_distrital_por_10mil": distrito[
                    "oferta_por_10mil"
                ],
                "score_triagem_distrital": distrito[
                    "score_triagem_0_100"
                ],
                "concorrentes_mapeados_500m": a,
                "concorrentes_mapeados_1000m": b,
                "concorrentes_mapeados_2000m": c,
                "confianca_alta_1000m": alta,
                "distancia_mais_proxima_m": espacial[
                    "distancia_mais_proxima_ate_2km_m"
                ],
                "populacao_estimada_no_raio": None,
                "verificacao_contagens": "APROVADO",
            }

            resultados.append(item)

    if len(resultados) != 4:
        raise AssertionError("Esperados quatro testes.")

    tabela = pd.DataFrame(resultados)

    tabela.to_csv(
        DEST / "validacao_espacial_v2.csv",
        index=False,
        encoding="utf-8-sig",
    )

    salvar_json(
        DEST / "diagnosticos_espaciais_v2.json",
        {
            "versao": "apoket_validacao_espacial_v2",
            "quantidade_testes": len(resultados),
            "resultados": resultados,
            "limites": [
                "População distrital não é população do raio.",
                "Ponto representativo não é sugestão de imóvel.",
                "Pontos Overture não equivalem à totalidade dos negócios.",
                "Distâncias geodésicas, não trajetos viários.",
            ],
        },
    )

    print("\n=== COMPARAÇÃO ESPACIAL ===")
    print(
        tabela[[
            "local",
            "categoria",
            "concorrentes_mapeados_500m",
            "concorrentes_mapeados_1000m",
            "concorrentes_mapeados_2000m",
        ]].to_string(index=False)
    )

    print("\n[OK] Quatro casos espaciais validados.")
    return tabela


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "etapa",
        choices=["clusters", "espacial", "tudo"],
    )

    args = parser.parse_args()

    if args.etapa in ("clusters", "tudo"):
        investigar_clusters()

    if args.etapa in ("espacial", "tudo"):
        validar_espacial()


if __name__ == "__main__":
    main()
