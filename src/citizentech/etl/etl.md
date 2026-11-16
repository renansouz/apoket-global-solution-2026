# APOKET — Guia Completo de Reprodução do ETL

**FIAP Global Solution 2026.2 — CitizenTech**  
**Área:** Engenharia de Dados e Inteligência Territorial  
**Ambiente deste guia:** Windows + PowerShell + Python 3.11 + Docker Desktop  
**Banco:** PostgreSQL 17 com PostGIS  
**Objetivo:** reproduzir o ETL a partir dos arquivos originais, sem banco previamente carregado.

---

## 1. O que você vai aprender

Este guia ensina a reproduzir o ETL do APOKET, desde os arquivos de origem até a base preparada para o Machine Learning.

Ao terminar, você deverá ter:

- Dados originais organizados.
- Arquivos Parquet tratados e integrados.
- PostgreSQL/PostGIS com as tabelas e geometrias carregadas.
- Migrações SQL aplicadas.
- Indicadores comerciais disponíveis.
- Snapshots analíticos prontos para o ML v2.
- Relatórios de auditoria e validação.

**Importante:** este guia utiliza o código ETL existente no repositório. Não é necessário criar um novo carregador ou recriar manualmente as tabelas.

### Fluxo geral

```text
1. Receber os arquivos originais
                  |
                  v
2. Organizar data/raw/
                  |
                  v
3. Executar auditoria
                  |
                  v
4. Limpar e filtrar os dados
                  |
                  v
5. Tratar e integrar as fontes
                  |
                  v
6. Gerar data/processed/
                  |
                  v
7. Criar o banco com migrations 001–006
                  |
                  v
8. Carregar dados e geometrias no PostGIS
                  |
                  v
9. Aplicar migrations 007–010
                  |
                  v
10. Executar fechamento do ETL
                  |
                  v
11. Gerar data/exports/etl_v1/
                  |
                  v
12. Entregar os dados ao ML e à aplicação
```

---

# FASE 1 — Preparar o ambiente

## 2. Ferramentas necessárias

Instale no Windows:

| Ferramenta | Finalidade |
|---|---|
| Git | Clonar e atualizar o repositório |
| Python 3.11 | Executar as rotinas ETL |
| VS Code | Editar código e acompanhar a execução |
| Docker Desktop | Executar o PostgreSQL/PostGIS |
| WSL 2 | Infraestrutura de containers Linux no Windows |
| PowerShell | Executar os comandos deste guia |

O PostgreSQL ficará dentro de um container Docker. Não é necessário instalar outra instância local do PostgreSQL.

Verifique se as ferramentas funcionam:

```powershell
git --version
py -3.11 --version
docker --version
docker compose version
```

O Docker Desktop precisa estar aberto e funcionando.

## 3. Clonar o projeto

No PowerShell:

```powershell
git clone URL_DO_REPOSITORIO
cd apoket-global-solution-2026
```

Substitua `URL_DO_REPOSITORIO` pelo endereço real do repositório.

Se o projeto já estiver clonado, abra a pasta diretamente no VS Code.

Execute os comandos sempre a partir da raiz do repositório, onde estão `data`, `src`, `sql`, `infra` e `requirements.txt`.

## 4. Criar o ambiente virtual

```powershell
py -3.11 -m venv .venv

.\.venv\Scripts\python.exe -m pip install --upgrade pip

.\.venv\Scripts\python.exe -m pip install -r requirements.txt

.\.venv\Scripts\python.exe -m pip check
```

Para os recursos geoespaciais, caso não estejam incluídos no `requirements.txt`:

```powershell
.\.venv\Scripts\python.exe -m pip install geopandas pyogrio shapely pyproj pyarrow
```

### O que fazem essas bibliotecas?

- **pandas:** manipulação de tabelas.
- **PyArrow:** leitura e gravação de Parquet.
- **GeoPandas:** análise de dados geográficos.
- **Pyogrio:** leitura de GeoPackage.
- **Shapely:** manipulação e validação de geometrias.
- **PyProj:** transformação entre sistemas de coordenadas.
- **ijson:** processamento de JSONs grandes sem carregar tudo na memória.
- **psycopg:** comunicação entre Python e PostgreSQL.
- **SQLAlchemy:** integração com bancos relacionais.

Todos os comandos Python deste guia usam o executável do ambiente virtual, sem depender da ativação do PowerShell.

---

# FASE 2 — Organizar os arquivos originais

## 5. Entenda a pasta `data`

A pasta `data` é dividida conforme a fase de processamento.

```text
data/
|
|-- raw/
|   |-- ibge/
|   |-- ipvs/
|   |-- observasampa/
|   |-- receita_federal/
|   |-- overture/
|   |-- osm/
|
|-- processed/
|   |-- ibge/
|   |   |-- tratados/
|   |
|   |-- ipvs/
|   |   |-- tratados/
|   |
|   |-- observasampa/
|   |   |-- tratados/
|   |
|   |-- receita_federal/
|       |-- tratados/
|
|-- exports/
|   |-- auditoria/
|   |-- limpeza/
|   |-- tratamento/
|   |-- validacao_integrada/
|   |-- etl_v1/
|
|-- sample/
```

### Responsabilidade das pastas

**`data/raw/`**

Contém os dados originais, sem alterações. Os scripts não devem sobrescrever esses arquivos.

