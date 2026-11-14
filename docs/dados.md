# APOKET | Engenharia de Dados e Inteligência Territorial

**Projeto:** FIAP Global Solution 2026.2 | CitizenTech  
**Domínio:** Engenharia de Dados, integração territorial e análise de oferta comercial  
**Abrangência geográfica:** Município de São Paulo, com 96 distritos administrativos e 27.301 setores censitários  
**Data de referência:** 14 de novembro de 2026

---

## 1. Visão geral

A Engenharia de Dados do APOKET estabelece uma base territorial integrada para apoiar análises de contexto demográfico, condições socioeconômicas, histórico econômico e distribuição de estabelecimentos. A solução combina fontes públicas e bases geoespaciais, padroniza suas referências territoriais, aplica regras de transformação reproduzíveis e disponibiliza os resultados em estruturas adequadas à consulta espacial, à análise exploratória e ao desenvolvimento de modelos de Machine Learning.

O recorte inicial compreende o município de São Paulo. A estrutura utiliza duas granularidades complementares:

- **Distrito administrativo:** unidade principal de consolidação e comparação territorial, totalizando 96 unidades.
- **Setor censitário:** unidade de maior detalhamento para atributos do Censo 2022, totalizando 27.301 unidades no recorte municipal.

A integração mantém a relação entre as duas escalas por meio dos códigos territoriais oficiais do IBGE. Dessa forma, indicadores setoriais podem ser agregados ao distrito correspondente, enquanto informações originalmente distritais preservam sua granularidade de origem.

O resultado é uma camada de dados preparada para responder a perguntas como:

- Qual é o perfil demográfico e socioeconômico de cada distrito?
- Como a vulnerabilidade social se distribui territorialmente?
- Qual é a evolução histórica dos indicadores econômicos disponíveis?
- Como se distribuem os estabelecimentos mapeados por categoria?
- Como a oferta observada por habitante se compara à referência municipal?
- Quais características distinguem os diferentes perfis territoriais?

A Engenharia de Dados não transforma essas medidas em afirmações automáticas de rentabilidade. Os indicadores são evidências territoriais que devem ser interpretadas em conjunto, com suas respectivas unidades, períodos, fontes e critérios de cobertura.

## 2. Arquitetura de dados

### 2.1. Fluxo de processamento

A arquitetura organiza o ciclo de dados em cinco camadas:

```text
Fontes públicas e geoespaciais
            │
            ▼
      data/raw/
  Dados originais preservados
            │
            ▼
   Auditoria e processamento
            │
            ▼
    data/processed/
 Parquets, GeoParquets e JSONL
            │
            ▼
    PostgreSQL / PostGIS
       ┌────┴────┐
       │         │
     core      meta
       │
       ▼
      mart
 Views, funções e indicadores
       │
       ▼
 data/exports/etl_v1/
 Snapshots analíticos e manifesto
```

Cada camada possui uma responsabilidade específica:

| Camada            | Responsabilidade                                                                             | Formatos e componentes                               |
| ----------------- | -------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| `data/raw/`       | Preservar os arquivos de origem e os materiais necessários à reprodução das coletas          | CSV, JSON, JSONL original, GeoPackage, ZIP e Parquet |
| `data/processed/` | Armazenar dados filtrados, padronizados e integrados por fonte                               | Parquet, GeoParquet e JSONL                          |
| `core`            | Disponibilizar as entidades e observações consolidadas no banco relacional                   | PostgreSQL e PostGIS                                 |
| `meta`            | Registrar informações operacionais e rastreabilidade das cargas                              | Tabelas de controle de ETL                           |
| `mart`            | Expor indicadores, consolidações e operações analíticas reutilizáveis                        | Views, views materializadas e funções SQL            |
| `data/exports/`   | Organizar amostras, relatórios de auditoria, resultados de tratamento e snapshots de consumo | CSV, Parquet e JSON                                  |

### 2.2. Organização dos diretórios

A estrutura de diretórios concentra os artefatos de cada etapa:

```text
 data/
 ├── raw/
 │   ├── ibge/
 │   ├── ipvs/
 │   ├── observasampa/
 │   ├── osm/
 │   └── overture/
 ├── processed/
 │   ├── ibge/
 │   │   └── tratados/
 │   ├── ipvs/
 │   │   └── tratados/
 │   └── observasampa/
 │       └── tratados/
 ├── sample/
 │   ├── distritos_v0.csv
 │   ├── distritos_v0.parquet
 │   ├── estabelecimentos_v0.csv
 │   ├── estabelecimentos_v0.parquet
 │   ├── setores_v0.csv
 │   ├── setores_v0.parquet
 │   └── v0_metadata.json
 └── exports/
     ├── auditoria/
     ├── limpeza/
     ├── tratamento/
     ├── etl_v1/
     └── arquivos de exportação da amostra v0
```

Os arquivos brutos são mantidos separados dos dados derivados. Essa organização permite rastrear a transformação de cada conjunto e executar novamente as etapas sem alterar a fonte original.

### 2.3. Tecnologias

O ambiente de Engenharia de Dados utiliza Python 3.11.9, PostgreSQL 17 e PostGIS 3.7.0, com execução local do banco por Docker Compose.

| Tecnologia     | Aplicação na solução                                                              |
| -------------- | --------------------------------------------------------------------------------- |
| Python         | Orquestração das rotinas de auditoria, transformação, integração e exportação     |
| pandas         | Leitura, limpeza, transformação tabular e agregações                              |
| GeoPandas      | Manipulação de dados vetoriais e operações espaciais                              |
| Shapely        | Operações geométricas, validação e geração de pontos representativos              |
| PyArrow        | Leitura e gravação eficiente de Parquet e definição de esquemas                   |
| Pyogrio        | Leitura e gravação de dados geoespaciais em formatos como GeoPackage              |
| PyProj         | Transformação entre sistemas de referência de coordenadas                         |
| DuckDB         | Consulta analítica de arquivos Parquet e apoio à preparação de dados geoespaciais |
| ijson          | Leitura em fluxo de arquivos JSON de grande volume                                |
| SQLAlchemy     | Conexão e integração entre Python e PostgreSQL                                    |
| GeoAlchemy2    | Integração de tipos e operações geoespaciais com SQLAlchemy                       |
| psycopg 3      | Conector PostgreSQL para Python                                                   |
| SciPy          | Estatística e análise de associação, incluindo correlação de Spearman             |
| pytest         | Automação dos testes de unidade e integração                                      |
| Docker Compose | Inicialização e configuração reproduzível do PostgreSQL/PostGIS                   |

As dependências de execução e desenvolvimento são declaradas em `requirements.txt`. A configuração local do banco é mantida em variáveis de ambiente, com modelo de configuração em `.env.example`.

## 3. Fontes de dados

