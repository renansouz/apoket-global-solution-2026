# Apoket — Relatório técnico de fechamento do ETL (v1)

**Gerado automaticamente:** 15/11/2026 14:20 UTC  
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

| Objeto | Registros |
| --- | --- |
| distritos | 96 |
| setores | 27.301 |
| ipvs | 576 |
| observasampa | 295.948 |
| receita | 2.760.370 |
| overture | 483.495 |
| consolidados | 483.250 |
| renda | 96 |
| ofertas | 148.704 |
| populacao | 11.451.999 |

**Deduplicação conservadora do Overture:** 483.495 pontos originais → 483.250 consolidados. Foram agrupados 245 registros excedentes conforme regra determinística. Isso **não** comprova que cada registro agrupado era um estabelecimento duplicado.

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

| Nível | Categorias | Combinações distrito/categoria | Pontos contabilizados |
| --- | --- | --- | --- |
| basica | 254 | 24.384 | 483.250 |
| taxonomia | 1.295 | 124.320 | 483.250 |

**Atenção:** as classificações básica e taxonomia contam os mesmos pontos sob dois esquemas diferentes. Não se deve somar os totais como se fossem estabelecimentos distintos.

### Categorias básicas mais presentes

| Categoria | Pontos mapeados |
| --- | --- |
| personal_or_beauty_service | 35.532 |
| restaurant | 30.125 |
| fashion_and_apparel_store | 27.146 |
| professional_service | 17.604 |
| (sem categoria) | 16.787 |
| real_estate_service | 14.457 |
| christian_place_of_worship | 12.806 |
| automotive_service | 12.452 |
| casual_eatery | 11.530 |
| financial_service | 11.315 |
| hardware_home_and_garden_store | 11.275 |
| food_and_beverage_store | 10.678 |

## 7. Cobertura territorial e completude das fontes — EDA 0

Esta análise documenta **quais informações estão disponíveis em cada distrito**. É uma auditoria de cobertura, **não** um ranking de qualidade ou potencial de investimento. Os resultados abaixo são consultados diretamente no PostgreSQL em cada execução e exportados para consulta posterior.

### 7.1 Abrangência das fontes com associação distrital

| Fonte | Distritos cobertos | Volume total | Unidade contabilizada |
| --- | --- | --- | --- |
| IBGE (setores) | 96 | 27.301 | setores com distrito associado |
| IBGE (renda) | 96 | 96 | distritos com V06004 disponível |
| IPVS | 96 | 576 | grupos distrito × vulnerabilidade |
| ObservaSampa | 96 | 295.948 | observações históricas |
| Overture consolidado | 96 | 483.250 | POIs mapeados e consolidados |

A **Receita Federal não entra na contagem por distrito**, porque seus 2.760.370 registros foram filtrados para o município, mas **não foram geocodificados nem associados com segurança a distritos**. Sua ausência nesta tabela não significa falta de dados de CNPJ.

### 7.2 Variação da disponibilidade entre distritos

| Métrica | Mínimo | Mediana | Máximo |
| --- | --- | --- | --- |
| Setores IBGE por distrito | 44 | 253,0 | 1.107 |
| Códigos de indicadores ObservaSampa por distrito | 81 | 101,0 | 104 |
| Períodos ObservaSampa por distrito | 30 | 30,0 | 30 |
| Pontos Overture por distrito | 118 | 4.085,5 | 20.705 |
| Categorias básicas Overture por distrito | 46 | 161,0 | 208 |

- **IBGE:** número de setores por distrito indica granularidade/recorte territorial e depende da configuração populacional e geográfica, não é nota de qualidade. A presença de `populacao=0` não é automaticamente ausência do dado.
- **IPVS:** seis grupos são classes de vulnerabilidade; **não** são seis indicadores independentes. A contagem de grupos não mede qualidade metodológica.
- **ObservaSampa:** códigos distintos e períodos documentam disponibilidade do histórico; presença de um período não implica que todos os indicadores tenham valores naquele período.
- **Overture:** a quantidade de POIs e a diversidade de categorias refletem simultaneamente atividade local e intensidade de mapeamento. Confiança elevada não é sinônimo de cobertura completa nem estabelecimento em funcionamento.

