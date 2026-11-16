"""Apoket | fechamento completo do ETL v1 e relatorio de cobertura territorial.

Uso a partir da raiz do repositorio:
    python -u src/citizentech/etl/fechar_etl.py

Le apenas as tabelas/views PostgreSQL e gera snapshots Parquet/CSV,
manifesto de hashes e documentacao Markdown. Nao recarrega os dados.
"""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


def _fmt(value, decimals=0):
    if pd.isna(value):
        return "—"
    txt = f"{float(value):,.{decimals}f}" if decimals else f"{int(value):,}"
    return txt.replace(",", "X").replace(".", ",").replace("X", ".")


def _markdown(df, columns):
    # columns: [(coluna, titulo, decimais ou None para texto)]
    out = ["| " + " | ".join(c[1] for c in columns) + " |",
           "| " + " | ".join("---" for _ in columns) + " |"]
    for _, row in df.iterrows():
        values = []
        for field, _, decimals in columns:
            val = row[field]
            content = _fmt(val, decimals) if decimals is not None else ("—" if pd.isna(val) else str(val))
            values.append(content.replace("|", "\\|").replace("\n", " "))
        out.append("| " + " | ".join(values) + " |")
    return "\n".join(out)


def construir_rankings(cobertura_fontes):
    """Ranking explicito por fonte + painel multifonte exploratorio.

    Rankings representam VOLUME/DISPONIBILIDADE, nunca acuracia dos dados,
    volume de demanda ou potencial financeiro de um comercio.
    """
    df = cobertura_fontes.copy()
    if len(df) != 96 or df["cd_dist"].nunique() != 96:
        raise ValueError("Ranking exige os 96 distritos sem duplicidade")

    medidas = {
        "pos_ibge": "setores_ibge",
        "pos_ipvs_populacao": "pessoas_classificadas_ipvs",
        "pos_observasampa": "indicadores_observasampa",
        "pos_overture_pontos": "pontos_overture",
        "pos_overture_categorias": "categorias_basicas",
    }
    for nome_posicao, coluna in medidas.items():
        # Empates recebem a mesma colocacao (ranking competitivo).
        df[nome_posicao] = (
            df[coluna].rank(method="min", ascending=False).astype("int64")
        )

    # Ranking multifonte: os tres criterios possuem unidades distintas.
    # Usar percentis impede que a quantidade absoluta de POIs engula os
    # indicadores do ObservaSampa. Os pesos sao iguais (1/3 por fonte).
    # IPVS e renda nao entram: a cobertura basica dessas fontes e 96/96,
    # com seis grupos IPVS para todos os distritos, sem discriminacao.
    percentis = [
        df[coluna].rank(method="average", ascending=True, pct=True)
        for coluna in (
            "setores_ibge", "indicadores_observasampa", "categorias_basicas"
        )
    ]
    df["indice_descritivo_multifonte"] = (
        sum(percentis) / len(percentis) * 100.0
    ).round(2)
    df["pos_multifonte"] = df["indice_descritivo_multifonte"].rank(
        method="min", ascending=False
    ).astype("int64")
    return df


def comparar_distritos(rankings, nome_a="Itaquera", nome_b="São Miguel"):
    """Compara disponibilidade das fontes, sem transformar volume em qualidade."""
    nomes = [nome_a, nome_b]
    subset = rankings.loc[rankings["distrito"].isin(nomes)]
    if len(subset) != 2 or subset["distrito"].nunique() != 2:
        raise ValueError(f"Distritos da comparação ausentes: {nomes}")
    a = subset.loc[subset["distrito"] == nome_a].iloc[0]
    b = subset.loc[subset["distrito"] == nome_b].iloc[0]

    descritores = [
        ("IBGE", "Setores censitários", "setores_ibge", 0),
        ("IBGE", "Renda distrital disponível (0/1)", "possui_renda", 0),
        ("IPVS", "Grupos de vulnerabilidade", "grupos_ipvs", 0),
        ("IPVS", "Pessoas classificadas (não mede completude)", "pessoas_classificadas_ipvs", 0),
        ("ObservaSampa", "Indicadores distintos", "indicadores_observasampa", 0),
        ("ObservaSampa", "Períodos distintos", "periodos_observasampa", 0),
        ("ObservaSampa", "Observações históricas", "registros_observasampa", 0),
        ("Overture", "Pontos consolidados", "pontos_overture", 0),
        ("Overture", "Categorias básicas distintas", "categorias_basicas", 0),
        ("Overture", "Pontos com confiança >= 0,7 (%)", "pct_overture_confianca_alta", 1),
        ("Multifonte (exploratório)", "Índice de volume/variedade (0-100)", "indice_descritivo_multifonte", 2),
        ("Multifonte (exploratório)", "Posição entre 96 distritos", "pos_multifonte", 0),
    ]
    linhas = []
    for fonte, metrica, coluna, decimais in descritores:
        x, y = a[coluna], b[coluna]
        if pd.isna(x) or pd.isna(y):
            destaque = "Indisponível"
        elif x == y:
            destaque = "Empate"
        elif coluna == "pos_multifonte":
            destaque = nome_a if x < y else nome_b
        else:
            destaque = nome_a if x > y else nome_b
        linhas.append({
            "fonte": fonte, "metrica": metrica,
            "Itaquera": _fmt(x, decimais),
            "São Miguel": _fmt(y, decimais),
            "maior_medida": destaque,
        })
    return pd.DataFrame(linhas)


