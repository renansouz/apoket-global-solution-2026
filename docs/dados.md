# APOKET | Dados: contrato, fontes, qualidade e status

**Responsável:** Renan · **Atualizado em:** 13/11/2026 · **Contrato:** v0 · **Prazo da entrega:** 19/11/2026

Este é o documento único da área de Dados. Ele reúne o contrato de dados, o status do trabalho, as fontes, a qualidade e as pendências. **Só afirma o que foi executado e verificado**; o que não foi está marcado como *hipótese* ou *pendente*.

| Seção | Cobre |
|---|---|
| 1. Resumo | Onde estamos, em 10 linhas |
| 2. Decisões | Decidido, proposto, pendente |
| 3. Contrato de dados v0 | Tabelas, campos e regras de leitura |
| 4. Fontes | Origem, versão, hash, licença |
| 5. Pipeline e arquitetura | Como o dado vira amostra |
| 6. Qualidade e achados | O que foi conferido e o que descobrimos |
| 7. Testes | Evidência de que funciona |
| 8. Limitações | O que a v0 não faz |
| 9. Pendências e tarefas | O que falta |
| 10. Por pessoa | O que cada um pode usar agora |
| 11. Como reproduzir | Comandos |

---

## 1. Resumo

- **Ambiente pronto:** PostgreSQL 17.11 + PostGIS 3.7.0 em Docker (Apple Silicon nativo), Python 3.11.9, migração `001` (extensão + schemas `core`, `mart`, `meta`).
- **Dados reais obtidos e com hash:** IBGE (população, domicílios, malha de setores de SP), OpenStreetMap e Overture Maps (farmácias e academias).
- **Totais do IBGE conferidos contra o agregado oficial:** 0 divergências nos 5.570 municípios.
- **Amostra v0 gerada e testada:** 3 tabelas (setores, distritos, estabelecimentos) para o município de São Paulo. **29 testes passando.**
- **Achado central:** o OpenStreetMap parece **sub-registrar** estabelecimentos em Itaquera (1 farmácia para 211 mil pessoas). No Overture o distrito fica perto da mediana da cidade. Por isso Itaquera **não** deve ser apresentado como "grande lacuna de acesso".
- **Ainda não feito:** carga dos dados reais no PostGIS, deduplicação de estabelecimentos, indicadores de cobertura por faixa de distância, renda, feedbacks de moradores.

---

## 2. Decisões

| Estado | Decisão |
|---|---|
| **Decidido** | PostgreSQL + PostGIS em Docker (a imagem oficial `postgis/postgis` só tem build `amd64`, então usamos `infra/postgres/Dockerfile`, que parte de `postgres:17` e instala o PostGIS via apt) · Python 3.11.9 · SQLAlchemy 2 + GeoAlchemy2 + psycopg 3 (validado por teste; o `psycopg2` do rascunho foi descartado) · schemas `core`/`mart`/`meta` (RAW = arquivo em `data/raw/`, STAGING = etapa Python) · setor censitário como unidade, `sector_code` em texto · atributos demográficos do CSV do IBGE e geometria da malha · Places Insights, Places API e Earth Engine **fora** do pipeline |
| **Proposto por Renan, a confirmar com o grupo** | Território: **município de São Paulo inteiro** (96 distritos), com **Mooca, Tatuapé e Itaquera** como distritos de demonstração · Categoria principal: **farmácia** (academia secundária) · **Overture com confiança ≥ 0,75** como base, **OSM** como auditoria, cortes 0,50 e 0,90 como sensibilidade |
| **Pendente** | Licença ao combinar OSM e Overture numa base distribuída (**não é parecer jurídico**) · método de deduplicação · pesos do score (JV) · categorias finais |

Os cortes de confiança **não** são verdade científica: são análise de sensibilidade. Se a conclusão mudar muito entre 0,50 e 0,90, isso deve ser dito ao usuário.

---

## 3. Contrato de dados v0

**Estado:** gerado e testado. Mudança incompatível (renomear, remover ou mudar o tipo de um campo) exige avisar o grupo **antes** e subir para v1. Campos novos podem entrar sem aviso.

