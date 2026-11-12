# APOKET | Status da área de Dados (Renan)

**Atualizado em:** 12/11/2026 · **Responsável:** Renan · **Prazo da entrega:** 19/11/2026

Este documento resume o que já foi **feito e verificado** na parte de arquitetura e engenharia de dados, o que **falta**, e o que cada pessoa do time já pode usar. Itens marcados como _hipótese_ ou _não testado_ ainda não são decisões.

---

## 1. Resumo em 30 segundos

- **Pronto:** banco PostgreSQL 17 + PostGIS 3.7 rodando em Docker (Apple Silicon nativo), ambiente Python 3.11 com a stack de dados instalada, 6 testes automatizados passando, migração `001` (extensão + schemas `core`, `mart`, `meta`).
- **Dados reais já baixados, com hash:** IBGE (população e domicílios por setor, malha de setores de SP), OpenStreetMap (farmácias e academias) e Overture Maps (mesmas categorias).
- **Conferido contra o oficial:** os totais do IBGE por setor batem com os agregados por município, **sem nenhuma divergência**.
- **Achado importante:** o OpenStreetMap parece **sub-registrar** estabelecimentos em Itaquera. Ainda **não** foi escolhido o território.
- **Falta:** decidir território e categoria, carregar os dados no banco, deduplicar estabelecimentos, calcular indicadores, entregar a amostra v0 e a documentação técnica.

---

## 2. Ambiente (verificado)

| Item             | Resultado                                                                                                                                                                                               |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Banco            | PostgreSQL **17.11** + PostGIS **3.7.0** (GEOS 3.15, PROJ 9.9), `aarch64` nativo                                                                                                                        |
| Como roda        | Docker. A imagem oficial `postgis/postgis` só tem build `amd64`, então usamos `infra/postgres/Dockerfile`: parte de `postgres:17` e instala o PostGIS via apt                                           |
| Compose          | `infra/docker-compose.yml`, porta publicada **somente em 127.0.0.1**                                                                                                                                    |
| Python           | **3.11.9** (fixado em `.python-version`), ambiente `.venv`                                                                                                                                              |
| Bibliotecas      | pandas 3.1.1, geopandas 1.2.0, shapely 2.2.0, pyogrio 0.13.0, pyproj 3.7.2, pyarrow 26.0.1, SQLAlchemy 2.1.8, GeoAlchemy2 0.21.0, psycopg 3.3.8, pytest 9.2.0, DuckDB 2.0.0 (+ openpyxl, python-dotenv) |
| Driver escolhido | SQLAlchemy 2 + GeoAlchemy2 + **psycopg 3** (validado por teste; o `psycopg2` do rascunho foi descartado)                                                                                                |
| Testes           | `pytest tests/ -v` → **6 passed** (gravação/leitura GeoPandas↔PostGIS, SRID, distância em metros, migração idempotente)                                                                                 |

**Arquitetura de dados (decidida):** três schemas no banco: `core` (entidades normalizadas), `mart` (indicadores para consumo) e `meta` (fontes, versões, cargas, qualidade). **RAW** = arquivo original em `data/raw/` (fora do Git); **STAGING** = etapa de limpeza em Python, testável.

---

## 3. Dados obtidos (todos em `data/raw/`, **fora do Git**)

| Fonte                                  | Arquivo                                                               | Versão / data                         | SHA-256 (início)   |
| -------------------------------------- | --------------------------------------------------------------------- | ------------------------------------- | ------------------ |
| IBGE, agregados por setor (Básico)     | `Agregados_por_setores_basico_BR_20260520.zip`                        | 20260520                              | `ec04624286233d69` |
| IBGE, dicionário de variáveis          | `dicionario_de_dados_agregados_por_setores_censitarios_20260520.xlsx` | 20260520                              | `0b8aedece57f6125` |
| IBGE, agregados por município (Básico) | `Agregados_por_municipios_basico_BR_20260520.zip`                     | 20260520                              | `aa6954a767552966` |
| IBGE, malha de setores de SP           | `SP_setores_CD2022.gpkg` (174 MB)                                     | 13/11/2024                            | `07affc966f82292d` |
| IBGE, dicionário da malha              | `Dicionario_de_dados_malha_agregados.xlsx`                            | n/d                                   | `0dffb669ee90e1ff` |
| OpenStreetMap (Overpass)               | `overpass_pharmacy_gym_sp.json`                                       | osm_base `2026-11-12T23:38:45Z`       | `ec02650fe9f4c79c` |
| Overture Maps Places                   | `places_pharmacy_gym_sp_2026-10-21.0.parquet`                         | release `2026-10-21.0`, schema v2.0.0 | `53282ff65b79bb65` |