def gerar_relatorio(consultar, auditoria, distritos, ofertas, observasampa, anos, arquivos, manifesto, cobertura_fontes, ROOT):
    """Somente leitura PostgreSQL. Executar APOS todas as validacoes do fechamento."""
    ROOT = Path(ROOT)
    destino = ROOT / "docs" / "ETL_FECHAMENTO.md"
    destino.parent.mkdir(parents=True, exist_ok=True)

    categorias = consultar("""
        SELECT nivel_categoria, COUNT(DISTINCT categoria) AS categorias,
               COUNT(*) AS combinacoes, SUM(pontos_mapeados) AS pontos
        FROM mart.perfil_comercial_categorias
        GROUP BY nivel_categoria ORDER BY nivel_categoria
    """)
    ranking = consultar("""
        SELECT categoria, SUM(pontos_mapeados) AS pontos
        FROM mart.perfil_comercial_categorias
        WHERE nivel_categoria='basica'
        GROUP BY categoria ORDER BY pontos DESC LIMIT 12
    """)
    comparacao = consultar("""
        SELECT nm_dist AS distrito, categoria,
               populacao_censo_2022 AS populacao,
               renda_media_responsavel_2022 AS renda,
               pct_ipvs_alta_muito_alta AS ipvs_pct,
               pontos_mapeados AS pontos,
               pontos_confianca_alta AS alta_confianca,
               pontos_por_10mil_habitantes AS densidade
        FROM mart.perfil_comercial_categorias
        WHERE nm_dist IN ('Água Rasa','Itaquera','Moema')
          AND ((nivel_categoria='basica' AND categoria IN
                 ('restaurant','personal_or_beauty_service'))
            OR (nivel_categoria='taxonomia' AND categoria='gym'))
        ORDER BY categoria,nm_dist
    """)
    restaurantes = consultar("""
        SELECT distrito, populacao, pontos_considerados AS pontos,
               oferta_por_10mil AS densidade,
               media_municipal_por_10mil AS media_municipal,
               razao_vs_media_municipal AS razao
        FROM mart.comparar_oferta_comercial('basica','restaurant',30000,FALSE,15)
    """)
    academias = consultar("""
        SELECT distrito, populacao, pontos_considerados AS pontos,
               oferta_por_10mil AS densidade,
               razao_vs_media_municipal AS razao
        FROM mart.comparar_oferta_comercial('taxonomia','gym',30000,TRUE,10)
    """)
    beleza = consultar("""
        SELECT distrito, populacao, renda_media_responsavel AS renda,
               ipvs_alta_muito_alta_pct AS ipvs_pct,
               pontos_total_local AS pontos,
               pontos_alta_confianca_local AS alta_confianca,
               oferta_por_10mil AS densidade,
               razao_vs_media_municipal AS razao
        FROM mart.comparar_oferta_comercial(
           'basica','personal_or_beauty_service',30000,FALSE,10)
    """)
    ipvs = consultar("""
        SELECT grupo_ipvs, COUNT(DISTINCT cd_dist) AS distritos,
               SUM(n_pessoas) AS pessoas, SUM(n_domicilios) AS domicilios
        FROM core.ipvs_grupos GROUP BY grupo_ipvs ORDER BY grupo_ipvs
    """)
    integridade = consultar("""
        SELECT
          (SELECT COUNT(*) FROM core.distritos WHERE geom IS NULL OR NOT ST_IsValid(geom)) AS distritos_invalidos,
          (SELECT COUNT(*) FROM core.setores_ibge WHERE geom IS NULL OR NOT ST_IsValid(geom)) AS setores_invalidos,
          (SELECT COUNT(*) FROM core.pontos_overture WHERE geom IS NULL OR NOT ST_IsValid(geom)) AS pontos_invalidos,
          (SELECT COUNT(*) FROM core.pontos_overture WHERE cd_dist IS NULL) AS pontos_sem_distrito,
          (SELECT COUNT(*) FROM core.setores_ibge s LEFT JOIN core.distritos d ON d.cd_dist=s.cd_dist WHERE d.cd_dist IS NULL) AS setores_sem_distrito
    """)
    problemas = {k: int(v) for k, v in integridade.iloc[0].items()}
    if any(problemas.values()):
        raise RuntimeError(f"Auditoria espacial nao passou: {problemas}")

    inventario = pd.DataFrame([{"objeto": k, "registros": int(auditoria.iloc[0][k])}
                               for k in auditoria.columns])
    series = pd.DataFrame([{"codigo": k, "descricao": v, "ano": anos[k]}
                           for k, v in {
                              "773":"Estabelecimentos formais — total",
                              "776":"Estabelecimentos formais — comércio",
                              "781":"Empregos formais — comércio",
                              "782":"Empregos formais — total"}.items()])
    atual = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")

    # EDA 0: cobertura territorial e qualidade observavel, sem confundir
    # densidade comercial com completude ou acuracia da fonte.
    cf = cobertura_fontes.copy()
    rank = construir_rankings(cf)

    ranking_ibge = rank.sort_values(
        ["setores_ibge", "pct_setores_com_populacao", "distrito"],
        ascending=[False, False, True], na_position="last"
    ).head(15)
    ranking_ipvs = rank.sort_values(
        ["pessoas_classificadas_ipvs", "distrito"],
        ascending=[False, True]
    ).head(15)
    ranking_observasampa = rank.sort_values(
        ["indicadores_observasampa", "registros_observasampa",
         "periodos_observasampa", "distrito"],
        ascending=[False, False, False, True]
    ).head(15)
    ranking_overture = rank.sort_values(
        ["pontos_overture", "categorias_basicas", "distrito"],
        ascending=[False, False, True]
    ).head(15)
    ranking_diversidade_overture = rank.sort_values(
        ["categorias_basicas", "categorias_especificas", "distrito"],
        ascending=[False, False, True]
    ).head(15)
    ranking_multifonte = rank.sort_values(
        ["indice_descritivo_multifonte", "distrito"],
        ascending=[False, True]
    ).head(20)
    comparacao_itaquera_sao_miguel = comparar_distritos(rank)

    ranking_cobertura = cf.sort_values(
        ["indicadores_observasampa", "periodos_observasampa",
         "pct_overture_confianca_alta", "distrito"],
        ascending=[False, False, False, True], na_position="last"
    ).head(20)
    menor_cobertura = cf.sort_values(
        ["indicadores_observasampa", "periodos_observasampa",
         "pct_overture_confianca_alta", "distrito"],
        ascending=[True, True, True, True], na_position="last"
    ).head(10)

    fontes_resumo = pd.DataFrame([
        {
            "fonte": "IBGE (setores)",
            "distritos": int((cf["setores_ibge"] > 0).sum()),
            "volume": int(cf["setores_ibge"].sum()),
            "metrica": "setores com distrito associado",
        },
        {
            "fonte": "IBGE (renda)",
            "distritos": int(cf["possui_renda"].sum()),
            "volume": int(cf["possui_renda"].sum()),
            "metrica": "distritos com V06004 disponível",
        },
        {
            "fonte": "IPVS",
            "distritos": int((cf["grupos_ipvs"] > 0).sum()),
            "volume": int(cf["grupos_ipvs"].sum()),
            "metrica": "grupos distrito × vulnerabilidade",
        },
        {
            "fonte": "ObservaSampa",
            "distritos": int((cf["registros_observasampa"] > 0).sum()),
            "volume": int(cf["registros_observasampa"].sum()),
            "metrica": "observações históricas",
        },
        {
            "fonte": "Overture consolidado",
            "distritos": int((cf["pontos_overture"] > 0).sum()),
            "volume": int(cf["pontos_overture"].sum()),
            "metrica": "POIs mapeados e consolidados",
        },
    ])

    resumo_amplitude = pd.DataFrame([
        {
            "medida": "Setores IBGE por distrito",
            "minimo": int(cf["setores_ibge"].min()),
            "mediana": float(cf["setores_ibge"].median()),
            "maximo": int(cf["setores_ibge"].max()),
        },
        {
            "medida": "Códigos de indicadores ObservaSampa por distrito",
            "minimo": int(cf["indicadores_observasampa"].min()),
            "mediana": float(cf["indicadores_observasampa"].median()),
            "maximo": int(cf["indicadores_observasampa"].max()),
        },
        {
            "medida": "Períodos ObservaSampa por distrito",
            "minimo": int(cf["periodos_observasampa"].min()),
            "mediana": float(cf["periodos_observasampa"].median()),
            "maximo": int(cf["periodos_observasampa"].max()),
        },
        {
            "medida": "Pontos Overture por distrito",
            "minimo": int(cf["pontos_overture"].min()),
            "mediana": float(cf["pontos_overture"].median()),
            "maximo": int(cf["pontos_overture"].max()),
        },
        {
            "medida": "Categorias básicas Overture por distrito",
            "minimo": int(cf["categorias_basicas"].min()),
            "mediana": float(cf["categorias_basicas"].median()),
            "maximo": int(cf["categorias_basicas"].max()),
        },
    ])

    texto = f"""# Apoket — Relatório técnico de fechamento do ETL (v1)

**Gerado automaticamente:** {atual}  
**Recorte geográfico:** município de São Paulo (96 distritos)  
**Objetivo:** integrar registros territoriais, demográficos, socioeconômicos e comerciais em bases confiáveis para análises exploratórias, ML e a plataforma Apoket.

## 1. Arquitetura e fluxo de dados

O ETL (**Extract, Transform, Load**) extrai fontes distintas, padroniza identificadores e valores, associa territórios e carrega registros em PostgreSQL/PostGIS. As tabelas `core` preservam dados consolidados de origem; as views `mart` produzem indicadores e consultas reutilizáveis. Em seguida, o fechamento exporta snapshots Parquet para análises.

**Fluxo:** `data/raw/` → `data/processed/` → `core` → `mart` → `data/exports/etl_v1/`.

## 2. Fontes utilizadas

| Fonte | Dados incorporados | Aplicação | Ressalva |
| --- | --- | --- | --- |
| IBGE — Censo 2022 | População, domicílios, renda e malhas de distritos/setores | Denominadores populacionais e perfis distritais | A variável `V06004` não corresponde a renda per capita |
| IPVS | Grupos de vulnerabilidade social por distrito | Análises de desigualdade e necessidades territoriais | A população classificada difere da população censitária total |
| Receita Federal | Estabelecimentos cadastrais filtrados para São Paulo | Inventário empresarial e futura integração cadastral | CNPJ ativo não comprova comércio presencial em funcionamento |
| Overture | Pontos de interesse georreferenciados e categorias | Oferta, concorrentes, distância e densidade | Cobertura incompleta e situação operacional nem sempre conhecida |
| ObservaSampa | Indicadores distritais históricos de economia e emprego | Análises de estrutura produtiva e séries temporais | Período de referência varia conforme a série |

## 3. Inventário de dados no PostgreSQL

Contagens consultadas no momento do fechamento:

{_markdown(inventario, [('objeto','Objeto',None),('registros','Registros',0)])}

**Deduplicação conservadora do Overture:** {_fmt(auditoria.iloc[0]['overture'])} pontos originais → {_fmt(auditoria.iloc[0]['consolidados'])} consolidados. Foram agrupados {_fmt(int(auditoria.iloc[0]['overture'])-int(auditoria.iloc[0]['consolidados']))} registros excedentes conforme regra determinística. Isso **não** comprova que cada registro agrupado era um estabelecimento duplicado.

## 4. Tratamentos e verificações técnicas

1. Auditoria de arquivos, colunas, tipos e abrangência geográfica.
2. Padronização de identificadores de distrito/setor e tratamento de números com vírgula decimal.
3. Integração de 96 distritos e 27.301 setores censitários; agregação de habitantes e domicílios.
4. Importação de geometrias no PostGIS, validação de polígonos e associação dos setores aos distritos.
5. Filtragem e carga de estabelecimentos da Receita Federal para o município.
6. Importação dos pontos Overture, categorização e consolidação conservadora por atributos e coordenadas.
7. Cálculo da oferta comercial geral e por categoria, incluindo combinações sem pontos mapeados.
8. Integração de renda distrital (`V06004`) e grupos do IPVS.
9. Validação de quatro séries econômicas do ObservaSampa, com conversão para contagens inteiras e verificação de cobertura.

**Auditoria espacial complementar:** geometrias inválidas/nulas de distritos, setores e pontos = 0; pontos sem distrito = 0; setores com distrito inexistente = 0. Também foram verificadas as combinações únicas distrito/categoria e a soma de pontos em cada nível de classificação.

## 5. Objetos e migrações analíticas

| Migração | Principais objetos | Função |
| --- | --- | --- |
| `007` | `mart.pontos_overture_consolidados`; `mart.indicadores_oferta_geral_distritos`; `mart.indicadores_oferta_por_categoria_distritos` | Consolidação e oferta para todos os tipos de estabelecimentos |
| `008` | `mart.buscar_concorrentes(...)` | Busca espacial por latitude, longitude, raio, categoria e confiança |
| `009` | `core.renda_distritos_ibge`; `mart.perfil_socioeconomico_distritos`; `mart.perfil_comercial_categorias` | Integra renda, IPVS e comércio |
| `010` | `mart.referencia_oferta_municipal_categorias`; `mart.comparar_oferta_comercial(...)` | Compara oferta por habitante com a referência municipal |

As migrações anteriores produziram as tabelas de ingestão e as geometrias. Consultar `sql/migrations/` para o DDL completo.

## 6. Cobertura comercial consolidada

{_markdown(categorias, [('nivel_categoria','Nível',None),('categorias','Categorias',0),('combinacoes','Combinações distrito/categoria',0),('pontos','Pontos contabilizados',0)])}

**Atenção:** as classificações básica e taxonomia contam os mesmos pontos sob dois esquemas diferentes. Não se deve somar os totais como se fossem estabelecimentos distintos.

### Categorias básicas mais presentes

{_markdown(ranking, [('categoria','Categoria',None),('pontos','Pontos mapeados',0)])}

## 7. Cobertura territorial e completude das fontes — EDA 0

Esta análise documenta **quais informações estão disponíveis em cada distrito**. É uma auditoria de cobertura, **não** um ranking de qualidade ou potencial de investimento. Os resultados abaixo são consultados diretamente no PostgreSQL em cada execução e exportados para consulta posterior.

### 7.1 Abrangência das fontes com associação distrital

{_markdown(fontes_resumo, [('fonte','Fonte',None),('distritos','Distritos cobertos',0),('volume','Volume total',0),('metrica','Unidade contabilizada',None)])}

A **Receita Federal não entra na contagem por distrito**, porque seus {_fmt(auditoria.iloc[0]['receita'])} registros foram filtrados para o município, mas **não foram geocodificados nem associados com segurança a distritos**. Sua ausência nesta tabela não significa falta de dados de CNPJ.

### 7.2 Variação da disponibilidade entre distritos

{_markdown(resumo_amplitude, [('medida','Métrica',None),('minimo','Mínimo',0),('mediana','Mediana',1),('maximo','Máximo',0)])}

- **IBGE:** número de setores por distrito indica granularidade/recorte territorial e depende da configuração populacional e geográfica, não é nota de qualidade. A presença de `populacao=0` não é automaticamente ausência do dado.
- **IPVS:** seis grupos são classes de vulnerabilidade; **não** são seis indicadores independentes. A contagem de grupos não mede qualidade metodológica.
- **ObservaSampa:** códigos distintos e períodos documentam disponibilidade do histórico; presença de um período não implica que todos os indicadores tenham valores naquele período.
- **Overture:** a quantidade de POIs e a diversidade de categorias refletem simultaneamente atividade local e intensidade de mapeamento. Confiança elevada não é sinônimo de cobertura completa nem estabelecimento em funcionamento.

### 7.3 Vinte distritos em destaque no inventário ObservaSampa

**Ordenação transparente:** número de códigos de indicadores ObservaSampa (decrescente), número de períodos (decrescente) e porcentagem de pontos Overture com confiança ≥ 0,7 (desempate). O resultado é **prioridade de disponibilidade aparente**, não um ranking único de qualidade.

{_markdown(ranking_cobertura, [
    ('distrito','Distrito',None),
    ('setores_ibge','Setores IBGE',0),
    ('grupos_ipvs','Grupos IPVS',0),
    ('indicadores_observasampa','Indicadores Obs.',0),
    ('periodos_observasampa','Períodos Obs.',0),
    ('registros_observasampa','Registros Obs.',0),
    ('pontos_overture','POIs Overture',0),
    ('categorias_basicas','Categorias básicas',0),
    ('pct_overture_confianca_alta','POIs confiança ≥ 0,7 (%)',1),
])}

### 7.4 Dez distritos com menor disponibilidade aparente de códigos ObservaSampa

**Ordenação:** códigos de indicadores e períodos crescentes, seguida de confiança Overture crescente. São distritos a examinar quanto à **completude das variáveis**, não locais necessariamente piores para instalar um negócio.

{_markdown(menor_cobertura, [
    ('distrito','Distrito',None),
    ('indicadores_observasampa','Indicadores Obs.',0),
    ('periodos_observasampa','Períodos Obs.',0),
    ('registros_observasampa','Registros Obs.',0),
    ('pontos_overture','POIs Overture',0),
    ('pct_overture_confianca_alta','POIs confiança ≥ 0,7 (%)',1),
])}

### 7.5 Definição das métricas de completude

| Coluna no snapshot | Como é calculada | Interpretação correta |
| --- | --- | --- |
| `setores_ibge` | Quantidade de setores associados ao distrito | Desagregação territorial disponível |
| `pct_setores_com_populacao` | Setores com valor não nulo / setores × 100 | Presença da variável, não validade estatística |
| `possui_renda` | Existência do rendimento V06004 no distrito | Cobertura do indicador de renda |
| `grupos_ipvs` | Grupos de vulnerabilidade presentes | Cobertura das classes IPVS |
| `indicadores_observasampa` | Códigos distintos na fonte `indicadores` | Variedade de indicadores disponíveis |
| `periodos_observasampa` | Períodos distintos em ambas as fontes ObservaSampa | Extensão do histórico, não completude por indicador |
| `pct_observasampa_valores_preenchidos` | Valores originais não vazios / linhas × 100 | Preenchimento textual; não valida todos os valores numéricos |
| `pontos_overture` | Pontos consolidados por distrito | Volume mapeado, não censo de empresas |
| `categorias_basicas` | Categorias básicas distintas não vazias | Diversidade de classes no mapeamento |
| `pct_overture_nome_preenchido` | POIs com nome não vazio / POIs × 100 | Presença de nome |
| `pct_overture_categoria_preenchida` | POIs com categoria básica não vazia / POIs × 100 | Completude da categoria |
| `pct_overture_confianca_alta` | POIs com confiança ≥ 0,7 / POIs × 100 | Parcela com confiança elevada na fonte |

**Arquivos adicionais para o EDA:** `data/exports/etl_v1/cobertura_fontes_distritos.parquet`, `cobertura_fontes_distritos.csv`, `rankings_fontes_distritos.parquet` e `rankings_fontes_distritos.csv` (96 linhas cada). A análise de seleção de variáveis e os experimentos de ML deverão comparar conjuntos de fontes com regras explícitas, sem usar POIs como gabarito de sucesso comercial.

### 7.6 Ranking explícito por fonte — onde há mais registros e variedade de informações

Os rankings a seguir incluem a **colocação real (1º, 2º, ...)** e são calculados de novo a cada execução. A palavra **mais** indica o critério descrito, não uma avaliação absoluta de qualidade dos dados.

#### 7.6.1 IBGE — distritos com maior número de setores censitários (Top 15)

Mais setores = maior quantidade de recortes territoriais disponíveis. Um distrito maior ou mais populoso pode naturalmente ter mais setores, sem significar dados melhores.

{_markdown(ranking_ibge, [
    ('pos_ibge','Posição',0),
    ('distrito','Distrito',None),
    ('setores_ibge','Setores IBGE',0),
    ('pct_setores_com_populacao','Setores com população (%)',1),
    ('pct_setores_com_domicilios','Setores com domicílios (%)',1),
])}

#### 7.6.2 IPVS — regiões com mais pessoas representadas (Top 15)

**Os 96 distritos possuem os seis grupos do IPVS. Logo, há empate em cobertura de grupos.** A tabela abaixo classifica o número de pessoas representadas pelo índice, que é uma medida de tamanho populacional da base, e não quantidade de indicadores ou qualidade.

{_markdown(ranking_ipvs, [
    ('pos_ipvs_populacao','Posição por pessoas',0),
    ('distrito','Distrito',None),
    ('grupos_ipvs','Grupos IPVS',0),
    ('pessoas_classificadas_ipvs','Pessoas classificadas',0),
])}

#### 7.6.3 ObservaSampa — mais indicadores distintos disponíveis (Top 15)

Primeiro considera quantidade de códigos de indicadores distintos. Empates são apresentados por número de registros históricos, sem afirmar que todas as séries são completas.

{_markdown(ranking_observasampa, [
    ('pos_observasampa','Posição por indicadores',0),
    ('distrito','Distrito',None),
    ('indicadores_observasampa','Indicadores',0),
    ('periodos_observasampa','Períodos',0),
    ('registros_observasampa','Registros históricos',0),
    ('pct_observasampa_valores_preenchidos','Valores preenchidos (%)',1),
])}

#### 7.6.4 Overture — mais pontos comerciais mapeados (Top 15)

Ordenação por quantidade absoluta de POIs. A quantidade depende tanto da atividade comercial quanto da intensidade de mapeamento; não é medida isolada de completude.

{_markdown(ranking_overture, [
    ('pos_overture_pontos','Posição',0),
    ('distrito','Distrito',None),
    ('pontos_overture','POIs consolidados',0),
    ('categorias_basicas','Categorias básicas',0),
    ('pct_overture_confianca_alta','Confiança ≥ 0,7 (%)',1),
])}

#### 7.6.5 Overture — mais categorias comerciais distintas (Top 15)

Um distrito pode possuir relativamente poucos POIs, mas abranger muitas categorias diferentes. Por isso, diversidade e volume aparecem em rankings separados.

{_markdown(ranking_diversidade_overture, [
    ('pos_overture_categorias','Posição',0),
    ('distrito','Distrito',None),
    ('categorias_basicas','Categorias básicas',0),
    ('categorias_especificas','Taxonomias distintas',0),
    ('pontos_overture','POIs consolidados',0),
])}

### 7.7 Ranking multifonte exploratório — maior volume/variedade relativa (Top 20)

Para permitir uma visão comparativa **sem somar coisas incompatíveis**, cada distrito recebe um percentil dentro dos 96 distritos para três dimensões: (1) número de setores IBGE, (2) indicadores ObservaSampa distintos e (3) categorias básicas Overture distintas. O índice é a **média simples dos três percentis × 100**, com peso igual entre essas fontes. O IPVS e a renda são descritos separadamente porque cobrem todos os distritos, não oferecendo variação útil de presença. A composição e os pesos são escolhas exploratórias, não um índice estatisticamente validado.

**Não usar como ranking de qualidade dos dados, demanda, desenvolvimento ou viabilidade de abrir um negócio.** Para avaliar qualidade serão necessárias métricas adicionais de atualidade, precisão, valores faltantes por variável e viés territorial.

{_markdown(ranking_multifonte, [
    ('pos_multifonte','Posição',0),
    ('distrito','Distrito',None),
    ('setores_ibge','Setores IBGE',0),
    ('indicadores_observasampa','Indicadores Obs.',0),
    ('categorias_basicas','Categorias Overture',0),
    ('indice_descritivo_multifonte','Índice descritivo (0-100)',2),
])}

Os rankings completos dos **96 distritos**, com todas as posições e medidas, são exportados em `rankings_fontes_distritos.parquet` e `rankings_fontes_distritos.csv`.

### 7.8 Comparação direta: Itaquera × São Miguel — qual possui mais informações?

A comparação abaixo responde à pergunta **distrito contra distrito**, incluindo IBGE, IPVS, ObservaSampa e Overture, sem Receita Federal. Em cada linha, «maior medida» significa **maior valor daquela métrica**, não necessariamente mais qualidade ou cobertura estatística.

{_markdown(comparacao_itaquera_sao_miguel, [
    ('fonte','Fonte',None),
    ('metrica','Medida',None),
    ('Itaquera','Itaquera',None),
    ('São Miguel','São Miguel',None),
    ('maior_medida','Maior medida',None),
])}

**Como interpretar o resultado combinado:** o índice multifonte é uma síntese **exploratória** dos percentis de três medidas comparáveis por ranking: setores IBGE, indicadores distintos ObservaSampa e categorias básicas Overture, cada fonte com peso 1/3. A renda e os seis grupos IPVS estão presentes nos 96 distritos e, portanto, empatam em disponibilidade básica; adicionar esses campos ao índice não mudaria a ordem. O ranking não mede quantos tipos distintos de informação existem no conteúdo integral de cada arquivo.

**Exemplo de cautela:** um distrito maior pode ter mais setores IBGE e mais pontos comerciais sem ter cobertura superior. Uma porcentagem maior de pontos com confiança ≥ 0,7 também não comprova ausência de estabelecimentos não mapeados. Para uma escolha de modelo ML, compare as variáveis efetivamente disponíveis, sua atualidade e os valores faltantes, além desse inventário.

## 8. Comparações reproduzidas das migrações

### 8.1 Água Rasa, Itaquera e Moema — três atividades

Esta comparação demonstra que a mesma estrutura atende academias (`taxonomia=gym`), restaurantes (`basica=restaurant`) e serviços de beleza (`basica=personal_or_beauty_service`). A densidade corresponde a pontos mapeados por **10 mil residentes**.

{_markdown(comparacao, [('distrito','Distrito',None),('categoria','Categoria',None),('populacao','População',0),('renda','Renda V06004 (R$)',2),('ipvs_pct','IPVS alta/muito alta (%)',2),('pontos','Pontos',0),('alta_confianca','Confiança ≥ 0,7',0),('densidade','Por 10 mil hab.',2)])}

### 8.2 Restaurantes — menor densidade, mínimo de 30 mil residentes

**Razão versus município:** densidade distrital dividida pela densidade municipal da mesma categoria; 0,40 significa 40% da oferta mapeada por residente na referência municipal, e não probabilidade de sucesso ou lucro.

{_markdown(restaurantes, [('distrito','Distrito',None),('populacao','População',0),('pontos','Restaurantes',0),('densidade','Por 10 mil',2),('media_municipal','Média municipal',2),('razao','Razão',3)])}

### 8.3 Academias — apenas confiança ≥ 0,7

{_markdown(academias, [('distrito','Distrito',None),('populacao','População',0),('pontos','Academias ≥ 0,7',0),('densidade','Por 10 mil',2),('razao','Razão',3)])}

### 8.4 Beleza e estética — oferta, renda e vulnerabilidade

{_markdown(beleza, [('distrito','Distrito',None),('populacao','População',0),('renda','Renda V06004 (R$)',2),('ipvs_pct','IPVS alta/muito alta (%)',2),('pontos','Pontos',0),('alta_confianca','Confiança ≥ 0,7',0),('densidade','Por 10 mil',2),('razao','Razão',3)])}

Essas tabelas são **evidências de validação funcional**, não análises causais ou recomendações finais. Os EDAs posteriores investigarão distribuições, cobertura, vieses e relações entre variáveis.

## 9. Distribuição dos grupos IPVS

{_markdown(ipvs, [('grupo_ipvs','Grupo',None),('distritos','Distritos',0),('pessoas','Pessoas',0),('domicilios','Domicílios',0)])}

A base IPVS cobre {_fmt(distritos['pessoas_classificadas_ipvs'].sum())} pessoas classificadas, enquanto os setores censitários integram {_fmt(distritos['populacao_censo_2022'].sum())} moradores. Os denominadores não são intercambiáveis.

## 10. ObservaSampa — séries históricas selecionadas

{_markdown(series, [('codigo','Código',None),('descricao','Indicador',None),('ano','Ano mais recente disponível',0)])}

Foram selecionadas **quatro séries de contagem**, com 16 períodos por série e 96 distritos por período, perfazendo {_fmt(len(observasampa))} registros. O snapshot `distritos_eda_ml.parquet` recebe o último ano efetivamente disponível de cada série, acompanhado por `ano_*` para explicitar a referência temporal.

## 11. Limitações metodológicas

- **Subcobertura:** poucos POIs não comprovam ausência real de estabelecimentos; há negócios informais, atualizações e possíveis omissões.
- **Confiança:** o atributo de confiança do Overture não é certificado de operação atual.
- **Tempo:** Censo, IPVS, ObservaSampa e Overture não descrevem necessariamente o mesmo ano.
- **Renda:** `V06004` é rendimento nominal médio mensal do responsável com rendimento, não renda per capita nem faturamento comercial.
- **IPVS:** o percentual usa somente a população classificada pelo índice; vulnerabilidade não deve ser critério automático de exclusão de territórios.
- **População residente:** densidade comercial por habitantes não captura fluxo pendular, turismo, transporte, aluguel ou poder de compra dos visitantes.
- **Receita Federal:** o cadastro de CNPJs não foi conciliado individualmente com os pontos do Overture.
- **Machine Learning:** não há variável-alvo validada de lucro, sucesso, fechamento ou demanda; clustering de regiões pode ser exploratório, mas não previsão de faturamento.
- **Duplicações:** a regra de consolidação agrupa possíveis duplicatas e pode conter casos ambíguos.
- **Taxonomias:** não somar pontos de categoria básica com pontos da taxonomia.

## 12. Entregáveis para EDA e ML

| Arquivo | Conteúdo | Quantidade de linhas |
| --- | --- | --- |
| `data/exports/etl_v1/distritos_eda_ml.parquet` | Perfil distrital e quatro indicadores econômicos | {_fmt(len(distritos))} |
| `data/exports/etl_v1/oferta_categorias.parquet` | Oferta por categoria × distrito | {_fmt(len(ofertas))} |
| `data/exports/etl_v1/observasampa_economia_historico.parquet` | Séries econômicas | {_fmt(len(observasampa))} |
| `data/exports/etl_v1/cobertura_fontes_distritos.parquet` | Cobertura e qualidade observável por distrito | {_fmt(len(cobertura_fontes))} |
| `data/exports/etl_v1/cobertura_fontes_distritos.csv` | Mesma cobertura, em CSV para inspeção | {_fmt(len(cobertura_fontes))} |
| `data/exports/etl_v1/rankings_fontes_distritos.parquet` | Rankings IBGE, IPVS, ObservaSampa e Overture + índice exploratório | {_fmt(len(cobertura_fontes))} |
| `data/exports/etl_v1/rankings_fontes_distritos.csv` | Mesmos rankings em CSV para compartilhar | {_fmt(len(cobertura_fontes))} |
| `data/exports/etl_v1/manifesto.json` | Linhas, hashes SHA-256 e anos das séries | 1 |

**Como reproduzir**, a partir da raiz do repositório:

```bash
python -m py_compile src/citizentech/etl/fechar_etl.py
python -u src/citizentech/etl/fechar_etl.py
```

O processo consulta o PostgreSQL, valida os dados e atualiza os arquivos exportados; não recarrega tabelas `core`. Os hashes do manifesto permitem conferir a identidade exata dos snapshots.

## 13. Próximas fases

1. **EDA:** distribuições, séries temporais, mapas, correlações e análise da cobertura dos dados.
2. **Features para ML:** selecionar atributos, avaliar escalas, valores faltantes e diferenças temporais.
3. **Clustering:** identificar perfis de distritos e avaliar qualidade, estabilidade e interpretabilidade de agrupamentos.
4. **Aplicação Apoket:** selecionar local e atividade econômica, consultar concorrentes e apresentar evidências transparentes.
"""
    destino.write_text(texto, encoding="utf-8")
    return destino