A composição territorial utiliza fontes com granularidades e referências temporais distintas. Cada conjunto mantém sua identificação de origem, sua unidade de observação e o significado próprio de suas variáveis.

### 3.1. IBGE — Censo Demográfico 2022

O IBGE fornece a principal referência demográfica e territorial do projeto. São utilizados agregados por município, agregados por setor censitário, características dos domicílios, demografia, renda por distrito, informações de entorno e malha geoespacial.

Os arquivos tabulares de origem incluem:

| Arquivo                                                            | Granularidade / conteúdo                                                |
| ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| `Agregados_por_distritos_entorno_faces_BR.csv`                     | Indicadores de entorno associados aos distritos                         |
| `Agregados_por_distritos_entorno_moradores_BR.csv`                 | Indicadores de entorno associados aos distritos e moradores             |
| `Agregados_por_distritos_renda_responsavel_BR.csv`                 | Distribuição de rendimento dos responsáveis por domicílio, por distrito |
| `Agregados_por_municipios_basico_BR.csv`                           | Agregados básicos por município                                         |
| `Agregados_por_setores_basico_BR.csv`                              | População, domicílios e atributos básicos por setor censitário          |
| `Agregados_por_setores_caracteristicas_domicilio1_BR_20261021.csv` | Características domiciliares do conjunto 1                              |
| `Agregados_por_setores_caracteristicas_domicilio3_BR_20250417.csv` | Características domiciliares do conjunto 3                              |
| `Agregados_por_setores_demografia_BR.csv`                          | Variáveis demográficas por setor censitário                             |

A auditoria percorreu os oito arquivos CSV e contabilizou 1.881.254 registros de origem. Os arquivos nacionais são filtrados para o município de São Paulo antes da integração.

A base básica por setor contém 27.301 registros municipais. Os códigos `CD_SETOR` são preservados como texto, mantendo os 15 dígitos do identificador oficial. O código distrital `CD_DIST` estabelece a relação com os 96 distritos municipais.

A malha de setores é armazenada em `SP_setores_CD2022.gpkg`. O sistema de referência de coordenadas geográficas utilizado na malha é SIRGAS 2000, EPSG:4674. Para operações métricas, as geometrias são projetadas para um sistema cartesiano adequado à região, como SIRGAS 2000 / UTM zona 23S, EPSG:31983.

Os dicionários oficiais do IBGE são utilizados para interpretar os códigos e as variáveis dos agregados, mantendo a correspondência entre nome, descrição, unidade e referência censitária.

### 3.2. IPVS — Índice Paulista de Vulnerabilidade Social

O IPVS complementa o perfil demográfico com a distribuição da população em seis grupos de vulnerabilidade social. A base utilizada é `ipvs_msp.csv`, com 576 observações, correspondentes a seis grupos para cada um dos 96 distritos.

A estrutura detalhada mantém:

| Campo          | Significado                       |
| -------------- | --------------------------------- |
| `cod_distr`    | Código oficial do distrito        |
| `grupo_ipvs`   | Grupo de vulnerabilidade social   |
| `n_pessoas`    | Pessoas classificadas no grupo    |
| `n_domicilios` | Domicílios classificados no grupo |
| `n_setor`      | Setores representados no grupo    |

O tratamento também produz um resumo distrital com população, domicílios e setores classificados, além do número de grupos presentes. Os percentuais por grupo utilizam como denominador a população classificada pelo próprio IPVS no distrito.

Essa definição mantém o indicador fiel à cobertura da fonte, sem equiparar a população classificada à população total do Censo.

### 3.3. ObservaSampa

O ObservaSampa fornece indicadores e variáveis históricas referentes aos distritos de São Paulo. São utilizados dois arquivos originais:

- `ObservaSampaDadosAbertosIndicadoresJSON.json`;
- `ObservaSampaDadosAbertosVariaveisJSON.json`.

A auditoria identificou 206.198 registros no arquivo de indicadores e 241.759 no arquivo de variáveis, totalizando 447.957 observações de origem. O processamento territorial selecionou 134.567 registros de indicadores e 161.381 registros de variáveis, totalizando 295.948 observações associadas aos 96 distritos.

Os registros tratados preservam:

- fonte de origem;
- posição do registro no arquivo original;
- código e nome oficial do distrito;
- identificação territorial recebida no JSON;
- período de referência;
- código e nome do indicador, quando aplicáveis;
- nome da variável, quando aplicável;
- campo de valor original;
- valor original;
- representação JSON integral do registro.

A extração do resultado considera `ResultadoIndicador` e `ResultadoIndicadorStr`, preservando os conteúdos originais em campos próprios. O registro JSON completo é mantido para rastreabilidade e consulta posterior.

A base detalhada contém 30 períodos distintos por fonte. Para a composição econômica utilizada nos snapshots analíticos, foram selecionadas quatro séries:

| Código | Indicador                           |
| -----: | ----------------------------------- |
|    773 | Estabelecimentos formais — total    |
|    776 | Estabelecimentos formais — comércio |
|    781 | Empregos formais — comércio         |
|    782 | Empregos formais — total            |

Cada série selecionada contempla 16 períodos e 96 distritos, totalizando 6.144 observações históricas. O snapshot distrital utiliza o ano efetivamente disponível mais recente de cada série e mantém campos `ano_*` para identificar sua referência temporal.

### 3.4. Overture Maps — Places

O Overture Maps fornece pontos de interesse georreferenciados, categorias, taxonomias, atributos de confiança e informações de proveniência dos registros.

A amostra local utilizada na versão v0 corresponde à release `2026-10-21.0`, schema `v2.0.0`, com 11.648 registros. O perfilamento dessa amostra identificou:

| Classificação                              | Registros |
| ------------------------------------------ | --------: |
| `taxonomy.primary = gym`                   |     6.024 |
| `basic_category = pharmacy_and_drug_store` |     5.579 |
| `basic_category = drugstore`               |        44 |
| Sem `taxonomy.primary`                     |         1 |
| Total                                      |    11.648 |

A amostra apresentou coordenadas e identificadores preenchidos. O atributo `operating_status` estava nulo em todos os registros dessa extração. O atributo `confidence` expressa um sinal de confiança associado à existência física do ponto, não uma confirmação de funcionamento atual nem uma probabilidade calibrada uniforme entre provedores.

A distribuição de confiança da amostra foi:

| Estatística      | Valor |
| ---------------- | ----: |
| Mínimo           |  0,05 |
| Percentil 10     |  0,38 |
| Primeiro quartil |  0,59 |
| Mediana          |  0,85 |
| Terceiro quartil |  0,97 |
| Máximo           |  1,00 |

A proveniência identificou os seguintes provedores:

| Provedor     |  Registros |
| ------------ | ---------: |
| Meta         |     10.853 |
| Microsoft    |        370 |
| Foursquare   |        365 |
| AllThePlaces |         60 |
| **Total**    | **11.648** |