**`data/processed/`**

Contém os dados filtrados para São Paulo e os dados integrados. São os Parquets utilizados pelas cargas.

**`data/exports/`**

Contém os relatórios de auditoria, tratamento e fechamento. A subpasta `etl_v1` contém os snapshots utilizados pelo ML v2.

**`data/sample/`**

Contém amostras menores para testes e demonstrações. Não substitui a base completa do ETL.

## 6. Criar as pastas necessárias

No PowerShell:

```powershell
$pastas = @(
    "data/raw/ibge",
    "data/raw/ipvs",
    "data/raw/observasampa",
    "data/raw/receita_federal",
    "data/raw/overture",
    "data/raw/osm",
    "data/processed/ibge/tratados",
    "data/processed/ipvs/tratados",
    "data/processed/observasampa/tratados",
    "data/processed/receita_federal/tratados",
    "data/exports/auditoria",
    "data/exports/limpeza",
    "data/exports/tratamento",
    "data/exports/validacao_integrada",
    "data/exports/etl_v1",
    "data/sample"
)

foreach ($pasta in $pastas) {
    New-Item -ItemType Directory -Force -Path $pasta | Out-Null
}

Write-Host "[OK] Estrutura de pastas criada."
```

**A criação das pastas não gera os dados.** O próximo passo é colocar os arquivos de origem nos lugares corretos.

## 7. Arquivos originais do IBGE

Coloque os dez arquivos abaixo em `data/raw/ibge/`:

```text
data/raw/ibge/
|
|-- Agregados_por_distritos_entorno_faces_BR.csv
|-- Agregados_por_distritos_entorno_moradores_BR.csv
|-- Agregados_por_distritos_renda_responsavel_BR.csv
|-- Agregados_por_municipios_basico_BR.csv
|-- Agregados_por_setores_basico_BR.csv
|-- Agregados_por_setores_caracteristicas_domicilio1_BR_20261021.csv
|-- Agregados_por_setores_caracteristicas_domicilio3_BR_20250417.csv
|-- Agregados_por_setores_demografia_BR.csv
|
|-- SP_distritos_CD2022.gpkg
|-- SP_setores_CD2022.gpkg
```

São oito arquivos tabulares CSV e dois arquivos geográficos GPKG.

### O que é `.gpkg`?

GeoPackage é um formato baseado em SQLite, desenvolvido para armazenar dados geográficos.

No APOKET:

- `SP_distritos_CD2022.gpkg` contém os polígonos dos distritos.
- `SP_setores_CD2022.gpkg` contém os polígonos dos setores censitários.

A malha distrital recebida pode conter distritos de todo o estado de São Paulo. Na execução validada, o arquivo apresentava **1.160 registros**, dos quais o sistema selecionou os **96 distritos do município**.

Isso não é um erro.

O carregador espacial trabalha com o recorte municipal correspondente.

### CRS: sistema de coordenadas

Os dados utilizam SIRGAS 2000, EPSG:4674.

Para operações de distância em metros, o projeto também utiliza transformações métricas apropriadas, como EPSG:31983.

**Não altere manualmente o CRS apenas porque uma consulta espacial falhou.** Confira a informação original da geometria.

### Conferir os arquivos IBGE

```powershell
Get-ChildItem data/raw/ibge/
```

Você também pode verificar as camadas do GeoPackage:

```powershell
.\.venv\Scripts\python.exe -c "import pyogrio; print(pyogrio.list_layers('data/raw/ibge/SP_distritos_CD2022.gpkg'))"
```

O arquivo precisa ser um GeoPackage válido, e não um arquivo ZIP renomeado com extensão `.gpkg`.

## 8. Arquivo original do IPVS

Coloque:

```text
data/raw/ipvs/
    ipvs_msp.csv
```

O IPVS contém a distribuição de pessoas e domicílios em seis grupos de vulnerabilidade social, por distrito.

A execução de referência possui:

- 96 distritos;
- seis grupos por distrito;
- 576 observações.

O percentual de vulnerabilidade será calculado usando a população classificada no próprio IPVS, e não automaticamente a população total do Censo.

## 9. Arquivos do ObservaSampa

Coloque:

```text
data/raw/observasampa/
|
|-- ObservaSampaDadosAbertosIndicadoresJSON.json
|-- ObservaSampaDadosAbertosVariaveisJSON.json
```

São dois arquivos JSON contendo indicadores e variáveis históricas.

O processamento preserva o registro original e o associa aos distritos de São Paulo.

A análise econômica utiliza, posteriormente, quatro códigos:

| Código | Indicador |
|---|---|
| 773 | Estabelecimentos formais totais |
| 776 | Estabelecimentos formais de comércio |
| 781 | Empregos formais de comércio |
| 782 | Empregos formais totais |

O histórico selecionado para o ML possui dados de **2006 a 2021**.

## 10. Arquivos da Receita Federal

A versão utilizada pelo pipeline possui dez arquivos de estabelecimentos.

Coloque em:

```text
data/raw/receita_federal/
|
|-- K3241.K03200Y0.D61010.ESTABELE
|-- K3241.K03200Y1.D61010.ESTABELE
|-- K3241.K03200Y2.D61010.ESTABELE
|-- K3241.K03200Y3.D61010.ESTABELE
|-- K3241.K03200Y4.D61010.ESTABELE
|-- K3241.K03200Y5.D61010.ESTABELE
|-- K3241.K03200Y6.D61010.ESTABELE
|-- K3241.K03200Y7.D61010.ESTABELE
|-- K3241.K03200Y8.D61010.ESTABELE
|-- K3241.K03200Y9.D61010.ESTABELE
```