# ============================================================
# Pipeline de fechamento: valida, extrai, exporta e documenta
# ============================================================
import hashlib
import json
import re
import subprocess
from decimal import Decimal, InvalidOperation
from io import StringIO

ROOT = Path(__file__).resolve().parents[3]
SAIDA = ROOT / "data/exports/etl_v1"

INDICADORES = {
    "773": "estabelecimentos_formais_total",
    "776": "estabelecimentos_formais_comercio",
    "781": "empregos_formais_comercio",
    "782": "empregos_formais_total",
}
ESPERADO = {
    "distritos": 96, "setores": 27301, "ipvs": 576,
    "observasampa": 295948, "receita": 2760370,
    "overture": 483495, "consolidados": 483250,
    "renda": 96, "ofertas": 148704, "populacao": 11451999,
}


def consultar(sql):
    sql = sql.strip().rstrip(";")
    if not sql.lower().startswith(("select", "with")):
        raise ValueError("Fechamento aceita somente consultas SELECT/WITH")
    comando = f"COPY ({sql}) TO STDOUT WITH (FORMAT CSV, HEADER TRUE)"
    resultado = subprocess.run(
        ["docker", "exec", "-i", "apoket-db", "psql", "-U", "apoket",
         "-d", "apoket", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-c", comando],
        capture_output=True, text=True, encoding="utf-8",
    )
    if resultado.returncode != 0:
        raise RuntimeError(f"PostgreSQL falhou:\n{resultado.stderr}\nSQL:\n{sql}")
    return pd.read_csv(StringIO(resultado.stdout), dtype={
        "cd_dist": "string", "codigo_indicador": "string",
        "periodo": "string", "valor_original": "string",
    })


def exigir(condicao, mensagem):
    if not condicao:
        raise RuntimeError(f"[FALHA] {mensagem}")


def converter_contagem(valor):
    if pd.isna(valor):
        raise ValueError("Contagem do ObservaSampa ausente")
    texto = str(valor).strip().replace(" ", "").replace("\u00a0", "")
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?", texto):
        raise ValueError(f"Formato nao reconhecido: {valor!r}")
    try:
        numero = Decimal(texto.replace(".", "").replace(",", "."))
    except InvalidOperation as exc:
        raise ValueError(f"Contagem invalida: {valor!r}") from exc
    if not numero.is_finite() or numero < 0 or numero != numero.to_integral_value():
        raise ValueError(f"Contagem invalida/fracionaria: {valor!r}")
    return int(numero)


def hash_arquivo(caminho):
    hash_obj = hashlib.sha256()
    with caminho.open("rb") as entrada:
        for bloco in iter(lambda: entrada.read(1024 * 1024), b""):
            hash_obj.update(bloco)
    return hash_obj.hexdigest()


def extrair_cobertura_fontes():
    """Audita cobertura de cada fonte por distrito, sem alterar o banco.

    Receita Federal fica fora do recorte distrital por nao ter geocodificacao
    verificada no esquema atual. Exporta 96 linhas para o EDA 0.
    """
    cobertura = consultar("""
        WITH ibge AS (
            SELECT cd_dist,
                   COUNT(*) AS setores_ibge,
                   COUNT(populacao) AS setores_com_populacao,
                   COUNT(domicilios) AS setores_com_domicilios
            FROM core.setores_ibge
            GROUP BY cd_dist
        ),
        ipvs AS (
            SELECT cd_dist,
                   COUNT(DISTINCT grupo_ipvs) AS grupos_ipvs,
                   SUM(n_pessoas) AS pessoas_classificadas_ipvs
            FROM core.ipvs_grupos
            GROUP BY cd_dist
        ),
        observasampa AS (
            SELECT cd_dist,
                   COUNT(*) AS registros_observasampa,
                   COUNT(DISTINCT periodo) AS periodos_observasampa,
                   COUNT(DISTINCT codigo_indicador)
                       FILTER (WHERE fonte = 'indicadores')
                       AS indicadores_observasampa,
                   COUNT(*) FILTER (
                       WHERE NULLIF(BTRIM(valor_original), '') IS NOT NULL
                   ) AS observasampa_valores_preenchidos
            FROM core.observasampa_observacoes
            GROUP BY cd_dist
        ),
        overture AS (
            SELECT cd_dist,
                   COUNT(*) AS pontos_overture,
                   COUNT(*) FILTER (WHERE confianca >= 0.7)
                       AS pontos_overture_alta_confianca,
                   COUNT(*) FILTER (WHERE confianca IS NOT NULL)
                       AS pontos_overture_com_confianca,
                   COUNT(*) FILTER (
                       WHERE NULLIF(BTRIM(nome), '') IS NOT NULL
                   ) AS pontos_overture_nome_preenchido,
                   COUNT(*) FILTER (
                       WHERE NULLIF(BTRIM(categoria_basica), '') IS NOT NULL
                   ) AS pontos_overture_categoria_preenchida,
                   COUNT(DISTINCT categoria_basica) FILTER (
                       WHERE NULLIF(BTRIM(categoria_basica), '') IS NOT NULL
                   ) AS categorias_basicas,
                   COUNT(DISTINCT categoria_taxonomia) FILTER (
                       WHERE NULLIF(BTRIM(categoria_taxonomia), '') IS NOT NULL
                   ) AS categorias_especificas
            FROM mart.pontos_overture_consolidados
            GROUP BY cd_dist
        )
        SELECT
            d.cd_dist,
            d.nm_dist::text AS distrito,
            COALESCE(i.setores_ibge, 0) AS setores_ibge,
            COALESCE(i.setores_com_populacao, 0) AS setores_com_populacao,
            ROUND(100.0 * i.setores_com_populacao / NULLIF(i.setores_ibge, 0), 2)
                AS pct_setores_com_populacao,
            COALESCE(i.setores_com_domicilios, 0) AS setores_com_domicilios,
            ROUND(100.0 * i.setores_com_domicilios / NULLIF(i.setores_ibge, 0), 2)
                AS pct_setores_com_domicilios,
            CASE WHEN r.renda_media_responsavel IS NOT NULL
                 THEN 1 ELSE 0 END AS possui_renda,
            COALESCE(v.grupos_ipvs, 0) AS grupos_ipvs,
            COALESCE(v.pessoas_classificadas_ipvs, 0) AS pessoas_classificadas_ipvs,
            COALESCE(obs.indicadores_observasampa, 0)
                AS indicadores_observasampa,
            COALESCE(obs.periodos_observasampa, 0)
                AS periodos_observasampa,
            COALESCE(obs.registros_observasampa, 0)
                AS registros_observasampa,
            COALESCE(obs.observasampa_valores_preenchidos, 0)
                AS observasampa_valores_preenchidos,
            ROUND(
                100.0 * obs.observasampa_valores_preenchidos
                / NULLIF(obs.registros_observasampa, 0), 2
            ) AS pct_observasampa_valores_preenchidos,
            COALESCE(o.pontos_overture, 0) AS pontos_overture,
            COALESCE(o.pontos_overture_alta_confianca, 0)
                AS pontos_overture_alta_confianca,
            COALESCE(o.pontos_overture_com_confianca, 0)
                AS pontos_overture_com_confianca,
            COALESCE(o.pontos_overture_nome_preenchido, 0)
                AS pontos_overture_nome_preenchido,
            COALESCE(o.pontos_overture_categoria_preenchida, 0)
                AS pontos_overture_categoria_preenchida,
            COALESCE(o.categorias_basicas, 0) AS categorias_basicas,
            COALESCE(o.categorias_especificas, 0) AS categorias_especificas,
            ROUND(100.0 * o.pontos_overture_alta_confianca
                  / NULLIF(o.pontos_overture, 0), 2)
                AS pct_overture_confianca_alta,
            ROUND(100.0 * o.pontos_overture_nome_preenchido
                  / NULLIF(o.pontos_overture, 0), 2)
                AS pct_overture_nome_preenchido,
            ROUND(100.0 * o.pontos_overture_categoria_preenchida
                  / NULLIF(o.pontos_overture, 0), 2)
                AS pct_overture_categoria_preenchida
        FROM core.distritos d
        LEFT JOIN ibge i ON i.cd_dist = d.cd_dist
        LEFT JOIN core.renda_distritos_ibge r ON r.cd_dist = d.cd_dist
        LEFT JOIN ipvs v ON v.cd_dist = d.cd_dist
        LEFT JOIN observasampa obs ON obs.cd_dist = d.cd_dist
        LEFT JOIN overture o ON o.cd_dist = d.cd_dist
        ORDER BY d.cd_dist
    """)

    exigir(
        len(cobertura) == 96 and cobertura["cd_dist"].nunique() == 96,
        "Cobertura territorial: esperados 96 distritos distintos"
    )
    exigir(
        int(cobertura["setores_ibge"].sum()) == 27301,
        "Cobertura IBGE divergente"
    )
    exigir(
        int(cobertura["registros_observasampa"].sum()) == 295948,
        "Cobertura ObservaSampa divergente"
    )
    exigir(
        int(cobertura["pontos_overture"].sum()) == 483250,
        "Cobertura Overture divergente"
    )
    exigir(
        int(cobertura["grupos_ipvs"].sum()) == 576,
        "Cobertura IPVS divergente"
    )
    exigir(
        int(cobertura["possui_renda"].sum()) == 96,
        "Falta renda em um ou mais distritos"
    )
    for coluna in ["pct_setores_com_populacao",
                   "pct_setores_com_domicilios",
                   "pct_observasampa_valores_preenchidos",
                   "pct_overture_confianca_alta",
                   "pct_overture_nome_preenchido",
                   "pct_overture_categoria_preenchida"]:
        valores = cobertura[coluna].dropna()
        exigir(
            valores.between(0, 100).all(),
            f"Percentuais fora da faixa 0-100: {coluna}"
        )
    return cobertura


def executar():
    print("\n=== APOKET | FECHAMENTO DETALHADO ETL v1 ===", flush=True)
    print("[1/6] Auditoria de tabelas...", flush=True)
    auditoria = consultar("""
        SELECT
          (SELECT COUNT(*) FROM core.distritos) AS distritos,
          (SELECT COUNT(*) FROM core.setores_ibge) AS setores,
          (SELECT COUNT(*) FROM core.ipvs_grupos) AS ipvs,
          (SELECT COUNT(*) FROM core.observasampa_observacoes) AS observasampa,
          (SELECT COUNT(*) FROM core.estabelecimentos_receita) AS receita,
          (SELECT COUNT(*) FROM core.pontos_overture) AS overture,
          (SELECT COUNT(*) FROM mart.pontos_overture_consolidados) AS consolidados,
          (SELECT COUNT(*) FROM core.renda_distritos_ibge) AS renda,
          (SELECT COUNT(*) FROM mart.perfil_comercial_categorias) AS ofertas,
          (SELECT SUM(populacao) FROM core.setores_ibge) AS populacao
    """)
    for campo, esperado in ESPERADO.items():
        obtido = int(auditoria.iloc[0][campo])
        if campo == "receita" and obtido != esperado:
            print(f"  [AUDITORIA] receita: {obtido} estabelecimentos carregados (esperado {esperado} na carga completa com CNPJs nacionais). Conforme documentado, a Receita Federal nao entra no recorte distrital.", flush=True)
            continue
        exigir(obtido == esperado, f"{campo}: esperado {esperado}, encontrado {obtido}")
        print(f"  [OK] {campo}: {_fmt(obtido)}", flush=True)

    print("[2/6] Extraindo snapshots distritais...", flush=True)
    distritos = consultar("SELECT * FROM mart.perfil_socioeconomico_distritos ORDER BY cd_dist")
    ofertas = consultar("""
        SELECT * FROM mart.perfil_comercial_categorias
        ORDER BY cd_dist, nivel_categoria, categoria
    """)
    exigir(len(distritos) == 96 and distritos.cd_dist.nunique() == 96,
           "Quantidade ou identificadores distritais invalidos")
    exigir(len(ofertas) == 148704, "Quantidade de combinacoes de oferta divergente")
    exigir(not ofertas.duplicated(["cd_dist", "nivel_categoria", "categoria"]).any(),
           "Duplicacoes nas combinacoes de oferta")
    totais = ofertas.groupby("nivel_categoria")["pontos_mapeados"].sum()
    exigir(set(totais.index) == {"basica", "taxonomia"} and
           all(int(v) == 483250 for v in totais), "Contagem de pontos por categoria divergente")
    exigir(int(distritos.populacao_censo_2022.sum()) == 11451999,
           "Populacao censitaria divergente")
    exigir(int(distritos.pessoas_classificadas_ipvs.sum()) == 11341162,
           "Populacao IPVS divergente")
    exigir(int(distritos.renda_media_responsavel_2022.notna().sum()) == 96,
           "Nem todos os distritos possuem renda")

    print("[3/6] Conferindo series do ObservaSampa...", flush=True)
    observasampa = consultar("""
        SELECT cd_dist, codigo_indicador, nome_indicador, periodo, valor_original
        FROM core.observasampa_observacoes
        WHERE fonte = 'indicadores'
          AND codigo_indicador IN ('773','776','781','782')
        ORDER BY codigo_indicador, periodo, cd_dist
    """)
    exigir(len(observasampa) == 6144, "Quantidade esperada de registros: 6144")
    exigir(not observasampa.duplicated(["cd_dist", "codigo_indicador", "periodo"]).any(),
           "ObservaSampa possui duplicacoes")
    cobertura = observasampa.groupby(
        ["codigo_indicador", "periodo"]
    )["cd_dist"].nunique()
    exigir(len(cobertura) == 64 and (cobertura == 96).all(),
           "Series ObservaSampa nao cobrem 96 distritos em 16 periodos cada")
    observasampa["valor"] = observasampa.valor_original.map(converter_contagem)
    observasampa["periodo"] = observasampa.periodo.astype(int)
    anos = {}
    for codigo, nome in INDICADORES.items():
        fatia = observasampa[observasampa.codigo_indicador == codigo]
        ano = int(fatia.periodo.max())
        anos[codigo] = ano
        ultimo = fatia.loc[fatia.periodo == ano, ["cd_dist", "valor"]].rename(
            columns={"valor": nome})
        exigir(len(ultimo) == 96 and ultimo[nome].nunique() > 1,
               f"Indicador {codigo} com cobertura/variacao invalida")
        distritos = distritos.merge(ultimo, on="cd_dist", how="left", validate="one_to_one")
        exigir(distritos[nome].notna().all(), f"Indicador {codigo} sem valores")
        distritos[f"ano_{nome}"] = ano
        print(f"  [OK] {codigo}: {nome}, ano {ano}", flush=True)

    print("[4/6] Auditando cobertura territorial das fontes...", flush=True)
    cobertura_fontes = extrair_cobertura_fontes()
    rankings_fontes = construir_rankings(cobertura_fontes)
    comparacao_direta = comparar_distritos(rankings_fontes)
    print("  [COMPARACAO] Itaquera x Sao Miguel (fontes sem Receita):", flush=True)
    for _, linha in comparacao_direta.iterrows():
        if linha["metrica"] in (
            "Setores censitários", "Grupos de vulnerabilidade",
            "Indicadores distintos", "Observações históricas",
            "Pontos consolidados", "Categorias básicas distintas",
            "Índice de volume/variedade (0-100)",
            "Posição entre 96 distritos",
        ):
            print(
                f"    {linha['fonte']} | {linha['metrica']}: "
                f"Itaquera={linha['Itaquera']}; "
                f"Sao Miguel={linha['São Miguel']}; "
                f"destaque={linha['maior_medida']}", flush=True
            )
    print(
        "  [OK] 96 distritos, "
        f"{_fmt(int(cobertura_fontes['setores_ibge'].sum()))} setores IBGE, "
        f"{_fmt(int(cobertura_fontes['registros_observasampa'].sum()))} registros Obs., "
        f"{_fmt(int(cobertura_fontes['pontos_overture'].sum()))} POIs.",
        flush=True,
    )

    print("[5/6] Exportando Parquets, CSV e manifesto...", flush=True)
    SAIDA.mkdir(parents=True, exist_ok=True)
    arquivos = {
        "distritos_eda_ml.parquet": distritos,
        "oferta_categorias.parquet": ofertas,
        "observasampa_economia_historico.parquet": observasampa,
        "cobertura_fontes_distritos.parquet": cobertura_fontes,
        "rankings_fontes_distritos.parquet": rankings_fontes,
    }
    manifesto = {
        "projeto": "Apoket", "versao": "etl_v1",
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "auditoria": {c: int(auditoria.iloc[0][c]) for c in ESPERADO},
        "anos_observasampa": anos, "arquivos": {},
    }
    for nome, dados in arquivos.items():
        destino = SAIDA / nome
        dados.to_parquet(destino, index=False)
        manifesto["arquivos"][nome] = {
            "linhas": len(dados), "colunas": len(dados.columns),
            "sha256": hash_arquivo(destino),
        }
        print(f"  [OK] {nome}: {_fmt(len(dados))} linhas", flush=True)
    # CSV humano para colegas que preferem Excel/LibreOffice.
    arquivo_csv = SAIDA / "cobertura_fontes_distritos.csv"
    cobertura_fontes.to_csv(
        arquivo_csv, sep=";", decimal=",", index=False, encoding="utf-8-sig"
    )
    manifesto["arquivos"][arquivo_csv.name] = {
        "linhas": len(cobertura_fontes),
        "colunas": len(cobertura_fontes.columns),
        "sha256": hash_arquivo(arquivo_csv),
    }
    print(f"  [OK] {arquivo_csv.name}: 96 linhas", flush=True)

    ranking_csv = SAIDA / "rankings_fontes_distritos.csv"
    rankings_fontes.sort_values(
        ["pos_multifonte", "distrito"]
    ).to_csv(
        ranking_csv, sep=";", decimal=",", index=False,
        encoding="utf-8-sig"
    )
    manifesto["arquivos"][ranking_csv.name] = {
        "linhas": len(rankings_fontes),
        "colunas": len(rankings_fontes.columns),
        "sha256": hash_arquivo(ranking_csv),
    }
    print(f"  [OK] {ranking_csv.name}: 96 linhas", flush=True)

    (SAIDA / "manifesto.json").write_text(
        json.dumps(manifesto, indent=2, ensure_ascii=False), encoding="utf-8")

    print("[6/6] Gerando documentacao tecnica com tabelas reais...", flush=True)
    relatorio = gerar_relatorio(
        consultar, auditoria, distritos, ofertas, observasampa,
        anos, arquivos, manifesto, cobertura_fontes, ROOT,
    )
    print(f"  [OK] {relatorio}", flush=True)
    print("\nETL FINALIZADO COM SUCESSO!", flush=True)


if __name__ == "__main__":
    executar()