A estrutura analítica preserva a origem do ponto, a categoria básica, a taxonomia e os atributos de confiança. Categorias básicas e taxonomias são níveis diferentes de classificação e não devem ser somados como se representassem conjuntos independentes de estabelecimentos.

Na execução consolidada do ETL v1 registrada em 13 de novembro de 2026, a base ampliada contabilizou 483.495 pontos originais e 483.250 registros após consolidação determinística. A regra agrupou 245 registros excedentes por atributos e coordenadas. A consolidação é conservadora e não implica que cada grupo corresponda necessariamente a um estabelecimento duplicado confirmado.

### 3.5. OpenStreetMap e Overpass API

O OpenStreetMap é utilizado como fonte geográfica complementar, com coleta pela Overpass API. A consulta versionada está em:

`src/citizentech/etl/queries/overpass_pharmacy_gym_sp.overpassql`

A consulta utiliza as tags:

- `amenity=pharmacy` para farmácias;
- `leisure=fitness_centre` para academias;
- tipos `node`, `way` e `relation`;
- extração de centros para elementos do tipo `way` e `relation`.

A coleta utiliza uma caixa geográfica para o município de São Paulo com margem de aproximadamente cinco quilômetros. O arquivo bruto é preservado em `data/raw/osm/overpass_pharmacy_gym_sp.json`, acompanhado dos cabeçalhos HTTP em `data/raw/osm/overpass_pharmacy_gym_sp_headers.txt`.

A resposta utilizada na amostra v0 contém 2.056 elementos. A associação espacial identificou 1.307 pontos dentro do limite municipal: 967 farmácias e 340 academias.

Os registros OSM e Overture permanecem identificados por suas fontes. Essa separação permite comparar cobertura, volume e distribuição espacial sem realizar uma deduplicação cruzada prematura entre bases com estruturas, proveniências e condições de licenciamento diferentes.

### 3.6. Receita Federal — Cadastro Nacional da Pessoa Jurídica

A arquitetura de ingestão também contempla os arquivos de estabelecimentos da Receita Federal, distribuídos em dez partes do layout `.ESTABELE`. O tratamento é orientado à filtragem de estabelecimentos ativos no município de São Paulo, utilizando os códigos cadastrais oficiais.

A estrutura relacional prevê a tabela `core.estabelecimentos_receita`, com atributos cadastrais e de atividade econômica, como CNPJ, CNAE principal e secundários, situação cadastral, início de atividade e endereço normalizado.

Na execução consolidada do ETL v1 registrada em 13 de novembro de 2026, a carga contabilizou 2.760.370 registros filtrados para o município. A presença de um CNPJ ativo representa uma situação cadastral, não uma confirmação independente de atendimento presencial ou funcionamento comercial observado.

## 4. Auditoria, limpeza e transformação

O pipeline é dividido em rotinas especializadas. Cada rotina possui entradas, saídas e critérios próprios de validação, mantendo os dados brutos preservados.

### 4.1. Auditoria das fontes

O script `src/citizentech/etl/auditoria_completa.py` percorre os arquivos previstos no inventário e produz relatórios de estrutura, volume e abrangência territorial. A leitura de arquivos extensos é realizada em fluxo, reduzindo a necessidade de carregar integralmente os documentos em memória.

Relatórios produzidos em `data/exports/auditoria/`:

| Arquivo                       | Conteúdo                                                                      |
| ----------------------------- | ----------------------------------------------------------------------------- |
| `inventario_arquivos.csv`     | Fonte, nome, formato, tamanho, codificação, quantidade de colunas e registros |
| `perfil_colunas.csv`          | Perfil de colunas e campos presentes nos arquivos                             |
| `diagnostico_territorial.csv` | Distribuição e classificação territorial dos registros                        |
| `resumo_fontes.csv`           | Síntese quantitativa por fonte                                                |

O inventário orienta as etapas seguintes e mantém o registro dos formatos e das codificações adotadas em cada leitura.

### 4.2. Processamento por fonte

O script `src/citizentech/etl/processar_bases.py` realiza a leitura, filtragem territorial e preparação intermediária das fontes. O processamento é executado por fonte:

```bash
python -u src/citizentech/etl/processar_bases.py --fonte ibge
python -u src/citizentech/etl/processar_bases.py --fonte ipvs
python -u src/citizentech/etl/processar_bases.py --fonte observasampa
```

O comando também oferece a opção `--retomar`, que permite reutilizar arquivos Parquet já concluídos após conferência da quantidade de registros.

Resultados do processamento:

| Fonte        | Registros lidos | Registros selecionados |
| ------------ | --------------: | ---------------------: |
| IBGE         |       1.881.254 |                108.257 |
| IPVS         |             576 |                    576 |
| ObservaSampa |         447.957 |                295.948 |

Os resultados intermediários são organizados por fonte em `data/processed/`. Para o ObservaSampa, os registros territoriais são preparados em JSONL antes da conversão para Parquet.

### 4.3. Integração do IBGE

O script `src/citizentech/etl/tratar_ibge.py` combina as bases básicas e complementares por códigos oficiais.

A integração distrital utiliza a referência extraída da base básica setorial e incorpora:

- renda dos responsáveis por domicílio;
- indicadores de entorno de faces;
- indicadores de entorno de moradores.

A integração setorial utiliza `CD_SETOR` como chave e combina as bases de características de domicílios 1, características de domicílios 3 e demografia. Cada junção utiliza validação de cardinalidade um-para-um, preservando a quantidade original de setores.

O processo gera flags de presença para cada conjunto complementar. Assim, a ausência de uma observação permanece identificável sem ser convertida em valor zero.

Arquivos integrados:

| Arquivo                          | Registros | Colunas |
| -------------------------------- | --------: | ------: |
| `distritos_sp_integrado.parquet` |        96 |      82 |
| `setores_sp_integrado.parquet`   |    27.301 |     314 |

A cobertura dos complementos setoriais é de 26.889 registros para cada uma das três bases. Os 412 setores sem observação complementar são preservados na base integrada, com flags específicas. Na base básica, esses setores apresentam população igual a zero.

Relatórios gerados em `data/exports/tratamento/ibge/`:

- `resumo_distritos.csv`;
- `resumo_setores.csv`;
- `setores_ausentes.csv`;
- `controle_setores.csv`;
- `cobertura_distritos.csv`.

### 4.4. Integração do IPVS

O script `src/citizentech/etl/tratar_ipvs.py` normaliza os campos territoriais, valida as chaves e relaciona os registros à referência distrital do IBGE.

As regras estruturais incluem:

- 576 registros detalhados;
- 96 códigos distritais distintos;
- seis grupos por distrito;
- unicidade da combinação distrito/grupo;
- validação de campos obrigatórios;
- conversão explícita das contagens para inteiros;
- consolidação de pessoas, domicílios e setores por distrito;
- cálculo da participação percentual de cada grupo na população classificada pelo IPVS.