Os arquivos originais são grandes.

A rotina lê os dados em blocos e seleciona estabelecimentos com:

- UF igual a SP;
- código municipal da Receita `7107`;
- situação cadastral `02`, correspondente a ativo.

O resultado da execução original foi de **2.760.370 registros filtrados**.

Não confunda cadastro empresarial ativo com confirmação de funcionamento presencial.

**Atenção à privacidade:** os arquivos brutos e os dados tratados não devem ser publicados indiscriminadamente no GitHub.

## 11. Arquivo original do Overture Maps

Coloque:

```text
data/raw/overture/
    places_sp_bbox.parquet
```

O arquivo é uma extração geográfica da camada `places` do Overture Maps, correspondente à versão de dados utilizada no APOKET.

Ele contém informações como:

- Identificadores de pontos.
- Geometria.
- Categorias comerciais.
- Taxonomia.
- Confiança.
- Proveniência.

O carregador consultado espera **672.388 linhas no Parquet de origem do recorte geográfico**.

Na execução de referência, o banco recebeu **483.495 pontos Overture** e a consolidação analítica produziu **483.250 registros**.

Esses valores correspondem a estágios diferentes do processamento.

**Não use um Parquet arbitrário com outro recorte ou release esperando obter as mesmas contagens.**

O arquivo precisa ser a mesma extração versionada ou uma nova extração cuja mudança seja documentada e validada.

Se os totais forem diferentes, investigue antes de carregar.

## 12. OSM — fonte complementar

A pasta `data/raw/osm/` pode armazenar os resultados de consultas OpenStreetMap/Overpass, por exemplo:

`overpass_pharmacy_gym_sp.json`

O OSM foi utilizado em análises geográficas complementares e na amostra v0.

Ele não substitui o arquivo Overture esperado pelo carregador principal.

## 13. Verificar a distribuição dos arquivos

Execute:

```powershell
Get-ChildItem data/raw/ -Recurse -File |
    Select-Object FullName, Length
```

Depois:

```powershell
Test-Path data/raw/ibge/SP_distritos_CD2022.gpkg

Test-Path data/raw/ibge/SP_setores_CD2022.gpkg

Test-Path data/raw/ipvs/ipvs_msp.csv

Test-Path data/raw/overture/places_sp_bbox.parquet
```

Os quatro testes devem retornar `True` quando os arquivos correspondentes estiverem presentes.

**Não avance para a auditoria completa sem conferir também os oito CSVs do IBGE, os dois JSONs ObservaSampa e os dez arquivos da Receita Federal.**

A auditoria depende dos nomes declarados no manifesto do código.

---

# FASE 3 — Auditar as fontes

## 14. Executar a auditoria

Arquivo responsável:

`src/citizentech/etl/auditoria_completa.py`

Execute:

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/auditoria_completa.py
```

### Para que serve?

A auditoria verifica os arquivos de origem antes da transformação.

Ela examina:

- Presença dos arquivos.
- Quantidade de registros.
- Colunas e estrutura.
- Codificação.
- Abrangência territorial.
- Registros inconsistentes.
- Correspondência com o recorte de São Paulo.

A rotina audita as fontes tabulares IBGE, IPVS, ObservaSampa e Receita Federal. As validações de geometrias e do Parquet Overture são complementares e realizadas nas etapas correspondentes.

### Arquivos gerados

```text
data/exports/auditoria/
|
|-- inventario_arquivos.csv
|-- perfil_colunas.csv
|-- diagnostico_territorial.csv
|-- resumo_fontes.csv
```

### Critério para avançar

Verifique se a auditoria foi concluída sem falhas críticas e se os registros selecionados para São Paulo são coerentes com as fontes esperadas.

**Não altere a origem para fazer as contagens baterem.** A divergência precisa ser investigada.

---

# FASE 4 — Limpar e filtrar os dados

## 15. Executar o processamento por fonte

Arquivo:

`src/citizentech/etl/processar_bases.py`

Esta fase lê os arquivos originais, aplica limpeza, filtra São Paulo e grava os arquivos intermediários em `data/processed/`.

Ela depende da auditoria anterior, pois compara as quantidades processadas aos relatórios de auditoria.

Execute os quatro comandos:

### 15.1. IBGE

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/processar_bases.py --fonte ibge
```

Resultado: Parquets filtrados do IBGE em `data/processed/ibge/`.

### 15.2. IPVS

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/processar_bases.py --fonte ipvs
```

Resultado: `data/processed/ipvs/ipvs_msp_sp.parquet`.

### 15.3. ObservaSampa

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/processar_bases.py --fonte observasampa
```

Resultado: arquivos JSONL distritais em `data/processed/observasampa/`.

### 15.4. Receita Federal

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/processar_bases.py --fonte receita_federal
```

Resultado: dez Parquets filtrados em `data/processed/receita_federal/`.

### Atenção à repetição

O processador foi desenvolvido para evitar sobrescrever saídas existentes.

Para retomar arquivos Parquet concluídos, quando suportado:

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/processar_bases.py --fonte ibge --retomar
```