A consulta do OSM está versionada em `src/citizentech/etl/queries/overpass_pharmacy_gym_sp.overpassql`. A caixa geográfica é o município de São Paulo + **5 km de margem** (a margem é hipótese minha, ainda não validada).

---

## 4. O que foi verificado nos dados

**IBGE**

- O arquivo Básico traz `v0001` = total de pessoas e `v0002` = total de domicílios (conferido no dicionário oficial). O Básico usa códigos de **4 dígitos** (`V0001`); as outras tabelas usam **5 dígitos** (`V00001`) e significam outra coisa. Não misturar.
- 468.099 setores no Brasil, todos com `CD_SETOR` de **15 dígitos**, sem duplicatas. A chave deve ser lida como **texto**.
- **Soma dos setores = agregado oficial** nos 5.570 municípios, nas 7 contagens somáveis (0 divergências). São Paulo: **11.451.999 pessoas** e **4.996.529 domicílios**.
- Município de São Paulo (`3550308`): **27.301 setores**, 96 distritos com população. Os mesmos códigos existem no CSV e na malha.
- 2 setores do RS vêm sem município (`CD_MUN = "."`, 0 pessoas). Compatível com a nota do IBGE sobre áreas de lagoas; não afeta SP.
- Malha: CRS **EPSG:4674** (graus). Para distâncias usaremos **EPSG:31983** (metros). 3 geometrias inválidas em SP (Jaraguá, Parque do Carmo, Pedreira, nenhuma nos distritos candidatos), corrigíveis com `ST_MakeValid`.
- A malha tem 301 códigos repetidos (fora de SP). Regra: **uma linha por setor**; os atributos vêm do CSV e a malha entra só pela geometria.

**Distritos candidatos (IBGE)**

| Distrito | Setores | Pessoas |
| -------- | ------- | ------- |
| Itaquera | 381     | 210.960 |
| Tatuapé  | 259     | 98.601  |
| Mooca    | 177     | 80.880  |

**OpenStreetMap × Overture (farmácias, exploratório, sem deduplicação)**

Farmácias por 10 mil habitantes. Mediana dos 96 distritos: OSM 0,63 · Overture 2,60 (sem corte de confiança) e 1,59 (confiança ≥ 0,75).

| Distrito | OSM               | Overture ≥0 | Overture ≥0,75 |
| -------- | ----------------- | ----------- | -------------- |
| Itaquera | 0,05 (1 farmácia) | 2,32        | 1,47           |
| Mooca    | 2,47              | 5,44        | 3,21           |
| Tatuapé  | 2,74              | 8,42        | 5,07           |

**Leitura (hipótese, não conclusão):** no OSM, Itaquera tem 1 farmácia para 211 mil pessoas, o que é muito improvável como realidade. No Overture o distrito fica perto da mediana da cidade. Isso é **consistente com sub-registro do OSM**. **Não vamos apresentar Itaquera como "grande lacuna de acesso" com dados do OSM.**

**Limitações já identificadas**

- Overture: `operating_status` veio **vazio em 100% dos registros** (não dá para excluir estabelecimentos fechados) e **93% dos registros vêm de uma única fonte (Meta)**. Não é verdade-terreno.
- Academias: o mesmo cruzamento **ainda não foi concluído**; falha de script (falta `scipy` para a correlação). Será refeito.
- OSM: 44% das farmácias e 42% das academias estão mapeadas como **prédio (via)**, não como ponto; usamos o centro da via. Risco de **dupla contagem** (nó + prédio) ainda **não tratado**.
- Pedimos ao Overpass a data `2026-11-12T00:00:00Z`, mas o `osm_base` retornado é `23:38:45Z`. **Não está confirmado** que a data fixa funcionou; a fonte da verdade é o arquivo bruto com hash.
- Licenças: combinar OSM (ODbL) com Overture exige análise antes de distribuir uma base derivada. **Pendente.**