### 7.3 Vinte distritos em destaque no inventário ObservaSampa

**Ordenação transparente:** número de códigos de indicadores ObservaSampa (decrescente), número de períodos (decrescente) e porcentagem de pontos Overture com confiança ≥ 0,7 (desempate). O resultado é **prioridade de disponibilidade aparente**, não um ranking único de qualidade.

| Distrito | Setores IBGE | Grupos IPVS | Indicadores Obs. | Períodos Obs. | Registros Obs. | POIs Overture | Categorias básicas | POIs confiança ≥ 0,7 (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| São Miguel | 166 | 6 | 104 | 30 | 3.124 | 3.627 | 158 | 47,1 |
| Santana | 297 | 6 | 104 | 30 | 3.128 | 10.416 | 190 | 47,0 |
| Jaraguá | 565 | 6 | 104 | 30 | 3.148 | 3.714 | 157 | 44,2 |
| Pirituba | 487 | 6 | 104 | 30 | 3.134 | 5.068 | 167 | 44,1 |
| Liberdade | 195 | 6 | 104 | 30 | 3.106 | 4.103 | 176 | 43,6 |
| Sapopemba | 478 | 6 | 104 | 30 | 3.122 | 5.230 | 150 | 41,7 |
| Cidade Tiradentes | 428 | 6 | 104 | 30 | 3.148 | 2.665 | 140 | 41,6 |
| Santo Amaro | 242 | 6 | 103 | 30 | 3.123 | 11.658 | 192 | 48,4 |
| Vila Guilherme | 110 | 6 | 101 | 30 | 3.081 | 3.481 | 163 | 50,1 |
| Mooca | 177 | 6 | 101 | 30 | 3.087 | 6.669 | 177 | 49,6 |
| Campo Grande | 280 | 6 | 101 | 30 | 3.107 | 4.885 | 173 | 49,3 |
| Jaguaré | 140 | 6 | 101 | 30 | 3.107 | 1.847 | 143 | 49,2 |
| Vila Sônia | 318 | 6 | 101 | 30 | 3.077 | 4.056 | 171 | 49,1 |
| Morumbi | 145 | 6 | 101 | 30 | 3.093 | 3.048 | 153 | 48,9 |
| Cursino | 283 | 6 | 101 | 30 | 3.107 | 4.068 | 164 | 47,6 |
| Campo Belo | 252 | 6 | 101 | 30 | 3.107 | 6.009 | 186 | 47,5 |
| Vila Leopoldina | 133 | 6 | 101 | 30 | 3.081 | 3.946 | 167 | 47,4 |
| Cidade Dutra | 381 | 6 | 101 | 30 | 3.107 | 5.216 | 174 | 47,3 |
| Ipiranga | 294 | 6 | 101 | 30 | 3.107 | 7.151 | 174 | 47,3 |
| Butantã | 156 | 6 | 101 | 30 | 3.100 | 4.142 | 177 | 47,2 |

### 7.4 Dez distritos com menor disponibilidade aparente de códigos ObservaSampa

**Ordenação:** códigos de indicadores e períodos crescentes, seguida de confiança Overture crescente. São distritos a examinar quanto à **completude das variáveis**, não locais necessariamente piores para instalar um negócio.

| Distrito | Indicadores Obs. | Períodos Obs. | Registros Obs. | POIs Overture | POIs confiança ≥ 0,7 (%) |
| --- | --- | --- | --- | --- | --- |
| Marsilac | 81 | 30 | 2.882 | 118 | 44,9 |
| Alto de Pinheiros | 82 | 30 | 2.870 | 2.500 | 51,6 |
| Barra Funda | 84 | 30 | 2.884 | 5.015 | 43,5 |
| Brás | 93 | 30 | 3.010 | 5.953 | 33,5 |
| República | 93 | 30 | 2.999 | 11.011 | 39,5 |
| Jardim Paulista | 93 | 30 | 3.003 | 16.176 | 39,7 |
| Consolação | 93 | 30 | 3.004 | 8.719 | 41,4 |
| Santa Cecília | 93 | 30 | 2.999 | 5.195 | 44,0 |
| Cambuci | 93 | 30 | 3.014 | 2.388 | 45,6 |
| Lapa | 95 | 30 | 3.005 | 7.393 | 49,0 |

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

| Posição | Distrito | Setores IBGE | Setores com população (%) | Setores com domicílios (%) |
| --- | --- | --- | --- | --- |
| 1 | Grajaú | 1.107 | 100,0 | 100,0 |
| 2 | Jardim Ângela | 745 | 100,0 | 100,0 |
| 3 | Sacomã | 603 | 100,0 | 100,0 |
| 4 | Jabaquara | 578 | 100,0 | 100,0 |
| 5 | Jaraguá | 565 | 100,0 | 100,0 |
| 6 | Vila Mariana | 561 | 100,0 | 100,0 |
| 7 | Jardim São Luís | 558 | 100,0 | 100,0 |
| 8 | Capão Redondo | 549 | 100,0 | 100,0 |
| 9 | Cidade Ademar | 543 | 100,0 | 100,0 |
| 10 | Campo Limpo | 522 | 100,0 | 100,0 |
| 11 | Brasilândia | 521 | 100,0 | 100,0 |
| 12 | Pirituba | 487 | 100,0 | 100,0 |
| 13 | Sapopemba | 478 | 100,0 | 100,0 |
| 14 | Parelheiros | 455 | 100,0 | 100,0 |
| 15 | Saúde | 452 | 100,0 | 100,0 |

#### 7.6.2 IPVS — regiões com mais pessoas representadas (Top 15)

**Os 96 distritos possuem os seis grupos do IPVS. Logo, há empate em cobertura de grupos.** A tabela abaixo classifica o número de pessoas representadas pelo índice, que é uma medida de tamanho populacional da base, e não quantidade de indicadores ou qualidade.

| Posição por pessoas | Distrito | Grupos IPVS | Pessoas classificadas |
| --- | --- | --- | --- |
| 1 | Grajaú | 6 | 377.998 |
| 2 | Jardim Ângela | 6 | 308.244 |
| 3 | Capão Redondo | 6 | 269.104 |
| 4 | Sapopemba | 6 | 266.116 |
| 5 | Sacomã | 6 | 260.566 |
| 6 | Jardim São Luís | 6 | 257.091 |
| 7 | Cidade Ademar | 6 | 248.255 |
| 8 | Brasilândia | 6 | 242.301 |
| 9 | Campo Limpo | 6 | 234.293 |
| 10 | Jabaquara | 6 | 212.788 |
| 11 | Itaquera | 6 | 210.249 |
| 12 | Jaraguá | 6 | 208.774 |
| 13 | Itaim Paulista | 6 | 204.222 |
| 14 | Tremembé | 6 | 194.354 |
| 15 | Cidade Tiradentes | 6 | 191.888 |

#### 7.6.3 ObservaSampa — mais indicadores distintos disponíveis (Top 15)

Primeiro considera quantidade de códigos de indicadores distintos. Empates são apresentados por número de registros históricos, sem afirmar que todas as séries são completas.

| Posição por indicadores | Distrito | Indicadores | Períodos | Registros históricos | Valores preenchidos (%) |
| --- | --- | --- | --- | --- | --- |
| 1 | Cidade Tiradentes | 104 | 30 | 3.148 | 100,0 |
| 1 | Jaraguá | 104 | 30 | 3.148 | 100,0 |
| 1 | Pirituba | 104 | 30 | 3.134 | 100,0 |
| 1 | Santana | 104 | 30 | 3.128 | 100,0 |
| 1 | São Miguel | 104 | 30 | 3.124 | 100,0 |
| 1 | Sapopemba | 104 | 30 | 3.122 | 100,0 |
| 1 | Liberdade | 104 | 30 | 3.106 | 100,0 |
| 8 | Santo Amaro | 103 | 30 | 3.123 | 100,0 |
| 9 | Brasilândia | 101 | 30 | 3.107 | 100,0 |
| 9 | Cachoeirinha | 101 | 30 | 3.107 | 100,0 |
| 9 | Campo Belo | 101 | 30 | 3.107 | 100,0 |
| 9 | Campo Grande | 101 | 30 | 3.107 | 100,0 |
| 9 | Campo Limpo | 101 | 30 | 3.107 | 100,0 |
| 9 | Capão Redondo | 101 | 30 | 3.107 | 100,0 |
| 9 | Carrão | 101 | 30 | 3.107 | 100,0 |

#### 7.6.4 Overture — mais pontos comerciais mapeados (Top 15)

Ordenação por quantidade absoluta de POIs. A quantidade depende tanto da atividade comercial quanto da intensidade de mapeamento; não é medida isolada de completude.

| Posição | Distrito | POIs consolidados | Categorias básicas | Confiança ≥ 0,7 (%) |
| --- | --- | --- | --- | --- |
| 1 | Itaim Bibi | 20.705 | 198 | 42,7 |
| 2 | Jardim Paulista | 16.176 | 200 | 39,7 |
| 3 | Pinheiros | 14.685 | 208 | 43,8 |
| 4 | Vila Mariana | 14.437 | 195 | 43,6 |
| 5 | Tatuapé | 12.886 | 186 | 45,6 |
| 6 | Moema | 11.996 | 198 | 46,5 |
| 7 | Santo Amaro | 11.658 | 192 | 48,4 |
| 8 | República | 11.011 | 181 | 39,5 |
| 9 | Bela Vista | 10.754 | 191 | 36,9 |
| 10 | Santana | 10.416 | 190 | 47,0 |
| 11 | Consolação | 8.719 | 188 | 41,4 |
| 12 | Saúde | 8.545 | 193 | 46,6 |
| 13 | Sé | 8.261 | 177 | 34,4 |
| 14 | Lapa | 7.393 | 182 | 49,0 |
| 15 | Ipiranga | 7.151 | 174 | 47,3 |

#### 7.6.5 Overture — mais categorias comerciais distintas (Top 15)

Um distrito pode possuir relativamente poucos POIs, mas abranger muitas categorias diferentes. Por isso, diversidade e volume aparecem em rankings separados.

| Posição | Distrito | Categorias básicas | Taxonomias distintas | POIs consolidados |
| --- | --- | --- | --- | --- |
| 1 | Pinheiros | 208 | 732 | 14.685 |
| 2 | Jardim Paulista | 200 | 710 | 16.176 |
| 3 | Itaim Bibi | 198 | 742 | 20.705 |
| 3 | Moema | 198 | 679 | 11.996 |
| 5 | Vila Mariana | 195 | 680 | 14.437 |
| 6 | Saúde | 193 | 629 | 8.545 |
| 7 | Santo Amaro | 192 | 669 | 11.658 |
| 8 | Bela Vista | 191 | 626 | 10.754 |
| 9 | Santana | 190 | 630 | 10.416 |
| 10 | Consolação | 188 | 615 | 8.719 |
| 11 | Tatuapé | 186 | 642 | 12.886 |
| 11 | Campo Belo | 186 | 570 | 6.009 |
| 13 | Perdizes | 185 | 598 | 6.949 |
| 14 | Barra Funda | 183 | 515 | 5.015 |
| 15 | Lapa | 182 | 604 | 7.393 |

### 7.7 Ranking multifonte exploratório — maior volume/variedade relativa (Top 20)

Para permitir uma visão comparativa **sem somar coisas incompatíveis**, cada distrito recebe um percentil dentro dos 96 distritos para três dimensões: (1) número de setores IBGE, (2) indicadores ObservaSampa distintos e (3) categorias básicas Overture distintas. O índice é a **média simples dos três percentis × 100**, com peso igual entre essas fontes. O IPVS e a renda são descritos separadamente porque cobrem todos os distritos, não oferecendo variação útil de presença. A composição e os pesos são escolhas exploratórias, não um índice estatisticamente validado.

**Não usar como ranking de qualidade dos dados, demanda, desenvolvimento ou viabilidade de abrir um negócio.** Para avaliar qualidade serão necessárias métricas adicionais de atualidade, precisão, valores faltantes por variável e viés territorial.

| Posição | Distrito | Setores IBGE | Indicadores Obs. | Categorias Overture | Índice descritivo (0-100) |
| --- | --- | --- | --- | --- | --- |
| 1 | Santana | 297 | 104 | 190 | 85,42 |
| 2 | Pirituba | 487 | 104 | 167 | 83,85 |
| 3 | Jabaquara | 578 | 101 | 182 | 80,03 |
| 4 | Jaraguá | 565 | 104 | 157 | 78,99 |
| 5 | Santo Amaro | 242 | 103 | 192 | 78,12 |
| 6 | Itaim Bibi | 373 | 101 | 198 | 77,60 |
| 7 | Grajaú | 1.107 | 101 | 169 | 76,04 |
| 8 | Sacomã | 603 | 101 | 171 | 75,87 |
| 9 | Cidade Dutra | 381 | 101 | 174 | 71,88 |
| 10 | Sapopemba | 478 | 104 | 150 | 71,53 |
| 11 | Cidade Ademar | 543 | 101 | 165 | 71,01 |
| 12 | Jardim São Luís | 558 | 101 | 164 | 70,83 |
| 13 | Vila Mariana | 561 | 100 | 195 | 69,62 |
| 14 | Liberdade | 195 | 104 | 176 | 68,40 |
| 15 | Vila Andrade | 378 | 101 | 168 | 68,23 |
| 16 | Capão Redondo | 549 | 101 | 162 | 68,06 |
| 17 | Vila Sônia | 318 | 101 | 171 | 67,88 |
| 18 | Tatuapé | 259 | 101 | 186 | 67,19 |
| 19 | Ipiranga | 294 | 101 | 174 | 66,84 |
| 20 | Saúde | 452 | 100 | 193 | 66,15 |

Os rankings completos dos **96 distritos**, com todas as posições e medidas, são exportados em `rankings_fontes_distritos.parquet` e `rankings_fontes_distritos.csv`.

### 7.8 Comparação direta: Itaquera × São Miguel — qual possui mais informações?

A comparação abaixo responde à pergunta **distrito contra distrito**, incluindo IBGE, IPVS, ObservaSampa e Overture, sem Receita Federal. Em cada linha, «maior medida» significa **maior valor daquela métrica**, não necessariamente mais qualidade ou cobertura estatística.

| Fonte | Medida | Itaquera | São Miguel | Maior medida |
| --- | --- | --- | --- | --- |
| IBGE | Setores censitários | 381 | 166 | Itaquera |
| IBGE | Renda distrital disponível (0/1) | 1 | 1 | Empate |
| IPVS | Grupos de vulnerabilidade | 6 | 6 | Empate |
| IPVS | Pessoas classificadas (não mede completude) | 210.249 | 80.509 | Itaquera |
| ObservaSampa | Indicadores distintos | 101 | 104 | São Miguel |
| ObservaSampa | Períodos distintos | 30 | 30 | Empate |
| ObservaSampa | Observações históricas | 3.107 | 3.124 | São Miguel |
| Overture | Pontos consolidados | 5.998 | 3.627 | Itaquera |
| Overture | Categorias básicas distintas | 161 | 158 | Itaquera |
| Overture | Pontos com confiança >= 0,7 (%) | 44,3 | 47,1 | São Miguel |
| Multifonte (exploratório) | Índice de volume/variedade (0-100) | 63,19 | 55,90 | Itaquera |
| Multifonte (exploratório) | Posição entre 96 distritos | 27 | 40 | Itaquera |

**Como interpretar o resultado combinado:** o índice multifonte é uma síntese **exploratória** dos percentis de três medidas comparáveis por ranking: setores IBGE, indicadores distintos ObservaSampa e categorias básicas Overture, cada fonte com peso 1/3. A renda e os seis grupos IPVS estão presentes nos 96 distritos e, portanto, empatam em disponibilidade básica; adicionar esses campos ao índice não mudaria a ordem. O ranking não mede quantos tipos distintos de informação existem no conteúdo integral de cada arquivo.

**Exemplo de cautela:** um distrito maior pode ter mais setores IBGE e mais pontos comerciais sem ter cobertura superior. Uma porcentagem maior de pontos com confiança ≥ 0,7 também não comprova ausência de estabelecimentos não mapeados. Para uma escolha de modelo ML, compare as variáveis efetivamente disponíveis, sua atualidade e os valores faltantes, além desse inventário.

## 8. Comparações reproduzidas das migrações

### 8.1 Água Rasa, Itaquera e Moema — três atividades

Esta comparação demonstra que a mesma estrutura atende academias (`taxonomia=gym`), restaurantes (`basica=restaurant`) e serviços de beleza (`basica=personal_or_beauty_service`). A densidade corresponde a pontos mapeados por **10 mil residentes**.

| Distrito | Categoria | População | Renda V06004 (R$) | IPVS alta/muito alta (%) | Pontos | Confiança ≥ 0,7 | Por 10 mil hab. |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Água Rasa | gym | 85.788 | 6.566,57 | 0,00 | 43 | 29 | 5,01 |
| Itaquera | gym | 210.960 | 3.209,90 | 15,15 | 54 | 43 | 2,56 |
| Moema | gym | 81.899 | 16.312,52 | 0,00 | 124 | 75 | 15,14 |
| Água Rasa | personal_or_beauty_service | 85.788 | 6.566,57 | 0,00 | 290 | 152 | 33,80 |
| Itaquera | personal_or_beauty_service | 210.960 | 3.209,90 | 15,15 | 625 | 332 | 29,63 |
| Moema | personal_or_beauty_service | 81.899 | 16.312,52 | 0,00 | 586 | 336 | 71,55 |
| Água Rasa | restaurant | 85.788 | 6.566,57 | 0,00 | 246 | 120 | 28,68 |
| Itaquera | restaurant | 210.960 | 3.209,90 | 15,15 | 380 | 174 | 18,01 |
| Moema | restaurant | 81.899 | 16.312,52 | 0,00 | 699 | 401 | 85,35 |

### 8.2 Restaurantes — menor densidade, mínimo de 30 mil residentes

**Razão versus município:** densidade distrital dividida pela densidade municipal da mesma categoria; 0,40 significa 40% da oferta mapeada por residente na referência municipal, e não probabilidade de sucesso ou lucro.

| Distrito | População | Restaurantes | Por 10 mil | Média municipal | Razão |
| --- | --- | --- | --- | --- | --- |
| Anhanguera | 75.360 | 74 | 9,82 | 26,31 | 0,373 |
| Iguatemi | 149.700 | 149 | 9,95 | 26,31 | 0,378 |
| São Rafael | 148.145 | 148 | 9,99 | 26,31 | 0,380 |
| José Bonifácio | 128.243 | 130 | 10,14 | 26,31 | 0,385 |
| Pedreira | 163.586 | 168 | 10,27 | 26,31 | 0,390 |
| Raposo Tavares | 117.738 | 127 | 10,79 | 26,31 | 0,410 |
| Parelheiros | 153.687 | 166 | 10,80 | 26,31 | 0,411 |
| Sapopemba | 266.715 | 290 | 10,87 | 26,31 | 0,413 |
| Cidade Tiradentes | 194.177 | 213 | 10,97 | 26,31 | 0,417 |
| Guaianases | 109.316 | 123 | 11,25 | 26,31 | 0,428 |
| Lajeado | 164.391 | 185 | 11,25 | 26,31 | 0,428 |
| Itaim Paulista | 205.295 | 232 | 11,30 | 26,31 | 0,430 |
| Grajaú | 384.873 | 442 | 11,48 | 26,31 | 0,437 |
| Jaraguá | 211.617 | 245 | 11,58 | 26,31 | 0,440 |
| Brasilândia | 243.273 | 282 | 11,59 | 26,31 | 0,441 |

### 8.3 Academias — apenas confiança ≥ 0,7

| Distrito | População | Academias ≥ 0,7 | Por 10 mil | Razão |
| --- | --- | --- | --- | --- |
| José Bonifácio | 128.243 | 7 | 0,55 | 0,249 |
| Cidade Tiradentes | 194.177 | 14 | 0,72 | 0,329 |
| São Rafael | 148.145 | 12 | 0,81 | 0,370 |
| Pedreira | 163.586 | 15 | 0,92 | 0,419 |
| Sapopemba | 266.715 | 27 | 1,01 | 0,463 |
| Jaçanã | 87.329 | 9 | 1,03 | 0,471 |
| Brasilândia | 243.273 | 26 | 1,07 | 0,488 |
| Belém | 55.785 | 6 | 1,08 | 0,492 |
| Jardim Ângela | 311.432 | 34 | 1,09 | 0,499 |
| Jaraguá | 211.617 | 24 | 1,13 | 0,518 |

### 8.4 Beleza e estética — oferta, renda e vulnerabilidade

| Distrito | População | Renda V06004 (R$) | IPVS alta/muito alta (%) | Pontos | Confiança ≥ 0,7 | Por 10 mil | Razão |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Anhanguera | 75.360 | 2.901,23 | 32,98 | 121 | 69 | 16,06 | 0,517 |
| Parelheiros | 153.687 | 2.000,13 | 59,30 | 253 | 121 | 16,46 | 0,531 |
| Vila Andrade | 168.669 | 8.818,30 | 40,78 | 284 | 145 | 16,84 | 0,543 |
| Pedreira | 163.586 | 2.142,64 | 56,87 | 281 | 121 | 17,18 | 0,554 |
| Jardim Ângela | 311.432 | 1.991,30 | 70,14 | 537 | 251 | 17,24 | 0,556 |
| Grajaú | 384.873 | 2.063,13 | 60,91 | 683 | 278 | 17,75 | 0,572 |
| Perus | 87.716 | 2.483,88 | 44,59 | 159 | 84 | 18,13 | 0,584 |
| Cidade Tiradentes | 194.177 | 2.061,84 | 52,21 | 361 | 137 | 18,59 | 0,599 |
| Raposo Tavares | 117.738 | 3.596,37 | 25,06 | 221 | 101 | 18,77 | 0,605 |
| Iguatemi | 149.700 | 2.025,76 | 53,31 | 286 | 123 | 19,10 | 0,616 |

Essas tabelas são **evidências de validação funcional**, não análises causais ou recomendações finais. Os EDAs posteriores investigarão distribuições, cobertura, vieses e relações entre variáveis.

## 9. Distribuição dos grupos IPVS

| Grupo | Distritos | Pessoas | Domicílios |
| --- | --- | --- | --- |
| Alta Vulnerabilidade | 96 | 1.085.667 | 381.445 |
| Baixa Vulnerabilidade | 96 | 1.308.816 | 510.069 |
| Baixíssima Vulnerabilidade | 96 | 1.874.333 | 808.101 |
| Média Vulnerabilidade | 96 | 717.837 | 254.498 |
| Muito Alta Vulnerabilidade | 96 | 1.703.098 | 582.319 |
| Muito Baixa Vulnerabilidade | 96 | 4.651.411 | 1.752.049 |

A base IPVS cobre 11.341.162 pessoas classificadas, enquanto os setores censitários integram 11.451.999 moradores. Os denominadores não são intercambiáveis.

## 10. ObservaSampa — séries históricas selecionadas

| Código | Indicador | Ano mais recente disponível |
| --- | --- | --- |
| 773 | Estabelecimentos formais — total | 2.021 |
| 776 | Estabelecimentos formais — comércio | 2.021 |
| 781 | Empregos formais — comércio | 2.021 |
| 782 | Empregos formais — total | 2.021 |

Foram selecionadas **quatro séries de contagem**, com 16 períodos por série e 96 distritos por período, perfazendo 6.144 registros. O snapshot `distritos_eda_ml.parquet` recebe o último ano efetivamente disponível de cada série, acompanhado por `ano_*` para explicitar a referência temporal.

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
| `data/exports/etl_v1/distritos_eda_ml.parquet` | Perfil distrital e quatro indicadores econômicos | 96 |
| `data/exports/etl_v1/oferta_categorias.parquet` | Oferta por categoria × distrito | 148.704 |
| `data/exports/etl_v1/observasampa_economia_historico.parquet` | Séries econômicas | 6.144 |
| `data/exports/etl_v1/cobertura_fontes_distritos.parquet` | Cobertura e qualidade observável por distrito | 96 |
| `data/exports/etl_v1/cobertura_fontes_distritos.csv` | Mesma cobertura, em CSV para inspeção | 96 |
| `data/exports/etl_v1/rankings_fontes_distritos.parquet` | Rankings IBGE, IPVS, ObservaSampa e Overture + índice exploratório | 96 |
| `data/exports/etl_v1/rankings_fontes_distritos.csv` | Mesmos rankings em CSV para compartilhar | 96 |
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