Use `--retomar` apenas depois de confirmar que as fontes e os resultados pertencem à mesma execução.

Não apague dados tratados para tentar fazer uma etapa passar.

---

# FASE 5 — Tratamento e integração dos dados

## 16. Integrar os dados do IBGE

Execute:

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/tratar_ibge.py
```

### O que o código faz?

- Consolida os dados básicos e complementares.
- Relaciona os setores pelos códigos oficiais.
- Relaciona os distritos por `CD_DIST`.
- Preserva registros sem dados complementares.
- Produz indicadores de cobertura.
- Impede multiplicações indevidas durante as junções.

### Resultados esperados

```text
data/processed/ibge/tratados/
|
|-- distritos_sp_integrado.parquet
|-- setores_sp_integrado.parquet
```

Contagens de referência:

- Distritos: 96.
- Setores: 27.301.

O código não deve eliminar automaticamente setores que não tenham informações complementares.

## 17. Integrar o IPVS

Execute:

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/tratar_ipvs.py
```

Esse script exige o IBGE distrital já tratado.

Resultados:

```text
data/processed/ipvs/tratados/
|
|-- ipvs_grupos_sp.parquet
|-- ipvs_distritos_sp.parquet
```

O primeiro arquivo mantém os seis grupos por distrito.

O segundo apresenta informações consolidadas para análises territoriais.

## 18. Integrar o ObservaSampa

Execute:

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/tratar_observasampa.py
```

Esse script utiliza o IBGE tratado para associar nomes e códigos distritais.

Resultados:

```text
data/processed/observasampa/tratados/
|
|-- observasampa_indicadores_sp.parquet
|-- observasampa_variaveis_sp.parquet
```

Contagens da execução de referência:

- Indicadores: 134.567.
- Variáveis: 161.381.
- Total: 295.948 registros.

O processamento mantém os períodos históricos de cada observação.

## 19. Tratar a Receita Federal

Execute:

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/tratar_receita.py
```

**Antes de executar, confira a versão do script.**

A versão utilizada no ETL consolidado deve ler:

`data/processed/receita_federal/*_sp.parquet`

E gravar em:

`data/processed/receita_federal/tratados/`

Ela normaliza CNPJ, CNAE, CEP, bairro e datas, preservando os registros selecionados.

Há versões antigas do tratamento que utilizavam `data/interim/receita_federal/` e outro fluxo. Não misture os dois pipelines.

Para conferir a interface:

```powershell
.\.venv\Scripts\python.exe src/citizentech/etl/tratar_receita.py --help
```

A versão atual do tratamento baseado em Parquet aceita `--retomar`, quando há necessidade de reutilizar arquivos já processados.

## 20. Validar a integração

Se estiver disponível na versão atual do projeto, execute:

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/etl/validar_integracao.py
```

A validação busca verificar a consistência das bases tratadas.

No fechamento original, foram registradas verificações estruturais aprovadas. Ainda assim, é necessário conferir a saída da execução atual, e não assumir aprovação por causa dos resultados de outro computador.

---

# FASE 6 — Preparar o PostgreSQL/PostGIS

## 21. Configurar o ambiente do Docker

O projeto utiliza:

- Container: `apoket-db`.
- Banco: `apoket`.
- Usuário: `apoket`.
- PostgreSQL com extensão PostGIS.

Crie o arquivo `.env` local a partir de `.env.example`, se necessário.

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Abra `.env` e configure os valores exigidos pelo projeto.

**Não envie `.env` com senhas para o GitHub.**

## 22. Iniciar o banco

```powershell
docker compose --env-file .env -f infra/docker-compose.yml up -d
```

Verifique:

```powershell
docker ps
```

Depois:

```powershell
docker exec apoket-db pg_isready -U apoket -d apoket
```

O servidor precisa aceitar conexões.

Execute também:

```powershell
docker exec apoket-db psql -U apoket -d apoket -X -c "SELECT name FROM pg_available_extensions WHERE name = 'postgis';"
```

O resultado deve mostrar que a extensão PostGIS está disponível para instalação no banco.

### Por que usar o PostGIS?

O PostgreSQL armazena tabelas e relacionamentos.

O PostGIS acrescenta tipos geográficos, índices espaciais e operações como:

- Identificar a qual distrito pertence um ponto.
- Verificar se uma geometria é válida.
- Calcular distâncias.
- Buscar estabelecimentos dentro de um raio.
- Relacionar pontos e polígonos.

---

# FASE 7 — Aplicar as migrations estruturais

## 23. O que são migrations?

São scripts SQL versionados que criam ou modificam a estrutura do banco.

No APOKET, elas estão em:

`sql/migrations/`

A ordem é importante porque algumas migrations dependem de tabelas e dados criados anteriormente.

## 24. Função PowerShell para executar uma migration

Copie este bloco para o terminal PowerShell:

```powershell
function Aplicar-Migracao([string]$Nome) {
    $Origem = "sql/migrations/$Nome"

    if (-not (Test-Path $Origem)) {
        throw "Migration não encontrada: $Origem"
    }

    Write-Host "[MIGRATION] $Nome"

    docker cp $Origem "apoket-db:/tmp/$Nome"

    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao copiar $Nome"
    }

    docker exec apoket-db psql `
        -U apoket `
        -d apoket `
        -X `
        -v ON_ERROR_STOP=1 `
        -f "/tmp/$Nome"

    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao aplicar $Nome"
    }

    Write-Host "[OK] $Nome"
}
```