### 3.1 Arquivos

| Tabela | Granularidade | Amostra versionada (`data/sample/`) | Município inteiro (`data/exports/`) |
|---|---|---|---|
| `setores_v0` | 1 linha por setor | 817 setores (3 distritos) | 27.301 setores |
| `distritos_v0` | 1 linha por distrito | **96 distritos** | 96 distritos |
| `estabelecimentos_v0` | 1 linha por estabelecimento e fonte | 410 (3 distritos) | 13.704 |
| `v0_metadata.json` | metadados da geração | sim | sim |

`data/exports/` **não vai para o Git**: o JV e o Talles recebem pelo Drive do grupo. Formatos: Parquet (preserva tipos) e CSV (UTF-8, separador `,`, ponto decimal, vazio = `NULL`).
**Ao ler o CSV, trate `sector_code` e `district_code` como texto** (`dtype=str` no pandas), senão zeros à esquerda podem sumir.

### 3.2 `setores_v0` (27 colunas)

| Campo | Tipo | Significado | Nulo? |
|---|---|---|---|
| `sector_code` | texto (15 dígitos) | Setor censitário (chave única) | Nunca |
| `district_code`, `district_name` | texto | Distrito (IBGE) | Nunca |
| `municipality_code` | texto | `3550308` | Nunca |
| `area_km2` | decimal | Área do setor (CSV do IBGE) | Não |
| `sector_type_code`, `situation_code` | texto | `CD_TIPO` e `CD_SIT` do IBGE (ex.: favela, unidade prisional, massa d'água) | Não |
| `population` | inteiro | Total de pessoas (`v0001`) | Não |
| `households` | inteiro | Total de domicílios (`v0002`) | Não |
| `rep_lon`, `rep_lat` | decimal | Ponto representativo **dentro** do polígono (EPSG:4326) | Não |
| `{cat}_count_osm` | inteiro | Estabelecimentos no setor (OSM) | Não |
| `{cat}_count_ov50`, `_ov75`, `_ov90` | inteiro | Idem, Overture com confiança ≥ 0,50 / 0,75 / 0,90 | Não |
| `{cat}_nearest_m_osm`, `_ov75` | decimal | Distância em **linha reta** (m) ao mais próximo | Só se não houver nenhum |
| `is_demo_district` | booleano | Mooca, Tatuapé ou Itaquera | Nunca |
| `is_simulated` | booleano | `false` em todas as linhas (dados reais) | Nunca |
| `data_source` | texto | Fontes e versões | Nunca |
| `reference_year` | inteiro | `2022` (Censo) | Nunca |

`{cat}` = `pharmacy` ou `gym`. Contagens por setor são pequenas e instáveis; **para comparar territórios, use o distrito**.

### 3.3 `distritos_v0`

`district_code`, `district_name`, `sectors`, `population`, `households`, `is_demo_district`, e por categoria: `*_count_{osm,ov50,ov75,ov90}` e `*_per_10k_{osm,ov50,ov75,ov90}`.
`per_10k = contagem ÷ população × 10.000`, e fica **`NULL` se a população do distrito for 0**.

### 3.4 `estabelecimentos_v0`

| Campo | Significado |
|---|---|
| `source` | `osm` ou `overture` |
| `source_id` | OSM: `node/…`, `way/…` ou `relation/…`. Overture: identificador GERS |
| `provider`, `license` | Origem e licença **por registro** (OSM: `OpenStreetMap` / `ODbL-1.0`; Overture: do campo `sources`) |
| `category` | `pharmacy` ou `gym` |
| `name` | Nome comercial, como veio da fonte |
| `lon`, `lat` | EPSG:4326. Para prédios do OSM é o **centro da caixa envolvente**, não necessariamente um ponto dentro do polígono |
| `confidence` | Só Overture (0 a 1). **`NULL` no OSM** |
| `sector_code`, `district_code` | `NULL` se o ponto estiver fora do município |
| `in_municipality` | booleano |

### 3.5 Regras de leitura (obrigatórias)

1. **`NULL` não é zero.** `NULL` = sem informação. Um setor com 0 farmácias no OSM pode ser ausência real **ou** mapeamento incompleto.
2. **Distância é aproximação:** linha reta, em EPSG:31983, do ponto representativo do setor ao estabelecimento. **Não** é distância de caminhada e não representa onde cada morador vive.
3. **A distância considera estabelecimentos fora do município** (caixa de 5 km de margem); as **contagens** só consideram os de dentro.
4. **Distâncias muito altas são limite superior.** Os máximos chegam a ~19 km (OSM) e ~13 km (Overture ≥ 0,75). A caixa tem 5 km de margem, e **não calculei por setor** a distância até a borda dela. Trate valores acima de ~5 km como "pelo menos isso".
5. **OSM e Overture não são comparáveis um-a-um.** O Overture tem muito mais registros, mas 93% vêm de um único provedor (Meta) e **não** informa se o local ainda funciona. O OSM tem cobertura desigual.
6. **Não deduplicado.** A mesma farmácia pode aparecer duas vezes (nó e prédio no OSM, ou em provedores diferentes).
7. **Indicadores por habitante usam população residente.** Distritos comerciais ou de trabalho podem parecer super-atendidos.

### 3.6 Para a Lupa (Kevin)

A Lupa deve receber **resultados prontos** (indicador do distrito, fonte, corte de confiança, limitações), nunca tabelas brutas. "Deserto de farmácias" **não** é sustentado por esses dados: uma contagem baixa pode ser sub-registro.

---

## 4. Fontes

Os arquivos brutos ficam em `data/raw/` (**fora do Git**). Os hashes completos estão em `v0_metadata.json`.

| Fonte | Arquivo | Versão / data | SHA-256 (início) |
|---|---|---|---|
| IBGE, agregados por setor (Básico) | `Agregados_por_setores_basico_BR_20260520.zip` | 20260520 | `ec04624286233d69` |
| IBGE, dicionário de variáveis | `dicionario_de_dados_agregados_por_setores_censitarios_20260520.xlsx` | 20260520 | `0b8aedece57f6125` |
| IBGE, agregados por município (Básico) | `Agregados_por_municipios_basico_BR_20260520.zip` | 20260520 | `aa6954a767552966` |
| IBGE, malha de setores de SP | `SP_setores_CD2022.gpkg` | 13/11/2024 | `07affc966f82292d` |
| IBGE, dicionário da malha | `Dicionario_de_dados_malha_agregados.xlsx` | n/d | `0dffb669ee90e1ff` |
| OpenStreetMap (Overpass) | `overpass_pharmacy_gym_sp.json` | `osm_base` 2026-11-12T23:38:45Z | `ec02650fe9f4c79c` |
| Overture Maps Places | `places_pharmacy_gym_sp_2026-10-21.0.parquet` | release `2026-10-21.0`, schema v2.0.0 | `53282ff65b79bb65` |

### 4.1 IBGE

- `v0001` = total de pessoas e `v0002` = total de domicílios, conferido no dicionário oficial. O arquivo Básico usa códigos de **4 dígitos** (`V0001`); outras tabelas usam **5 dígitos** (`V00001`) e significam outra coisa. **Não misturar.**
- A malha tem os atributos `v0001`–`v0007` de outra divulgação (e `v0005`/`v0006` em `float32`). Por isso usamos a malha **só pela geometria**; os atributos vêm do CSV de 20260520, que conferimos contra o oficial.
- A malha é de 2024 e os agregados são de 2026. Para `v0001` e `AREA_KM2`, os dois arquivos coincidem linha a linha; `v0002` a `v0007` **não foram comparados**.
- O sufixo `20260520` dos arquivos é a versão publicada no FTP do IBGE. Não confirmei o que ele significa internamente.

### 4.2 OpenStreetMap

- Coleta por **Overpass API**, com a consulta versionada em `src/citizentech/etl/queries/overpass_pharmacy_gym_sp.overpassql`: `amenity=pharmacy` e `leisure=fitness_centre`, tipos `node`, `way` e `relation` (`nwr`), `out center tags`, caixa do município + 5 km (S −24,0582, W −46,8844, N −23,3075, E −46,3142). A margem de 5 km é uma escolha minha, **não validada**.
- **Data fixa não confirmada:** a consulta pede `[date:"2026-11-12T00:00:00Z"]`, mas o `osm_base` devolvido é `23:38:45Z`. Não sei se a Overpass aplicou a data pedida. **O arquivo bruto com hash é a fonte da verdade**, e não a promessa de que a consulta devolve o mesmo resultado.
- Total: 2.056 elementos (1.156 `node`, 894 `way`, 6 `relation`); 1 elemento tem as duas tags e conta como farmácia. 44% das farmácias e 42% das academias são prédios (via), representados pelo centro da caixa envolvente.
- A consulta só pega duas tags. Tags alternativas (`shop=chemist`, `leisure=sports_centre` etc.) ficaram de fora e **podem explicar parte da diferença** para o Overture. É hipótese, não testada.
- Licença **ODbL 1.0**, atribuição obrigatória.

### 4.3 Overture Maps

- Release **2026-10-21.0**, schema **v2.0.0** (o campo `categories` foi removido: usamos `taxonomy` e `basic_category`). Não usar exemplos antigos.
- Equivalência de categorias (decisão minha, **a validar**): farmácia = `basic_category = 'pharmacy_and_drug_store'` (inclui `drugstore`; exclui `pharmaceutical_company`, que é escritório) · academia = `taxonomy.primary = 'gym'` (fora ficam `pilates_studio`, `yoga_studio`, `fitness_trainer` etc.).
- 11.648 registros, ids únicos. **`operating_status` vazio em 100%**: não dá para excluir estabelecimentos fechados.
- `confidence`: mín. 0,05 · q25 0,59 · mediana 0,85 · q75 0,97 · máx. 1,00. Mede confiança de **existência**, não é calibrada entre provedores.
- Cada registro tem 2 entradas em `sources`: uma **sem `property`** (o provedor de dados) e uma `/properties/confidence` (dataset `Overture`, procedência da confiança; leitura pela estrutura, não consultei a documentação). Provedores: **Meta 10.853 (93%)**, Microsoft 370, Foursquare 365, AllThePlaces 60.
- Licenças **lidas do arquivo**: Meta e Microsoft `CDLA-Permissive-2.0`, Foursquare `Apache-2.0`, AllThePlaces `CC0-1.0`.
- O comando que gerou o Parquet (rodado no terminal e **ainda não versionado em script**) está no Apêndice A.

### 4.4 Licenças e atribuição

| Fonte | Licença | Atribuição |
|---|---|---|
| IBGE | Dados abertos | "Fonte: IBGE, Censo Demográfico 2022" |
| OpenStreetMap | ODbL 1.0 | "© OpenStreetMap contributors" |
| Overture Maps | Por registro (ver acima) | "© Overture Maps Foundation, release 2026-10-21.0", e os provedores |

**Pendente (não é parecer jurídico):** o `estabelecimentos_v0` coloca OSM e Overture na mesma tabela, com a coluna `source`. Se a base for **deduplicada ou fundida** e depois distribuída, a ODbL pode exigir que a base derivada siga a mesma licença. Isso precisa ser avaliado antes de qualquer distribuição pública.

---

## 5. Pipeline e arquitetura

```
data/raw/ (RAW, fora do Git)
   └─ src/citizentech/etl/build_v0.py  (STAGING em memória + validações)
        ├─ data/sample/   (3 distritos; versionado)
        └─ data/exports/  (município inteiro; fora do Git)
Banco: PostgreSQL 17 + PostGIS, schemas core / mart / meta (migração 001)
```

**Atalho consciente:** o plano passava pelo PostGIS. Para destravar o time, a v0 sai **direto dos arquivos**. O banco existe e está testado, mas **nenhum dado real foi carregado nele ainda** (tarefa R06).

O `build_v0.py`:
1. Lê atributos do CSV (filtra `3550308`) e a geometria da malha; exige correspondência 1:1.
2. Corrige geometrias inválidas com `make_valid` e **registra cada correção** (3 setores: `355030842000772`, `355030857000168`, `355030858000491`).
3. Lê OSM e Overture, atribui cada ponto ao setor onde cai (`within`; erro se cair em mais de um).
4. Calcula o ponto representativo (`representative_point`, em EPSG:31983), as contagens por fonte e corte, e as distâncias em linha reta.
5. **Verifica invariantes e para com erro** se a soma das contagens por setor não bater com os pontos.
6. Grava Parquet, CSV e `v0_metadata.json` (hashes, versões, correções e limitações).

Ponto exatamente sobre a fronteira entre setores: vai para um deles ou para nenhum, por ruído numérico das reprojeções (o teste desmentiu a minha suposição de que nunca seria atribuído). Nunca é duplicado.

**Sistemas de coordenadas:** malha em EPSG:4674; cálculos métricos em EPSG:31983 (UTM 23S, adequado ao município, não ao estado inteiro); saída em EPSG:4326.

---

## 6. Qualidade e achados

### 6.1 IBGE (conferido)

| Verificação | Resultado |
|---|---|
| Setores no Brasil / `CD_SETOR` com 15 dígitos / duplicados | 468.099 / todos / 0 |
| Soma dos setores = agregado oficial por município | **0 divergências** em 7 contagens, 5.570 municípios |
| São Paulo | 27.301 setores · 96 distritos · **11.451.999 pessoas · 4.996.529 domicílios** |
| Valores não numéricos em `v0001`, `v0002`, `v0007` | 0 (marcador de sigilo **não** apareceu neles; outros temas não foram checados) |
| Setores sem município | 2 no RS (`CD_MUN = "."`, 0 pessoas), compatíveis com a nota do IBGE sobre lagoas; fora de SP |
| Malha: códigos repetidos | 301 (fora de SP; a malha tem 103.620 linhas para 103.319 códigos no estado) |
| Geometrias inválidas em SP | 3, corrigidas e registradas |

Os 301 códigos repetidos da malha: minha hipótese é que sejam setores em várias partes, mas **não verifiquei**.

### 6.2 Estabelecimentos no município de São Paulo (exploratório, sem deduplicação)

| | Farmácias | Academias |
|---|---|---|
| OSM | 967 | 340 |
| Overture ≥ 0,50 / ≥ 0,75 / ≥ 0,90 | 2.864 / 2.097 / 1.389 | 3.043 / 2.356 / 1.729 |
| Distritos com **zero** (OSM / Overture sem corte) | 7 / 0 | 19 / 1 |
| Correlação de Spearman OSM × Overture (sem corte / ≥ 0,75) | 0,60 / 0,66 | 0,56 / 0,55 |

As fontes concordam **só moderadamente** sobre quais distritos têm mais ou menos estabelecimentos.

### 6.3 Distritos de demonstração (por 10 mil habitantes)

| Distrito | Pessoas | Farm. OSM | Farm. Ov ≥0,75 | Acad. OSM | Acad. Ov ≥0,75 |
|---|---|---|---|---|---|
| Itaquera | 210.960 | 0,05 (1) | 1,47 (31) | 0,05 (1) | 1,85 (39) |
| Mooca | 80.880 | 2,47 (20) | 3,21 (26) | 0,62 (5) | 3,71 (30) |
| Tatuapé | 98.601 | 2,74 (27) | 5,07 (50) | 1,01 (10) | 4,46 (44) |
| **Mediana dos 96 distritos** | | 0,63 | 1,59 | 0,20 | 1,89 |

**Leitura (hipótese, não conclusão):** em Itaquera o OSM mostra 1 farmácia e 1 academia para 211 mil pessoas, o que é muito improvável como realidade. No Overture o distrito fica **perto da mediana da cidade** e abaixo de Mooca e Tatuapé. Isso é consistente com **sub-registro do OSM**, e **não** autoriza chamar Itaquera de "deserto". Também não há verdade-terreno: nenhuma fonte é censo completo.

### 6.4 Distância ao mais próximo (todos os 27.301 setores, linha reta, metros)

| | Farmácia OSM | Farmácia Ov ≥0,75 | Academia OSM | Academia Ov ≥0,75 |
|---|---|---|---|---|
| Mediana | 609 | 365 | 979 | 305 |
| Percentil 90 | 1.965 | 860 | 2.622 | 653 |
| Máximo | 19.239 | 13.843 | 19.873 | 12.526 |

Nenhum setor ficou sem distância calculada. Os máximos entram na regra 4 da seção 3.5.

---

## 7. Testes

`pytest tests/ -v` → **29 passed** em ~5,5 s (banco rodando).

| Arquivo | Testes | O que prova |
|---|---|---|
| `tests/test_build_v0.py` (sintéticos) | 16 | Código do setor continua texto · `NULL` não vira zero (população 0 e ausência de estabelecimento) · distância em caso calculável de cabeça (300 m e 100 m) · distância usa pontos da margem, mas a contagem só os do município · ponto representativo dentro de polígono em "U", onde o centroide cai fora · OSM com `node`/`way`/`relation`, elemento com duas tags e via sem centro (erro explícito) · farmácia do Overture sem `taxonomy_primary` · provedor escolhido pelo conteúdo, não pela posição · invariantes detectam erro |
| `tests/test_build_v0.py` (dados reais) | 7 | População 11.451.999 e domicílios 4.996.529 · chave de 15 dígitos única · as 8 somas de contagens · as 3 geometrias corrigidas · distâncias sem nulos e ponto dentro de **todos** os setores · os 3 distritos de demonstração · proveniência do Overture. **Pulam sozinhos** se `data/raw/` não existir |
| `tests/test_db_smoke.py` | 3 | GeoPandas ↔ PostGIS: texto, CRS, `NULL` e distância em metros |
| `tests/test_migrations.py` | 3 | Migração `001` cria PostGIS e schemas, é idempotente, e o PostGIS funciona depois |

**Limite do que isso prova:** os testes de regressão fixam números que nós mesmos já conferimos contra o IBGE. Eles garantem que o script não muda de resultado por acidente, **não** que as contagens de estabelecimentos reflitam o mundo real.

---

## 8. Limitações da v0

- **Sem carga no banco** (os dados reais estão só nos arquivos).
- **Sem deduplicação** (dentro do OSM, dentro do Overture e entre as duas).
- **Sem renda** (`median_income` do plano não foi carregado e **não será preenchido artificialmente**), sem feedbacks de moradores, sem custo de aluguel ou implantação (**nunca inventar**).
- **Sem cobertura populacional por faixa de distância.** Quando existir, o método deve ser explícito: não se pode dizer que toda a população do setor está dentro do raio só porque o ponto representativo está.
- **Sem distância de caminhada** e sem população flutuante.
- **Sem estabelecimentos fechados filtrados** (Overture sem `operating_status`).
- A malha do IBGE é de 2024 e os agregados de 2026; os dados do OSM e do Overture são fotografias de datas diferentes.

---

## 9. Pendências e tarefas

| ID | Tarefa | Estado |
|---|---|---|
| R01 | Diagnóstico do repositório e ambiente | **Feito** |
| R05 | Banco e ambiente | **Feito** (falta fixar a versão da imagem por digest) |
| R02 | Território e categoria | **Proposto** (falta confirmar com o grupo) |
| R03 | Contrato de dados | **Feito** (v0, seção 3) |
| R04 | Amostra v0 | **Feito** (falta entregar `data/exports/` ao time pelo Drive) |
| R06 | Carga de geografia e população no PostGIS | A fazer |
| R07 | Deduplicação e normalização de estabelecimentos | A fazer |
| R08 | Indicadores (cobertura por faixa de distância) | A fazer |
| R09 | Documentação e qualidade | Em andamento (este documento) |

**Pendências técnicas menores:**
1. Versionar o script que gerou o Parquet do Overture (hoje só o comando do Apêndice A).
2. Registrar a URL do servidor Overpass usado (os cabeçalhos não a trazem).
3. Verificar quais setores têm distância acima de ~5 km e qual a sua distância até a borda da caixa.
4. Testar se tags alternativas do OSM (`shop=chemist`, `leisure=sports_centre`) reduzem a diferença para o Overture.
5. Fixar `postgres:17` por digest, para a versão do banco não mudar em um rebuild.

**Decisões do grupo:** território e categoria principal (seção 2), Overture como base, ODS, e quais indicadores o JV vai usar.

---

## 10. O que cada pessoa pode usar agora

- **JV:** `setores_v0` e `distritos_v0` com população, domicílios, contagens por fonte e corte, e distâncias. Pode testar sensibilidade entre os cortes 0,50, 0,75 e 0,90. Falta decidir quais indicadores entram no score.
- **Talles:** a geometria vem do GeoPackage do IBGE (EPSG:4674; converter para 4326 na web). `estabelecimentos_v0` traz fonte, provedor, licença e coordenadas. Combinar o formato da geometria (GeoJSON ou Parquet) e se o mapa mostra setores ou só distritos. Atribuição obrigatória no mapa.
- **Kevin:** a Lupa recebe resultados prontos (seção 3.6). Evitar "deserto de farmácias".
- **Thiese:** requisitos: Docker Desktop e pyenv com Python 3.11.9. Porta padrão 5432 no `.env.example`; se estiver ocupada, trocar `POSTGRES_PORT` no `.env` local. A suíte tem 29 testes. A estrutura do repositório precisa ser conferida contra o template da FIAP.

---

## 11. Como reproduzir (na raiz do repositório)

```bash
cp .env.example .env                      # ajuste POSTGRES_PORT se a 5432 estiver ocupada
docker compose --env-file .env -f infra/docker-compose.yml up -d --build
pyenv local 3.11.9 && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest tests/ -v                          # esperado: 29 passed (com o banco rodando)
python src/citizentech/etl/build_v0.py    # regenera data/sample/ e data/exports/
```

Os dados brutos **não** estão no Git. Para baixá-los de novo:

```bash
BASE=https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios
mkdir -p data/raw/ibge data/raw/osm data/raw/overture
curl -fL -o data/raw/ibge/Agregados_por_setores_basico_BR_20260520.zip \
  $BASE/Agregados_por_Setor_csv/Agregados_por_setores_basico_BR_20260520.zip
curl -fL -o data/raw/ibge/SP_setores_CD2022.gpkg \
  $BASE/malha_com_atributos/setores/gpkg/UF/SP/SP_setores_CD2022.gpkg
```

O OSM é coletado com `curl --data-urlencode "data@src/citizentech/etl/queries/overpass_pharmacy_gym_sp.overpassql" https://overpass-api.de/api/interpreter`, **uma consulta só, sem paralelismo**. O Overture, com o comando do Apêndice A. Como a Overpass devolve o estado atual (a data fixa não foi confirmada), o arquivo coletado pode diferir do nosso: compare o hash.

---

## Apêndice A. Extração do Overture (DuckDB)

Rodada no terminal, ainda não versionada em script. O DuckDB lê o Parquet direto do S3 (`httpfs`), e `bbox` permite filtrar sem ler o arquivo inteiro.

```sql
COPY (
  SELECT id, names.primary AS name, taxonomy.primary AS taxonomy_primary, basic_category,
         confidence, operating_status, bbox.xmin AS lon, bbox.ymin AS lat, sources
  FROM read_parquet('s3://overturemaps-us-west-2/release/2026-10-21.0/theme=places/type=place/*')
  WHERE bbox.xmin BETWEEN -46.8844 AND -46.3142 AND bbox.ymin BETWEEN -24.0582 AND -23.3075
    AND (basic_category = 'pharmacy_and_drug_store' OR taxonomy.primary = 'gym')
) TO 'data/raw/overture/places_pharmacy_gym_sp_2026-10-21.0.parquet' (FORMAT parquet)
```

## Apêndice B. Atribuição

Dados © colaboradores do OpenStreetMap (ODbL) · IBGE, Censo Demográfico 2022 · © Overture Maps Foundation, release 2026-10-21.0 (provedores: Meta, Microsoft, Foursquare, AllThePlaces).