Arquivos produzidos em `data/processed/ipvs/tratados/`:

- `ipvs_grupos_sp.parquet`;
- `ipvs_distritos_sp.parquet`.

O relatório `resumo_validacao_ipvs.csv` é gravado em `data/exports/tratamento/ipvs/`.

### 4.5. Integração do ObservaSampa

O script `src/citizentech/etl/tratar_observasampa.py` lê os JSONL preparados, associa cada região aos códigos oficiais dos distritos e grava as observações em lotes Parquet com compressão Zstandard.

A identificação distrital considera o nome normalizado da região e a referência de 96 distritos do IBGE. A rotina preserva a posição do registro de origem, os nomes recebidos, o período, os campos de indicador e variável, os valores originais e o JSON integral.

Arquivos produzidos em `data/processed/observasampa/tratados/`:

- `observasampa_indicadores_sp.parquet` — 134.567 registros;
- `observasampa_variaveis_sp.parquet` — 161.381 registros.

Relatórios produzidos em `data/exports/tratamento/observasampa/`:

- `campos_observasampa.csv`;
- `resumo_observasampa.csv`.

A conferência registro a registro entre os campos estruturados e o JSON de origem identificou correspondência integral nos 295.948 registros tratados. O perfilamento numérico também confirmou a conversibilidade dos valores observados e a unicidade das combinações candidatas de distrito, indicador/variável e período utilizadas na inspeção.

### 4.6. Tratamento da Receita Federal

O conjunto de tratamento da Receita Federal é organizado em rotinas específicas para limpeza, filtragem, normalização cadastral e consolidação por município. Os principais componentes do pipeline são:

- `src/citizentech/etl/limpar_bases.py`;
- `src/citizentech/etl/processar_bases.py`;
- `src/citizentech/etl/tratar_receita.py`;
- `src/citizentech/etl/corrigir_observasampa.py`, para a rotina específica do ObservaSampa;
- `src/citizentech/etl/validar_integracao.py`, para conferências entre conjuntos processados.

A preparação cadastral preserva os identificadores e os campos necessários às consultas por atividade econômica, situação cadastral e localização administrativa.

## 5. Engenharia geoespacial

### 5.1. Referências territoriais

A integração utiliza os códigos oficiais do IBGE como chaves de relacionamento:

| Identificador | Granularidade    | Uso                                       |
| ------------- | ---------------- | ----------------------------------------- |
| `CD_MUN`      | Município        | Identificação de São Paulo                |
| `CD_DIST`     | Distrito         | Integração distrital entre fontes         |
| `CD_SETOR`    | Setor censitário | Integração setorial e associação espacial |

Os códigos são preservados como texto para manter todos os dígitos e evitar conversões numéricas que alterem sua representação.

### 5.2. Sistemas de referência de coordenadas

A malha do IBGE utiliza SIRGAS 2000, EPSG:4674, como referência geográfica. As operações de distância são realizadas após transformação para coordenadas métricas, como EPSG:31983, apropriadas ao município de São Paulo.

A separação entre sistema geográfico e sistema projetado permite manter as geometrias compatíveis com as fontes oficiais e, simultaneamente, calcular distâncias em metros.

### 5.3. Validação e correção geométrica

O pipeline verifica a validade das geometrias antes de utilizá-las em junções espaciais. Na amostra v0, três setores tiveram suas geometrias corrigidas com `make_valid`, e os identificadores foram registrados nos metadados:

- `355030842000772`;
- `355030857000168`;
- `355030858000491`.

As alterações geométricas são registradas no `v0_metadata.json`, incluindo informações sobre a geometria anterior e posterior e a variação de área.

A geometria distrital é obtida por agregação espacial dos setores associados ao mesmo `CD_DIST`, produzindo 96 polígonos. A área total registrada para essa geometria municipal é de aproximadamente 1.521,1 km².

### 5.4. Ponto representativo e distância

Para representar cada setor em operações pontuais, o pipeline calcula um ponto interno ao polígono por meio de `representative_point()`. A operação é realizada sobre a geometria projetada, garantindo que o ponto representativo esteja contido no setor, inclusive em polígonos côncavos.

As distâncias entre setores e estabelecimentos são calculadas em metros, considerando a geometria representativa do setor e os pontos disponíveis na margem geográfica da coleta. Essas distâncias correspondem à separação espacial em linha reta, não a rotas de transporte ou deslocamentos pela malha viária.

### 5.5. Associação espacial dos estabelecimentos

Os pontos de interesse são associados aos setores por junção espacial com predicado `within`. A associação utiliza os polígonos setoriais, permitindo agregar contagens por distrito por meio da chave `CD_DIST`.

As regras de contagem distinguem:

- pontos dentro do município, utilizados nas contagens municipais;
- pontos na margem externa da coleta, utilizados como candidatos ao cálculo de distância;
- pontos classificados por categoria e corte de confiança.

Uma verificação de integridade assegura que um mesmo ponto não seja associado simultaneamente a mais de um setor. As contagens agregadas também são confrontadas com a quantidade de pontos efetivamente associados ao território.

## 6. Amostra geoespacial v0

A amostra v0 é implementada em `src/citizentech/etl/build_v0.py`. Ela combina atributos censitários do IBGE, geometria setorial e estabelecimentos provenientes de OSM e Overture.

A amostra foi estruturada para demonstrar o funcionamento das operações territoriais em três distritos:

- Mooca;
- Tatuapé;
- Itaquera.

A tabela de distritos mantém os 96 distritos municipais, permitindo posicionar os distritos demonstrativos em relação à distribuição da cidade.

### 6.1. Dimensão dos conjuntos v0

| Conjunto                                     | Registros |
| -------------------------------------------- | --------: |
| Setores municipais completos                 |    27.301 |
| Setores dos três distritos de demonstração   |       817 |
| Distritos municipais                         |        96 |
| Estabelecimentos no conjunto completo da POC |    13.704 |
| Estabelecimentos na amostra demonstrativa    |       410 |

A amostra de setores contempla 381 setores da Mooca, 259 do Tatuapé e 177 de Itaquera.

### 6.2. Variáveis territoriais

A tabela setorial da amostra reúne:

- código e nome do distrito;
- código oficial do setor;
- população residente;
- quantidade de domicílios;
- área territorial;
- ponto representativo do setor;
- contagens de farmácias e academias por fonte;
- contagens por variantes de confiança do Overture;
- densidade de estabelecimentos por 10 mil habitantes;
- distância ao estabelecimento mais próximo por categoria e fonte;
- indicadores de disponibilidade e presença das observações utilizadas.

O código do setor permanece como texto e é preservado de forma idêntica nos arquivos Parquet e CSV.

### 6.3. Contagens por fonte e confiança