A função copia o SQL para o container e usa `psql` para executá-lo.

Ela interrompe a sequência se houver erro.

### 24.1. Aplicar as migrations 001–006

Execute as seis migrations estruturais:

```powershell
Aplicar-Migracao "001_postgis_e_schemas.sql"

Aplicar-Migracao "002_core_dados_etl.sql"

Aplicar-Migracao "003_observasampa_e_cargas.sql"

Aplicar-Migracao "004_geometria_distritos.sql"

Aplicar-Migracao "005_geometria_setores.sql"

Aplicar-Migracao "006_pontos_overture.sql"
```

### Função de cada migration

| Migration | Responsabilidade |
|---|---|
| 001 | Ativa PostGIS e cria schemas |
| 002 | Cria tabelas territoriais, IPVS e Receita |
| 003 | Cria estruturas ObservaSampa e controle de cargas |
| 004 | Prepara geometria e índice de distritos |
| 005 | Prepara geometria e índice de setores |
| 006 | Prepara pontos Overture e índices espaciais |

**Não execute ainda as migrations 007–010.** Elas dependem das tabelas e fontes que serão carregadas nas próximas fases.

---

# FASE 8 — Carregar os dados no banco

## 25. Entenda o carregador único

O arquivo responsável é:

`src/citizentech/etl/carregar_postgres.py`

Ele possui dez alvos de carga:

```text
distritos
setores
ipvs
observasampa
receita
geometria_distritos
geometria_setores
demografia_setores
overture
renda_distritos
```

Cada alvo oferece dois modos.

### `--verificar`

Confere a origem e as condições da carga, sem inserir registros.

### `--carregar`

Insere os registros no PostgreSQL.

As cargas possuem verificações para impedir repetições indevidas e contam com mecanismos de transação e validação.

**Execute sempre `--verificar` antes de `--carregar`.**

## 26. Criar uma função para executar cada alvo

No mesmo terminal PowerShell:

```powershell
$PY = ".\.venv\Scripts\python.exe"

$CARREGADOR = "src/citizentech/etl/carregar_postgres.py"

function Executar-Alvo([string]$Alvo) {
    Write-Host "[VERIFICANDO] $Alvo"

    & $PY -u $CARREGADOR --alvo $Alvo --verificar

    if ($LASTEXITCODE -ne 0) {
        throw "Verificação reprovada: $Alvo"
    }

    Write-Host "[CARREGANDO] $Alvo"

    & $PY -u $CARREGADOR --alvo $Alvo --carregar

    if ($LASTEXITCODE -ne 0) {
        throw "Carga reprovada: $Alvo"
    }

    Write-Host "[OK] Alvo concluído: $Alvo"
}
```

Essa função verifica cada entidade e só inicia a carga se a verificação for aprovada.

### Importante

Ela deve ser utilizada em um banco novo e nas fases previstas. Se a carga já tiver sido realizada, não a execute novamente.

## 27. Carregar os distritos

```powershell
Executar-Alvo "distritos"
```

**Esperado:** 96 distritos em `core.distritos`.

Essa é a referência territorial das demais cargas.

## 28. Carregar os setores

```powershell
Executar-Alvo "setores"
```

**Esperado:** 27.301 setores em `core.setores_ibge`.

Os setores são associados aos códigos oficiais dos distritos.

## 29. Carregar as geometrias distritais

```powershell
Executar-Alvo "geometria_distritos"
```

Lê o GeoPackage original do IBGE.

Faz a associação espacial com `core.distritos`, preservando a referência geográfica.

**Esperado:** geometrias válidas nos 96 distritos.

## 30. Carregar as geometrias setoriais

```powershell
Executar-Alvo "geometria_setores"
```

Lê `SP_setores_CD2022.gpkg` e associa as geometrias aos setores já carregados.

**Esperado:** 27.301 geometrias setoriais válidas.

## 31. Carregar o IPVS

```powershell
Executar-Alvo "ipvs"
```

**Esperado:** 576 registros em `core.ipvs_grupos`.

## 32. Carregar a demografia dos setores

```powershell
Executar-Alvo "demografia_setores"
```

Essa etapa aproveita os atributos demográficos integrados do IBGE e atualiza a estrutura setorial do banco.

É importante para os indicadores populacionais usados pelo ML.

## 33. Carregar o ObservaSampa

```powershell
Executar-Alvo "observasampa"
```

**Esperado:** 295.948 observações em `core.observasampa_observacoes`.

## 34. Carregar a Receita Federal

```powershell
Executar-Alvo "receita"
```

**Esperado na execução de referência:** 2.760.370 estabelecimentos em `core.estabelecimentos_receita`.

Os dados cadastrais ainda não são automaticamente geocodificados por distrito.

## 35. Carregar o Overture Maps

```powershell
Executar-Alvo "overture"
```

A origem esperada é:

`data/raw/overture/places_sp_bbox.parquet`

O script verifica a integridade do arquivo e as condições de carga.

**Esperado na execução de referência:** 483.495 pontos em `core.pontos_overture`.

A contagem de origem do Parquet é diferente porque a extração geográfica e o recorte municipal não representam necessariamente o mesmo conjunto.

