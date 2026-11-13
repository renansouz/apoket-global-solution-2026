# Apoket — Relatório técnico de fechamento do ETL (v1)

**Gerado automaticamente:** 13/11/2026 19:43 UTC  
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

## 7. Comparações reproduzidas das migrações

### 7.1 Água Rasa, Itaquera e Moema — três atividades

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

### 7.2 Restaurantes — menor densidade, mínimo de 30 mil residentes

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

### 7.3 Academias — apenas confiança ≥ 0,7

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

### 7.4 Beleza e estética — oferta, renda e vulnerabilidade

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

## 8. Distribuição dos grupos IPVS

| Grupo | Distritos | Pessoas | Domicílios |
| --- | --- | --- | --- |
| Alta Vulnerabilidade | 96 | 1.085.667 | 381.445 |
| Baixa Vulnerabilidade | 96 | 1.308.816 | 510.069 |
| Baixíssima Vulnerabilidade | 96 | 1.874.333 | 808.101 |
| Média Vulnerabilidade | 96 | 717.837 | 254.498 |
| Muito Alta Vulnerabilidade | 96 | 1.703.098 | 582.319 |
| Muito Baixa Vulnerabilidade | 96 | 4.651.411 | 1.752.049 |

A base IPVS cobre 11.341.162 pessoas classificadas, enquanto os setores censitários integram 11.451.999 moradores. Os denominadores não são intercambiáveis.

## 9. ObservaSampa — séries históricas selecionadas

| Código | Indicador | Ano mais recente disponível |
| --- | --- | --- |
| 773 | Estabelecimentos formais — total | 2.021 |
| 776 | Estabelecimentos formais — comércio | 2.021 |
| 781 | Empregos formais — comércio | 2.021 |
| 782 | Empregos formais — total | 2.021 |

Foram selecionadas **quatro séries de contagem**, com 16 períodos por série e 96 distritos por período, perfazendo 6.144 registros. O snapshot `distritos_eda_ml.parquet` recebe o último ano efetivamente disponível de cada série, acompanhado por `ano_*` para explicitar a referência temporal.

## 10. Limitações metodológicas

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

## 11. Entregáveis para EDA e ML

| Arquivo | Conteúdo | Quantidade de linhas |
| --- | --- | --- |
| `data/exports/etl_v1/distritos_eda_ml.parquet` | Perfil distrital e quatro indicadores econômicos | 96 |
| `data/exports/etl_v1/oferta_categorias.parquet` | Oferta por categoria × distrito | 148.704 |
| `data/exports/etl_v1/observasampa_economia_historico.parquet` | Séries econômicas | 6.144 |
| `data/exports/etl_v1/manifesto.json` | Linhas, hashes SHA-256 e anos das séries | 1 |

**Como reproduzir**, a partir da raiz do repositório:

```bash
python -m py_compile src/citizentech/etl/fechar_etl.py
python -u src/citizentech/etl/fechar_etl.py
```

O processo consulta o PostgreSQL, valida os dados e atualiza os arquivos exportados; não recarrega tabelas `core`. Os hashes do manifesto permitem conferir a identidade exata dos snapshots.

## 12. Próximas fases

1. **EDA:** distribuições, séries temporais, mapas, correlações e análise da cobertura dos dados.
2. **Features para ML:** selecionar atributos, avaliar escalas, valores faltantes e diferenças temporais.
3. **Clustering:** identificar perfis de distritos e avaliar qualidade, estabilidade e interpretabilidade de agrupamentos.
4. **Aplicação Apoket:** selecionar local e atividade econômica, consultar concorrentes e apresentar evidências transparentes.