As contagens municipais reproduzidas na amostra v0 são:

| Categoria | OSM | Overture ≥ 0,50 | Overture ≥ 0,75 | Overture ≥ 0,90 |
| --------- | --: | --------------: | --------------: | --------------: |
| Farmácias | 967 |           2.864 |           2.097 |           1.389 |
| Academias | 340 |           3.043 |           2.356 |           1.729 |

A comparação por diferentes cortes de confiança permite observar como a oferta mapeada varia conforme o critério de inclusão. O corte não é tratado como confirmação de funcionamento do estabelecimento.

### 6.4. Densidade por habitante

A densidade de estabelecimentos é calculada pela relação entre a quantidade de pontos e a população residente:

\[
\text{Estabelecimentos por 10 mil habitantes} =
\frac{\text{Quantidade de estabelecimentos}}{\text{População residente}} \times 10.000
\]

Quando a população do denominador é igual a zero, a densidade é mantida como valor nulo. A ausência de denominador não é convertida artificialmente em densidade zero.

### 6.5. Arquivos da amostra

Os arquivos de demonstração são organizados em `data/sample/`:

| Arquivo                                                   | Conteúdo                                                       |
| --------------------------------------------------------- | -------------------------------------------------------------- |
| `setores_v0.parquet` e `setores_v0.csv`                   | Atributos censitários e indicadores dos setores demonstrativos |
| `distritos_v0.parquet` e `distritos_v0.csv`               | Perfil distrital dos 96 distritos                              |
| `estabelecimentos_v0.parquet` e `estabelecimentos_v0.csv` | Estabelecimentos utilizados na amostra                         |
| `v0_metadata.json`                                        | Versões, contagens, fontes e metadados da geração              |

Os exports completos da POC são organizados em `data/exports/`.

## 7. Modelo de dados no PostgreSQL/PostGIS

### 7.1. Organização dos schemas

O banco utiliza três schemas funcionais:

- **`core`:** entidades territoriais, dados censitários, observações e pontos de interesse;
- **`mart`:** visões e funções orientadas à análise de oferta e perfil territorial;
- **`meta`:** informações de controle e rastreabilidade das execuções de ETL.

### 7.2. Tabelas principais

| Schema | Tabela                     | Granularidade / finalidade                                          |
| ------ | -------------------------- | ------------------------------------------------------------------- |
| `core` | `distritos`                | Uma linha por distrito, com identificador oficial e geometria       |
| `core` | `setores_ibge`             | Uma linha por setor censitário, com atributos do Censo e geometria  |
| `core` | `ipvs_grupos`              | Uma linha por distrito e grupo IPVS                                 |
| `core` | `renda_distritos_ibge`     | Indicadores de rendimento por distrito                              |
| `core` | `observasampa_observacoes` | Observações históricas de indicadores e variáveis                   |
| `core` | `pontos_overture`          | Pontos de interesse, categorias e proveniência                      |
| `core` | `estabelecimentos_receita` | Registros cadastrais de estabelecimentos filtrados territorialmente |
| `meta` | `cargas_etl`               | Registro e acompanhamento de cargas                                 |

### 7.3. Objetos analíticos

As migrações SQL organizam a camada analítica em views, views materializadas e funções reutilizáveis.

| Objeto                                            | Finalidade                                                  |
| ------------------------------------------------- | ----------------------------------------------------------- |
| `mart.pontos_overture_consolidados`               | Consolidação materializada dos pontos Overture              |
| `mart.indicadores_oferta_geral_distritos`         | Indicadores gerais de oferta por distrito                   |
| `mart.indicadores_oferta_por_categoria_distritos` | Oferta por categoria e distrito                             |
| `mart.perfil_socioeconomico_distritos`            | Integração de atributos socioeconômicos distritais          |
| `mart.perfil_comercial_categorias`                | Perfil comercial por categoria                              |
| `mart.referencia_oferta_municipal_categorias`     | Referência municipal para comparações de oferta             |
| `mart.buscar_concorrentes(...)`                   | Busca espacial por coordenadas, raio, categoria e confiança |
| `mart.comparar_oferta_comercial(...)`             | Comparação entre oferta distrital e referência municipal    |

### 7.4. Migrações SQL

O esquema é construído de forma incremental, com scripts versionados em `sql/migrations/`.

| Migração | Arquivo                                | Componentes principais                                            |
| -------- | -------------------------------------- | ----------------------------------------------------------------- |
| 001      | `001_postgis_e_schemas.sql`            | Extensão PostGIS e schemas `core`, `mart` e `meta`                |
| 002      | `002_core_dados_etl.sql`               | Tabelas territoriais, setores, IPVS e estabelecimentos cadastrais |
| 003      | `003_observasampa_e_cargas.sql`        | Observações históricas e controle de cargas                       |
| 004      | `004_geometria_distritos.sql`          | Coluna geométrica e índice espacial dos distritos                 |
| 005      | `005_geometria_setores.sql`            | Coluna geométrica e índice espacial dos setores                   |
| 006      | `006_pontos_overture.sql`              | Estrutura de pontos Overture e índices de consulta                |
| 007      | `007_indicadores_oferta_comercial.sql` | Consolidação de pontos e indicadores de oferta                    |
| 008      | `008_busca_concorrentes.sql`           | Função de busca espacial de concorrentes                          |
| 009      | `009_perfil_socioeconomico.sql`        | Renda distrital e perfil socioeconômico                           |
| 010      | `010_diagnostico_oportunidades.sql`    | Referências de oferta e comparação comercial                      |

As migrações possuem DDL versionado para permitir a criação e evolução controlada da estrutura relacional. Os índices espaciais e relacionais apoiam as operações de associação territorial, consulta por categoria e busca por proximidade.

## 8. Carga e exportação

### 8.1. Carregador unificado

O script `src/citizentech/etl/carregar_postgres.py` centraliza a verificação e a persistência dos conjuntos preparados. A interface utiliza o parâmetro `--alvo` para selecionar a entidade e dois modos operacionais:

- `--verificar`: inspeciona os arquivos de origem, o esquema e as condições de carga;
- `--carregar`: executa a persistência no PostgreSQL/PostGIS.

Os alvos contemplados incluem:

```text
distritos
setores
ipvs
observasampa
receita
geometria_distritos
geometria_setores
overture
demografia_setores
renda_distritos
```

A separação entre verificação e carga permite conferir a estrutura dos arquivos e as dependências territoriais antes da persistência.

### 8.2. Fluxo de dependências

A ordem de carga considera as relações entre as entidades:

1. Distritos, como referência administrativa municipal.
2. Setores censitários, associados aos distritos.
3. Geometrias distritais e setoriais.
4. IPVS, relacionado aos códigos distritais.
5. Renda e indicadores complementares do IBGE.
6. Demografia setorial.
7. Observações históricas do ObservaSampa.
8. Pontos Overture e respectivas consolidações.
9. Atualização das estruturas analíticas derivadas.