---

## 5. Decisões

| Status               | Decisão                                                                                                                                                                                                                                                                                                                                                |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Decidido**         | PostgreSQL + PostGIS em Docker · Python 3.11.9 · SQLAlchemy 2 + psycopg 3 · schemas `core`/`mart`/`meta` · setor censitário como unidade, `sector_code` em texto · IBGE como fonte demográfica (atributos do CSV, geometria da malha) · OSM como 1ª fonte e Overture como contraprova · Places Insights, Places API, Earth Engine **fora** do pipeline |
| **Proposto**         | Corrigir geometrias inválidas com `ST_MakeValid` e registrar cada correção em `meta` · farmácia = Overture `pharmacy_and_drug_store`, academia = `taxonomy.primary = 'gym'` (equivalência com o OSM ainda a validar)                                                                                                                                   |
| **Pendente (grupo)** | Território (Itaquera / Mooca / Tatuapé ou o município todo) · categoria principal · uso do Overture (licença) · pesos do score (JV)                                                                                                                                                                                                                    |

---

## 6. O que falta (Renan)

| ID  | Tarefa                                                                        | Estado                                                            |
| --- | ----------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| R01 | Diagnóstico de repositório e ambiente                                         | **Feito**                                                         |
| R05 | Banco e ambiente                                                              | **Feito** (falta só fixar versão por digest)                      |
| R02 | Decidir território e categoria                                                | **Em andamento** (falta academias, correlação e decisão do grupo) |
| R03 | Contrato de dados                                                             | A fazer                                                           |
| R06 | Carga de geografia e população no banco                                       | A fazer                                                           |
| R07 | Estabelecimentos: normalização, deduplicação espacial, origem por registro    | A fazer                                                           |
| R08 | Indicadores (contagem, por 10 mil hab., distância ao mais próximo, cobertura) | A fazer                                                           |
| R04 | Amostra v0 em `data/sample/`                                                  | A fazer (**é o que destrava vocês**)                              |
| R09 | Qualidade e documentação (`data-*.md`)                                        | A fazer                                                           |

Distância: linha reta, em EPSG:31983, e **não** é distância de caminhada. Cobertura por faixa de distância exige método explícito e **não** será apresentada como "toda a população do setor está dentro do raio".

---

## 7. O que cada pessoa já pode fazer

- **JV:** definir quais indicadores e quais cortes de confiança usar (a diferença entre OSM e Overture muda bastante o resultado). A população e os domicílios já estão confirmados e conferidos. Campos candidatos do contrato: `sector_code`, `district_code/name`, `population`, `households`, contagens e distância por categoria, `is_proxy`, `is_simulated`.
- **Talles:** a geometria vem do GeoPackage do IBGE (EPSG:4674; converter para 4326 na web). Estabelecimentos virão com fonte e categoria. Combinar o formato de entrega (GeoJSON ou Parquet).
- **Kevin:** a Lupa vai receber só resultados prontos (indicadores, fontes, limitações, `data_status`), nunca dados brutos. Evitar afirmações como "deserto de farmácias": nenhuma fonte é censo completo.
- **Thiese:** requisitos do ambiente: Docker Desktop e pyenv com Python 3.11.9. Porta padrão 5432 no `.env.example`; se estiver ocupada, trocar `POSTGRES_PORT` no `.env` local.

---

## 8. Como reproduzir (na raiz do repositório)

```bash
cp .env.example .env                       # ajuste POSTGRES_PORT se a 5432 estiver ocupada
docker compose --env-file .env -f infra/docker-compose.yml up -d --build
pyenv local 3.11.9 && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest tests/ -v                           # esperado: 6 passed
```

Os dados brutos **não** estão no Git (`data/raw/` é ignorado); os links e hashes da seção 3 permitem baixá-los de novo. Nenhum dado real foi carregado no banco ainda.

---

## 9. Atribuição

Dados © colaboradores do OpenStreetMap (ODbL) · IBGE, Censo Demográfico 2022 · Overture Maps Foundation, release 2026-10-21.0.