Se ocorrer `Origem divergente`, não modifique os valores esperados sem identificar por que a nova fonte é diferente.

---

# FASE 9 — Aplicar as migrations analíticas

Agora que os dados principais já estão carregados, podemos gerar os indicadores e funções comerciais.

## 36. Migration 007 — Oferta comercial

Execute:

```powershell
Aplicar-Migracao "007_indicadores_oferta_comercial.sql"
```

Essa migration prepara:

- Pontos Overture consolidados.
- Indicadores gerais de oferta distrital.
- Indicadores de oferta por categoria.

Na execução de referência, **483.495 pontos originais** geraram **483.250 pontos consolidados**.

## 37. Migration 008 — Busca espacial

Execute:

```powershell
Aplicar-Migracao "008_busca_concorrentes.sql"
```

Cria a função:

`mart.buscar_concorrentes(...)`

Ela permite buscar estabelecimentos próximos de uma latitude e longitude, filtrando categoria, distância e confiança.

É uma das funcionalidades principais do APOKET.

## 38. Migration 009 — Perfil socioeconômico

Execute:

```powershell
Aplicar-Migracao "009_perfil_socioeconomico.sql"
```

Essa etapa prepara a estrutura de renda distrital e os indicadores socioeconômicos.

**A carga de renda vem depois desta migration.**

## 39. Carregar a renda distrital

Execute:

```powershell
Executar-Alvo "renda_distritos"
```

A origem utilizada é:

`data/processed/ibge/tratados/distritos_sp_integrado.parquet`

O carregador utiliza a variável `V06004`, que representa o rendimento nominal médio mensal do responsável com rendimento.

**Não equivale à renda per capita.**

**Esperado:** 96 registros distritais.

## 40. Migration 010 — Diagnóstico comercial

Execute:

```powershell
Aplicar-Migracao "010_diagnostico_oportunidades.sql"
```

Cria os recursos de comparação comercial, incluindo:

- Referências municipais de oferta.
- Comparações da oferta por categoria.
- Diagnósticos distritais reutilizáveis.

Entre os objetos está:

`mart.comparar_oferta_comercial(...)`

### Ordem obrigatória

```text
Cargas do banco concluídas
          |
          v
Migration 007
          |
          v
Migration 008
          |
          v
Migration 009
          |
          v
Carga renda_distritos
          |
          v
Migration 010
```

Essa ordem deve ser preservada.

---

# FASE 10 — Conferir o banco

## 41. Verificar o PostGIS

```powershell
docker exec apoket-db psql -U apoket -d apoket -X -c "SELECT PostGIS_Version();"
```

## 42. Conferir as tabelas

```powershell
docker exec apoket-db psql -U apoket -d apoket -X -c "SELECT COUNT(*) FROM core.distritos;"
```

Resultado esperado: 96.

Também confira:

```powershell
docker exec apoket-db psql -U apoket -d apoket -X -c "SELECT COUNT(*) FROM core.setores_ibge;"
```

Resultado esperado: 27.301.

```powershell
docker exec apoket-db psql -U apoket -d apoket -X -c "SELECT COUNT(*) FROM core.pontos_overture;"
```

Resultado de referência: 483.495.

```powershell
docker exec apoket-db psql -U apoket -d apoket -X -c "SELECT COUNT(*) FROM mart.pontos_overture_consolidados;"
```

Resultado de referência: 483.250.

## 43. Conferir geometrias

```powershell
docker exec apoket-db psql -U apoket -d apoket -X -c "SELECT COUNT(*) FROM core.distritos WHERE geom IS NULL OR NOT ST_IsValid(geom);"
```

Resultado esperado: zero.

Execute a mesma lógica para os setores:

```powershell
docker exec apoket-db psql -U apoket -d apoket -X -c "SELECT COUNT(*) FROM core.setores_ibge WHERE geom IS NULL OR NOT ST_IsValid(geom);"
```

Resultado esperado: zero.

## 44. Conferir os indicadores comerciais

```powershell
docker exec apoket-db psql -U apoket -d apoket -X -c "SELECT COUNT(*) FROM mart.indicadores_oferta_por_categoria_distritos;"
```

Resultado de referência: 148.704 combinações distrito/categoria.

As categorias básicas e taxonômicas são duas classificações sobre os mesmos pontos. Não some suas contagens como se fossem estabelecimentos distintos.

---

# FASE 11 — Fechar o ETL

## 45. Executar o fechamento

Arquivo responsável:

`src/citizentech/etl/fechar_etl.py`

Execute:

```powershell
.\.venv\Scripts\python.exe -m py_compile src/citizentech/etl/fechar_etl.py

.\.venv\Scripts\python.exe -u src/citizentech/etl/fechar_etl.py
```

### O que esse script faz?

Ele consulta o banco já carregado, valida a integração, exporta snapshots e registra metadados.

**Ele não executa as cargas `core` no lugar do carregador.**

## 46. Arquivos finais esperados

```text
data/exports/etl_v1/
|
|-- distritos_eda_ml.parquet
|-- oferta_categorias.parquet
|-- observasampa_economia_historico.parquet
|-- cobertura_fontes_distritos.parquet
|-- cobertura_fontes_distritos.csv
|-- rankings_fontes_distritos.parquet
|-- rankings_fontes_distritos.csv
|-- manifesto.json
```