### 8.3. Fechamento analítico ETL v1

O script `src/citizentech/etl/fechar_etl.py` realiza a consolidação das tabelas e views para produzir snapshots analíticos orientados ao consumo por EDA e Machine Learning.

Os arquivos previstos na camada `data/exports/etl_v1/` são:

| Arquivo                                   | Conteúdo                                               | Linhas de referência da execução consolidada |
| ----------------------------------------- | ------------------------------------------------------ | -------------------------------------------: |
| `distritos_eda_ml.parquet`                | Perfil distrital e indicadores econômicos selecionados |                                           96 |
| `oferta_categorias.parquet`               | Oferta por categoria e distrito                        |                                      148.704 |
| `observasampa_economia_historico.parquet` | Quatro séries econômicas históricas                    |                                        6.144 |
| `cobertura_fontes_distritos.parquet`      | Cobertura das fontes por distrito                      |                                           96 |
| `cobertura_fontes_distritos.csv`          | Representação tabular da cobertura                     |                                           96 |
| `rankings_fontes_distritos.parquet`       | Rankings descritivos e índice exploratório             |                                           96 |
| `rankings_fontes_distritos.csv`           | Representação tabular dos rankings                     |                                           96 |
| `manifesto.json`                          | Contagens, hashes SHA-256 e anos de referência         |                                            1 |

O manifesto registra as quantidades exportadas, os hashes dos arquivos e as referências temporais das séries. Isso permite verificar a identidade dos snapshots utilizados nas análises posteriores.

## 9. Resultados quantitativos consolidados

Os resultados desta seção reúnem métricas da amostra v0, das bases tratadas e da execução consolidada do ETL v1 registrada em 13 de novembro de 2026, às 20:35 UTC. As contagens distinguem a população territorial, as observações por fonte e os pontos comerciais consolidados.

### 9.1. Dimensão territorial e demográfica

| Indicador                                       |  Resultado |
| ----------------------------------------------- | ---------: |
| Distritos                                       |         96 |
| Setores censitários                             |     27.301 |
| População residente                             | 11.451.999 |
| Domicílios                                      |  4.996.529 |
| Setores com dados complementares de domicílio 1 |     26.889 |
| Setores com dados complementares de domicílio 3 |     26.889 |
| Setores com dados complementares de demografia  |     26.889 |

### 9.2. Dimensão socioeconômica e histórica

| Fonte / indicador                              |  Resultado |
| ---------------------------------------------- | ---------: |
| IPVS — observações distrito × grupo            |        576 |
| IPVS — pessoas classificadas                   | 11.341.162 |
| IPVS — domicílios classificados                |  4.288.481 |
| IPVS — setores classificados                   |     25.875 |
| ObservaSampa — indicadores tratados            |    134.567 |
| ObservaSampa — variáveis tratadas              |    161.381 |
| ObservaSampa — total de observações            |    295.948 |
| ObservaSampa — distritos cobertos              |         96 |
| ObservaSampa — períodos por fonte              |         30 |
| ObservaSampa — séries econômicas selecionadas  |          4 |
| ObservaSampa — histórico analítico selecionado |      6.144 |

### 9.3. Dimensão comercial e geoespacial

| Indicador                                                    | Resultado da execução consolidada |
| ------------------------------------------------------------ | --------------------------------: |
| Pontos Overture originais                                    |                           483.495 |
| Pontos Overture consolidados                                 |                           483.250 |
| Registros excedentes agrupados pela regra conservadora       |                               245 |
| Categorias básicas                                           |                               254 |
| Combinações distrito/categoria — classificação básica        |                            24.384 |
| Taxonomias                                                   |                             1.295 |
| Combinações distrito/categoria — classificação por taxonomia |                           124.320 |
| Combinações de oferta exportadas                             |                           148.704 |
| Estabelecimentos cadastrais da Receita Federal               |                         2.760.370 |

As classificações básica e por taxonomia representam duas perspectivas sobre os mesmos pontos consolidados. Seus quantitativos não são somados como se fossem estabelecimentos distintos.

### 9.4. Categorias básicas com maior volume mapeado

A tabela apresenta as categorias com maior quantidade de pontos na classificação básica da oferta comercial.

| Categoria                        | Pontos mapeados |
| -------------------------------- | --------------: |
| `personal_or_beauty_service`     |          35.532 |
| `restaurant`                     |          30.125 |
| `fashion_and_apparel_store`      |          27.146 |
| `professional_service`           |          17.604 |
| Sem categoria básica             |          16.787 |
| `real_estate_service`            |          14.457 |
| `christian_place_of_worship`     |          12.806 |
| `automotive_service`             |          12.452 |
| `casual_eatery`                  |          11.530 |
| `financial_service`              |          11.315 |
| `hardware_home_and_garden_store` |          11.275 |
| `food_and_beverage_store`        |          10.678 |

### 9.5. Cobertura territorial por fonte

O inventário territorial considera volume, variedade de atributos e extensão temporal. Essas métricas descrevem a disponibilidade das informações em cada distrito.

| Métrica                                          | Mínimo | Mediana | Máximo |
| ------------------------------------------------ | -----: | ------: | -----: |
| Setores IBGE por distrito                        |     44 |     253 |  1.107 |
| Códigos de indicadores ObservaSampa por distrito |     81 |     101 |    104 |
| Períodos ObservaSampa por distrito               |     30 |      30 |     30 |
| Pontos Overture por distrito                     |    118 | 4.085,5 | 20.705 |
| Categorias básicas Overture por distrito         |     46 |     161 |    208 |

A quantidade de setores expressa a desagregação territorial de cada distrito. A quantidade de pontos mapeados expressa a presença de registros na base geográfica. Nenhuma dessas medidas, isoladamente, representa qualidade absoluta, intensidade de demanda ou viabilidade comercial.

### 9.6. Perfil comparativo de distritos

A integração permite apresentar, em uma mesma estrutura, atributos demográficos, renda, vulnerabilidade e oferta observada. A tabela ilustra três distritos utilizados em comparações funcionais de categorias.

| Distrito  | População | Rendimento médio de referência (R$) | IPVS alta/muito alta (%) |
| --------- | --------: | ----------------------------------: | -----------------------: |
| Água Rasa |    85.788 |                            6.566,57 |                     0,00 |
| Itaquera  |   210.960 |                            3.209,90 |                    15,15 |
| Moema     |    81.899 |                           16.312,52 |                     0,00 |

O campo de rendimento `V06004` corresponde ao rendimento nominal médio mensal do responsável com rendimento, conforme a definição do agregado. Ele não representa renda per capita, faturamento de empresas ou poder de compra individual.

Exemplo de distribuição de pontos mapeados para três categorias:

| Distrito  | Categoria         | Pontos | Pontos com confiança ≥ 0,7 | Pontos por 10 mil habitantes |
| --------- | ----------------- | -----: | -------------------------: | ---------------------------: |
| Água Rasa | Academias         |     43 |                         29 |                         5,01 |
| Itaquera  | Academias         |     54 |                         43 |                         2,56 |
| Moema     | Academias         |    124 |                         75 |                        15,14 |
| Água Rasa | Beleza e estética |    290 |                        152 |                        33,80 |
| Itaquera  | Beleza e estética |    625 |                        332 |                        29,63 |
| Moema     | Beleza e estética |    586 |                        336 |                        71,55 |
| Água Rasa | Restaurantes      |    246 |                        120 |                        28,68 |
| Itaquera  | Restaurantes      |    380 |                        174 |                        18,01 |
| Moema     | Restaurantes      |    699 |                        401 |                        85,35 |

### 9.7. Distribuição dos grupos IPVS

| Grupo                       | Pessoas classificadas | Domicílios classificados | Setores classificados |
| --------------------------- | --------------------: | -----------------------: | --------------------: |
| Alta Vulnerabilidade        |             1.085.667 |                  381.445 |                 2.114 |
| Baixa Vulnerabilidade       |             1.308.816 |                  510.069 |                 2.859 |
| Baixíssima Vulnerabilidade  |             1.874.333 |                  808.101 |                 5.816 |
| Média Vulnerabilidade       |               717.837 |                  254.498 |                 1.464 |
| Muito Alta Vulnerabilidade  |             1.703.098 |                  582.319 |                 3.673 |
| Muito Baixa Vulnerabilidade |             4.651.411 |                1.752.049 |                 9.949 |

A soma das pessoas classificadas pelo IPVS corresponde à população representada pela fonte. A população total do Censo é mantida como referência demográfica independente.

## 10. Indicadores territoriais e regras de cálculo

### 10.1. Oferta por habitante

A densidade comercial por habitante é expressa em pontos mapeados por 10 mil residentes. Para cada distrito e categoria, calcula-se a quantidade de registros associados ao território e divide-se pela população residente.

### 10.2. Comparação com a referência municipal

A razão de oferta compara a densidade do distrito com a densidade municipal da mesma categoria:

\[
\text{Razão de oferta} =
\frac{\text{Pontos por 10 mil habitantes no distrito}}
{\text{Pontos por 10 mil habitantes no município}}
\]

Uma razão inferior a 1 indica densidade de pontos mapeados inferior à referência municipal naquela categoria. O resultado descreve a distribuição observada, não uma previsão de demanda ou desempenho financeiro.

### 10.3. Confiança e sensibilidade

A amostra v0 compara os cortes `0.00`, `0.50`, `0.75` e `0.90`. Os diferentes limiares permitem observar a sensibilidade das contagens à confiança informada pelo Overture.

### 10.4. Histórico temporal

As observações do ObservaSampa permanecem associadas ao período original. A consolidação das séries econômicas selecionadas mantém o ano de referência de cada indicador em campos próprios, evitando tratar séries com períodos diferentes como se fossem simultâneas.

### 10.5. Disponibilidade de dados

As flags `tem_*` registram a presença dos conjuntos complementares na integração setorial. As medidas de cobertura são calculadas a partir de observações efetivamente disponíveis, sem imputação automática de ausência como zero.

## 11. Qualidade, proveniência e reprodutibilidade

A qualidade dos dados é tratada por validações em diferentes níveis:

### 11.1. Integridade tabular

- Unicidade dos códigos territoriais na granularidade correspondente.
- Preservação de códigos oficiais como texto.
- Validação da cardinalidade das junções.
- Conferência das quantidades de registros antes e depois de cada transformação.
- Separação entre valores nulos, campos vazios e valores numéricos iguais a zero.
- Preservação dos campos originais necessários à rastreabilidade.

### 11.2. Integridade geoespacial

- Validade de polígonos e geometrias utilizadas nas junções.
- Compatibilidade dos sistemas de referência de coordenadas.
- Associação de setores aos códigos distritais oficiais.
- Associação de pontos a setores por predicado espacial.
- Verificação da unicidade da associação ponto/setor.
- Cálculo de distâncias em sistema projetado e unidade métrica.

No relatório de fechamento da execução consolidada, a auditoria espacial registrou zero geometrias inválidas ou nulas para distritos, setores e pontos, zero pontos sem associação distrital e zero setores associados a códigos de distrito inexistentes.

### 11.3. Proveniência

A proveniência é preservada por meio de:

- identificadores originais e códigos territoriais;
- nomes de fontes e campos de origem;
- posição do registro nos arquivos JSONL;
- conteúdo JSON original no ObservaSampa;
- metadados dos provedores no Overture;
- versionamento das consultas de coleta;
- registro das versões e dos hashes nos metadados de geração e no manifesto analítico.

### 11.4. Manifestos e hashes

Os metadados da amostra v0 registram as informações de geração e as geometrias corrigidas. O manifesto do ETL v1 registra quantidades, hashes SHA-256 e anos das séries selecionadas. Os hashes permitem identificar precisamente os arquivos associados a cada execução.

## 12. Testes automatizados

A suíte automatizada do projeto contém 29 testes aprovados na execução registrada após a integração das rotinas de dados.

| Arquivo de teste           | Quantidade | Cobertura                                                                                                                    |
| -------------------------- | ---------: | ---------------------------------------------------------------------------------------------------------------------------- |
| `tests/test_build_v0.py`   |         23 | Regras de integração espacial, códigos territoriais, contagens, geometrias, proveniência, confiança e invariantes da amostra |
| `tests/test_db_smoke.py`   |          3 | Gravação e leitura geoespacial, registro de SRID e cálculo de distância em metros no PostGIS                                 |
| `tests/test_migrations.py` |          3 | Criação da extensão e dos schemas, idempotência da migração-base e funcionamento do PostGIS                                  |
| **Total**                  |     **29** | **29 testes aprovados**                                                                                                      |

Os testes do `build_v0.py` incluem casos sintéticos e verificações com dados reais. Entre os comportamentos cobertos estão:

- pontos dentro, fora e na fronteira dos polígonos;
- prevenção de associação de um ponto a mais de um setor;
- cortes inclusivos de confiança;
- distância conhecida em metros e preservação do índice;
- ausência de estabelecimentos representada por valor nulo na distância;
- correção de geometrias e registro da proveniência;
- identificação de licença pelo conteúdo do registro de fonte;
- leitura de elementos OSM do tipo node, way e relation;
- classificação de categorias e proveniência Overture;
- exclusão de pontos externos das contagens municipais;
- ponto representativo interno a polígonos côncavos;
- preservação de códigos territoriais como texto;
- reconciliação de totais do IBGE;
- testes de regressão das contagens e das geometrias reais.