Principais contagens:

| Arquivo | Registros |
|---|---:|
| distritos_eda_ml.parquet | 96 |
| oferta_categorias.parquet | 148.704 |
| observasampa_economia_historico.parquet | 6.144 |
| cobertura_fontes_distritos.parquet | 96 |
| rankings_fontes_distritos.parquet | 96 |

O `manifesto.json` registra contagens, hashes e informações de referência dos snapshots.

---

# FASE 12 — Verificar os Parquets finais

## 47. Por que verificar?

A existência de um arquivo não garante que ele esteja completo.

Precisamos verificar as quantidades para identificar arquivos truncados, versões diferentes ou exportações incompletas.

Execute:

```powershell
@'
from pathlib import Path
import pyarrow.parquet as pq

pasta = Path("data/exports/etl_v1")

esperados = {
    "distritos_eda_ml.parquet": 96,
    "oferta_categorias.parquet": 148704,
    "observasampa_economia_historico.parquet": 6144,
    "cobertura_fontes_distritos.parquet": 96,
    "rankings_fontes_distritos.parquet": 96,
}

for nome, quantidade in esperados.items():
    caminho = pasta / nome

    if not caminho.is_file():
        raise FileNotFoundError(caminho)

    total = pq.ParquetFile(
        caminho
    ).metadata.num_rows

    print(f"{nome}: {total:,} linhas")

    if total != quantidade:
        raise ValueError(
            f"Quantidade divergente em {nome}: "
            f"{total} != {quantidade}"
        )

if not (pasta / "manifesto.json").is_file():
    raise FileNotFoundError(
        pasta / "manifesto.json"
    )

print("[OK] Snapshots do ETL conferidos.")
'@ | .\.venv\Scripts\python.exe -
```

### Interpretação

Se todas as contagens forem aprovadas, os principais arquivos analíticos estão disponíveis para consumo.

Essa verificação não substitui os controles de integridade, qualidade e semântica das etapas anteriores.

---

# FASE 13 — Entregar os dados ao Machine Learning

## 48. Qual é a relação entre ETL e ML?

O ETL é responsável por produzir dados organizados e verificáveis.

O Machine Learning é responsável por analisar as características distritais e identificar perfis territoriais.

O ML **não deve precisar repetir o tratamento dos arquivos brutos**.

Ele consome principalmente:

- `distritos_eda_ml.parquet`;
- `oferta_categorias.parquet`;
- `observasampa_economia_historico.parquet`;
- `cobertura_fontes_distritos.parquet`.

## 49. Conferir a integração com o ML v2

Se o módulo ML estiver disponível:

```powershell
.\.venv\Scripts\python.exe -u src/citizentech/ml/apoket_entrega_v2.py auditar
```

Esse comando deve conseguir ler os snapshots gerados.

Na execução validada do projeto, a auditoria encontrou 96 distritos.

Para as consultas de concorrentes e competitividade espacial, o banco PostGIS precisa continuar funcionando.

---

# FASE 14 — Como identificar e resolver os principais erros

## 50. Arquivo original não encontrado

Exemplo:

`FileNotFoundError: data/raw/ibge/...`

**Causa:** nome ou pasta diferente do manifesto.

**Solução:** confira `data/raw/`, nome, extensão e versão do arquivo. Não renomeie um arquivo diferente apenas para satisfazer o caminho.

## 51. Erro de codificação CSV

Algumas fontes utilizam codificações distintas:

- Parte do IBGE: CP1252.
- Alguns arquivos IBGE recentes: UTF-8 com BOM.
- IPVS: CP1252.
- Receita Federal: Latin-1.
- ObservaSampa JSON: UTF-8.

O pipeline já possui regras de leitura por fonte.

Se ocorrer erro de codificação, confira a versão recebida, pois ela pode diferir da fonte utilizada originalmente.

## 52. Saída existente

Exemplo:

`FileExistsError: Saída já existente`

Isso significa que o script encontrou um arquivo de processamento anterior e recusou sobrescrevê-lo.

**Não apague automaticamente.**

Verifique se é um resultado completo, se pertence à mesma versão e se o script oferece uma opção segura de retomada.

## 53. Erro de Parquet

Exemplo:

`ArrowInvalid`, `Parquet magic bytes not found` ou `FileNotFoundError`.

Verifique se o arquivo foi transferido por completo e se realmente está em formato Parquet.

Um arquivo renomeado com extensão `.parquet` não se torna um Parquet válido.

## 54. Erro do GeoPackage

Exemplo:

`Cannot open data source` ou ausência de `CD_DIST`.

Verifique o arquivo original, suas camadas, colunas, CRS e integridade.

Não confunda a existência de 1.160 distritos na malha estadual com erro de recorte: o ETL seleciona os 96 distritos municipais.

## 55. Erro no Docker

Exemplo:

`No such container: apoket-db`

Verifique se o Docker Desktop está funcionando e se o Compose correto foi iniciado.

```powershell
docker ps
```

## 56. Erro de tabela inexistente

Exemplo:

`relation core.distritos does not exist`

Possíveis causas:

- Migration estrutural não executada.
- Migração executada em outro banco.
- Banco ou schema incorreto.

Confira as migrations 001–006.

## 57. Erro ao repetir uma carga

Exemplo:

`Tabela já contém registros`