A consistência do ambiente Python também foi verificada com `python -m pip check`, que retornou `No broken requirements found` na execução registrada.

## 13. Execução e reprodução

Os comandos abaixo representam a interface das rotinas de dados. Devem ser executados a partir da raiz do repositório, com o ambiente virtual ativo e o serviço PostgreSQL/PostGIS iniciado.

### 13.1. Ambiente

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

### 13.2. Auditoria das fontes

```bash
python -u src/citizentech/etl/auditoria_completa.py
```

### 13.3. Processamento por fonte

```bash
python -u src/citizentech/etl/processar_bases.py --fonte ibge
python -u src/citizentech/etl/processar_bases.py --fonte ipvs
python -u src/citizentech/etl/processar_bases.py --fonte observasampa
```

### 13.4. Tratamentos integrados

```bash
python -u src/citizentech/etl/tratar_ibge.py
python -u src/citizentech/etl/tratar_ipvs.py
python -u src/citizentech/etl/tratar_observasampa.py
```

### 13.5. Amostra v0

```bash
python -u src/citizentech/etl/build_v0.py
```

### 13.6. Verificação e carga no banco

O carregador oferece modos independentes para inspeção e persistência:

```bash
python -u src/citizentech/etl/carregar_postgres.py --alvo distritos --verificar
python -u src/citizentech/etl/carregar_postgres.py --alvo distritos --carregar
```

Os alvos são selecionados conforme a entidade e suas dependências territoriais. As migrações SQL versionadas são aplicadas com `psql` no serviço PostgreSQL definido em `infra/docker-compose.yml`.

### 13.7. Fechamento analítico

```bash
python -m py_compile src/citizentech/etl/fechar_etl.py
python -u src/citizentech/etl/fechar_etl.py
```

### 13.8. Testes automatizados

```bash
pytest tests/ -v
```

## 14. Integração com EDA e Machine Learning

As bases integradas fornecem uma matriz territorial com 96 unidades de análise, relacionando informações demográficas, socioeconômicas, históricas e comerciais.

A preparação para análise considera três dimensões conceituais:

1. **Contexto demográfico:** população, domicílios, densidade e composição territorial.
2. **Contexto socioeconômico:** rendimento de referência, distribuição dos grupos IPVS e indicadores históricos.
3. **Oferta observada:** quantidade de pontos por categoria, densidade por habitante, variedade de categorias e confiança dos registros.

As variáveis devem manter suas unidades e fontes de origem. A seleção para modelos requer avaliação de distribuição, escalas, correlação, valores ausentes e referência temporal.

O conjunto de 96 distritos pode ser utilizado em experimentos exploratórios de agrupamento e comparação de perfis. A avaliação deve considerar a estabilidade dos grupos, a interpretação das variáveis e a sensibilidade às escolhas de preparação.

A oferta mapeada é uma característica do ambiente comercial observado. Ela não é uma variável-alvo de faturamento, lucro, sobrevivência empresarial ou demanda efetiva. Por isso, os resultados de agrupamento e os indicadores de oferta devem ser apresentados como instrumentos de análise territorial, com interpretação contextual.

## 15. Governança, licenciamento e atribuição

### 15.1. IBGE

Os dados do Censo e os produtos geoespaciais são utilizados conforme as condições de disponibilização e os termos aplicáveis aos dados abertos do IBGE. A referência à fonte e à edição dos produtos acompanha os metadados dos conjuntos derivados.

### 15.2. OpenStreetMap

Os dados do OpenStreetMap são disponibilizados sob a Open Database License (ODbL) 1.0. A atribuição correspondente é:

`© OpenStreetMap contributors`

A origem OSM permanece identificada no pipeline e nos artefatos derivados. A combinação ou redistribuição de uma base derivada deve observar as condições de compartilhamento e atribuição da licença.

### 15.3. Overture Maps

O Overture Places utiliza informações de proveniência por registro e condições de licenciamento associadas aos provedores de origem. A composição identificada na amostra inclui CDLA-Permissive-2.0 para Meta/Microsoft, Apache-2.0 para Foursquare e CC0-1.0 para AllThePlaces.

O campo `sources` é preservado para permitir a identificação das origens. A documentação e a interface devem manter as atribuições correspondentes às fontes e aos avisos oficiais do Overture Maps.

### 15.4. Separação de proveniência

OSM e Overture são mantidos como fontes distintas na estrutura da amostra. A separação preserva a identificação da origem, facilita comparações de cobertura e mantém explícitas as condições de licenciamento de cada conjunto.

## 16. Referências técnicas

### Fontes de dados

- [IBGE — Censo Demográfico 2022](https://censo2022.ibge.gov.br/)
- [IBGE — Portal institucional](https://www.ibge.gov.br/)
- [OpenStreetMap — Copyright e licença](https://www.openstreetmap.org/copyright)
- [OpenStreetMap Wiki — Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API)
- [Overture Maps — Places](https://docs.overturemaps.org/guides/places/)
- [Overture Maps — Atribuição](https://docs.overturemaps.org/attribution/)

### Componentes técnicos

- [PostgreSQL](https://www.postgresql.org/docs/)
- [PostGIS](https://postgis.net/documentation/)
- [GeoPandas](https://geopandas.org/en/stable/)
- [Shapely](https://shapely.readthedocs.io/)
- [PyArrow](https://arrow.apache.org/docs/python/)
- [DuckDB](https://duckdb.org/docs/)
- [pytest](https://docs.pytest.org/)

---

## 17. Síntese da Engenharia de Dados

A Engenharia de Dados do APOKET organiza fontes territoriais, demográficas, socioeconômicas e comerciais em uma arquitetura baseada em arquivos analíticos, PostgreSQL e PostGIS. O pipeline preserva identificadores oficiais, integra as duas escalas territoriais do município, registra a proveniência das fontes e aplica regras explícitas para tratamento de valores, geometrias, categorias e indicadores.

A base integrada reúne 96 distritos e 27.301 setores censitários, com população de referência de 11.451.999 habitantes e 4.996.529 domicílios. O conjunto incorpora 576 observações detalhadas do IPVS, 295.948 registros tratados do ObservaSampa e fontes geoespaciais de estabelecimentos utilizadas para caracterizar a distribuição da oferta comercial. A execução consolidada do ETL v1 registra 483.250 pontos Overture após consolidação e 148.704 combinações de oferta por categoria e distrito.

A organização dos scripts, das migrações SQL, dos testes automatizados, dos relatórios e dos snapshots Parquet estabelece uma camada de dados rastreável e reutilizável. Essa estrutura fornece a base para análises exploratórias, comparação de perfis territoriais, avaliação da oferta comercial e experimentos de Machine Learning, mantendo as evidências quantitativas vinculadas às respectivas fontes, unidades e períodos de referência.