O carregador utiliza mecanismos de proteção contra carga duplicada.

Não execute novamente `--carregar` sobre uma tabela preenchida.

Se a intenção for reconstruir tudo, planeje uma nova instalação e preserve os resultados anteriores.

## 58. Origem Overture divergente

Exemplo:

`Origem divergente: ... registros`

A versão do carregador consultada espera 672.388 linhas na origem Overture.

Se o valor for diferente:

1. Confira o nome do arquivo.
2. Confira se a extração corresponde ao mesmo recorte geográfico.
3. Compare a release e o esquema da fonte.
4. Confira a quantidade original de linhas.
5. Investigue as transformações e os filtros.

Não modifique o código apenas para ignorar a divergência.

## 59. Falha em uma migration

Pare a sequência.

Verifique:

- Nome e ordem do arquivo SQL.
- Tabelas das quais depende.
- Estado da carga anterior.
- Mensagem de erro PostgreSQL.
- Existência prévia dos objetos.

Não continue para as próximas migrations se a anterior falhar.

---

# FASE 15 — Checklist de conclusão

Antes de entregar os dados ao outro integrante, confirme:

- [ ] Ambiente Python configurado.
- [ ] Docker Desktop funcionando.
- [ ] Arquivos brutos corretamente distribuídos em `data/raw`.
- [ ] Oito CSVs do IBGE disponíveis.
- [ ] Dois GeoPackages do IBGE disponíveis.
- [ ] IPVS disponível.
- [ ] Dois JSONs ObservaSampa disponíveis.
- [ ] Dez arquivos originais da Receita disponíveis.
- [ ] Overture versionado disponível.
- [ ] Auditoria concluída.
- [ ] Processamento das fontes concluído.
- [ ] Integração IBGE concluída.
- [ ] Tratamento IPVS concluído.
- [ ] Tratamento ObservaSampa concluído.
- [ ] Tratamento Receita Federal concluído.
- [ ] Migrations 001–006 aplicadas.
- [ ] Distritos e setores carregados.
- [ ] Geometrias carregadas e válidas.
- [ ] IPVS, demografia e ObservaSampa carregados.
- [ ] Receita e Overture carregados.
- [ ] Migrations 007, 008 e 009 aplicadas.
- [ ] Renda distrital carregada.
- [ ] Migration 010 aplicada.
- [ ] Funções e indicadores comerciais disponíveis.
- [ ] `fechar_etl.py` concluído.
- [ ] Snapshots Parquet verificados.
- [ ] Manifesto de fechamento disponível.
- [ ] ML v2 consegue ler os dados.
- [ ] Nenhuma fonte original foi alterada.

---

# FASE 16 — Resumo da ordem de execução

**Use esta seção como roteiro depois de compreender as fases anteriores.**

```text
PREPARAÇÃO
    |
    |-- Instalar Python e bibliotecas
    |-- Iniciar Docker/PostGIS
    |-- Organizar data/raw/
    |
    v
AUDITORIA
    |
    |-- auditoria_completa.py
    |
    v
PROCESSAMENTO
    |
    |-- processar_bases.py --fonte ibge
    |-- processar_bases.py --fonte ipvs
    |-- processar_bases.py --fonte observasampa
    |-- processar_bases.py --fonte receita_federal
    |
    v
TRATAMENTO
    |
    |-- tratar_ibge.py
    |-- tratar_ipvs.py
    |-- tratar_observasampa.py
    |-- tratar_receita.py
    |-- validar_integracao.py
    |
    v
MIGRATIONS INICIAIS
    |
    |-- 001
    |-- 002
    |-- 003
    |-- 004
    |-- 005
    |-- 006
    |
    v
CARGAS PRINCIPAIS
    |
    |-- distritos
    |-- setores
    |-- geometria_distritos
    |-- geometria_setores
    |-- ipvs
    |-- demografia_setores
    |-- observasampa
    |-- receita
    |-- overture
    |
    v
MIGRATIONS ANALÍTICAS
    |
    |-- 007
    |-- 008
    |-- 009
    |-- renda_distritos
    |-- 010
    |
    v
FECHAMENTO
    |
    |-- fechar_etl.py
    |
    v
VALIDAÇÃO
    |
    |-- Conferir contagens
    |-- Conferir geometrias
    |-- Conferir Parquets
    |-- Conferir manifesto
    |
    v
ETL CONCLUÍDO
    |
    v
ML V2 E APLICAÇÃO APOKET
```

## Observação final

O APOKET não utiliza o ETL para prever lucro ou determinar automaticamente onde um comércio deve abrir.

A Engenharia de Dados disponibiliza informações demográficas, socioeconômicas, econômicas e geoespaciais confiáveis dentro dos limites de cada fonte.

Esses dados são utilizados pelo EDA, pelo Machine Learning e pelas consultas comerciais da aplicação.

**Critério de conclusão:** o ETL só deve ser considerado reproduzido quando todas as fases tiverem terminado sem erros e os dados finais tiverem sido conferidos contra o manifesto e as validações.

---

**Documento:** `GUIA_EXECUCAO_ETL.md`  
**Responsabilidade:** Engenharia de Dados  
**Versão de referência:** ETL v1 utilizado pelo APOKET ML v2  
**Ambiente:** Windows, PowerShell, Python 3.11, PostgreSQL/PostGIS em Docker.