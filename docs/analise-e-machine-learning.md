# APOKET | Análise Exploratória e Machine Learning

**Projeto:** FIAP Global Solution 2026.2 | CitizenTech  
**Área:** Análise de Dados, Estatística e Machine Learning

---

## 1. Visão geral

Apresentar a abordagem analítica utilizada pelo APOKET para transformar os dados territoriais, demográficos, socioeconômicos e comerciais em informações que auxiliem a compreensão dos diferentes perfis dos distritos de São Paulo.

Explicar como a análise exploratória orienta a seleção das variáveis, a identificação de padrões, a construção dos modelos e a interpretação dos resultados.

## 2. Objetivos analíticos

Documentar:

- Quais perguntas a análise pretende responder.
- Quais características territoriais são investigadas.
- Como os dados apoiam a identificação de diferentes perfis distritais.
- Como a oferta comercial é analisada em relação à população e ao contexto socioeconômico.
- Como os resultados são utilizados para apoiar a identificação de regiões que merecem investigação comercial.

Diferenciar análise descritiva, agrupamento de perfis e avaliação exploratória de oportunidades.

## 3. Fontes e conjuntos analíticos

Apresentar as fontes utilizadas e suas contribuições:

- IBGE: população, domicílios, características demográficas e rendimento.
- IPVS: distribuição dos grupos de vulnerabilidade social.
- ObservaSampa: indicadores históricos econômicos e territoriais.
- Overture Maps: estabelecimentos, categorias, taxonomias e atributos de confiança.
- OpenStreetMap: referência geográfica complementar, quando utilizada.

Informar os arquivos efetivamente utilizados, granularidade, quantidade de registros, período de referência e variáveis selecionadas.

Indicar como os dados foram integrados na unidade de análise distrital.

## 4. Análise Exploratória de Dados (EDA)

Documentar os procedimentos realizados antes da modelagem:

- Estatísticas descritivas.
- Distribuição das variáveis.
- Média, mediana, desvio-padrão, quartis e amplitude.
- Análise de valores ausentes.
- Identificação de distribuições assimétricas.
- Correlações entre variáveis.
- Comparações territoriais.
- Análise temporal dos indicadores disponíveis.
- Distribuição espacial dos indicadores.

Apresentar gráficos, tabelas, mapas e interpretações dos padrões efetivamente observados.

Cada visualização deverá possuir título, unidade de medida, fonte e uma breve interpretação.

## 5. Preparação e engenharia de variáveis

Explicar como a matriz analítica foi construída.

Documentar:

- Unidade de análise e identificadores territoriais.
- Seleção das variáveis.
- Tratamento de valores ausentes.
- Normalização e padronização.
- Transformações logarítmicas, quando aplicadas.
- Tratamento de variáveis assimétricas.
- Agregações por distrito.
- Construção de indicadores derivados.
- Critérios de inclusão e exclusão de atributos.

Organizar as variáveis por dimensão:

1. Contexto demográfico.
2. Perfil socioeconômico.
3. Vulnerabilidade social.
4. Histórico econômico.
5. Oferta comercial.

Apresentar uma tabela com nome da variável, descrição, fonte, unidade e transformação aplicada.

## 6. Modelos de Machine Learning

Para cada modelo implementado, apresentar:

- Objetivo.
- Justificativa da escolha.
- Algoritmo utilizado.
- Variáveis de entrada.
- Hiperparâmetros.
- Configurações experimentais.
- Bibliotecas e versões.
- Procedimento de treinamento.
- Arquivos produzidos.

Diferenciar modelos de agrupamento, classificação, regressão e outras técnicas, conforme efetivamente utilizadas.

### 6.1. Agrupamento territorial

Quando utilizado K-Means ou outro algoritmo de clustering, documentar:

- Critério de seleção do número de grupos.
- Métrica Silhouette.
- Avaliação de estabilidade.
- Sementes aleatórias.
- Comparação entre configurações.
- Perfil estatístico de cada grupo.
- Interpretação territorial dos agrupamentos.

### 6.2. Indicadores e score de oportunidade

Explicar os componentes utilizados na construção dos indicadores exploratórios de oportunidade.

Diferenciar:

- Necessidade social.
- Potencial demográfico.
- Oferta comercial.
- Disponibilidade e qualidade observável das fontes.

Apresentar fórmulas, pesos, normalizações e critérios de ordenação, quando aplicáveis.

## 7. Avaliação dos experimentos

Apresentar métricas e resultados de cada experimento.

Conforme o modelo, considerar:

- Silhouette Score.
- Índice de Calinski-Harabasz.
- Davies-Bouldin.
- Adjusted Rand Index.
- Estabilidade entre execuções.
- Sensibilidade aos hiperparâmetros.
- Comparação entre conjuntos de variáveis.

Explicar o significado de cada métrica e como ela influencia a interpretação dos resultados.

Não apresentar métricas isoladas sem contexto.

## 8. Resultados e interpretação

Apresentar:

- Quantidade de grupos encontrados.
- Características de cada grupo.
- Distritos representativos.
- Distribuições e padrões identificados.
- Comparações entre perfis territoriais.
- Rankings e indicadores produzidos.
- Mapas e visualizações.
- Principais conclusões derivadas dos experimentos.

Relacionar os resultados às perguntas analíticas estabelecidas no início do documento.

## 9. Reprodutibilidade e artefatos

Informar:

- Scripts e notebooks utilizados.
- Estrutura dos diretórios.
- Bibliotecas e versões.
- Configurações dos experimentos.
- Sementes aleatórias.
- Arquivos Parquet e CSV gerados.
- Metadados e parâmetros dos modelos.

Identificar os artefatos que podem ser utilizados diretamente pela aplicação e pelo agente Lupa.

## 10. Limitações metodológicas e interpretação

Explicar os limites estatísticos e analíticos dos resultados, a cobertura das fontes, a granularidade territorial e a ausência de variáveis-alvo que comprovem sucesso comercial.

Diferenciar associação estatística, padrão observado e relação causal.

Os agrupamentos não devem ser interpretados como classificações definitivas de distritos bons ou ruins para negócios.

## 11. Referências técnicas

Incluir artigos científicos, documentação oficial das bibliotecas, publicações metodológicas e referências utilizadas na construção dos experimentos.

---

**Diretrizes editoriais**

- Utilizar linguagem técnica, objetiva e fundamentada.
- Apresentar resultados quantitativos acompanhados de interpretação.
- Incluir gráficos e mapas produzidos a partir dos dados reais.
- Identificar fonte, período, unidade e metodologia de cada indicador.
- Explicar as escolhas metodológicas em vez de apenas listar algoritmos.
- Apresentar somente experimentos efetivamente executados e resultados reproduzíveis.

<!-- APOKET_V2_INICIO -->
## 12. Análise Exploratória e Machine Learning — Versão 2

**Versão operacional vigente:** APOKET EDA e ML v2.

Os resultados da v1 foram preservados somente para
comparação histórica. Os notebooks atuais e o
recomendador utilizam a implementação v2.

### 12.1. Objetivo

Investigar diferenças territoriais entre os
96 distritos de São Paulo, avaliar a influência
das fontes sobre o clustering e oferecer
diagnósticos comerciais transparentes.

### 12.2. Fontes e unidade de análise

Fontes: IBGE, IPVS, ObservaSampa e Overture Maps.

Unidade do clustering: distrito administrativo.

Os resultados espaciais utilizam os pontos
georreferenciados do Overture no PostGIS.

Referências temporais:
- Indicadores demográficos: Censo 2022.
- Economia formal selecionada: até 2021.
- Overture: snapshot utilizado pelo ETL.

### 12.3. Integridade e EDA

- Distritos preservados: 96.
- Linhas de oferta: 148704.
- Histórico econômico: 6144.
- Pontos Overture por nível: 483250.
- Sinalizações IQR: 35.
- Distritos com sinalizações: 21.

As sinalizações IQR foram utilizadas para
investigação, sem exclusão automática.

Os totais dos níveis básico e taxonômico
não foram somados, pois classificam os
mesmos pontos comerciais.

### 12.4. Engenharia de variáveis

Foram avaliados indicadores de população,
renda, vulnerabilidade, empregos formais
e oferta comercial.

As variáveis comerciais foram comparadas
em três cenários:

- D_bruto: contagem relativa original.
- D_log: log1p da oferta relativa.
- D_confianca: oferta de confiança alta.

As transformações são investigadas para
reduzir a influência de distribuições
fortemente assimétricas, sem excluir distritos.

A padronização é realizada para o clustering
porque algoritmos de distância são sensíveis
às escalas das variáveis.

### 12.5. Experimentos de Machine Learning

Algoritmos avaliados:
K-Means, agrupamento aglomerativo e HDBSCAN.

Os experimentos A, B e C foram comparados
com os cenários D de oferta comercial.

Métricas:
Silhouette, Davies–Bouldin,
Calinski–Harabasz, estabilidade ARI,
tamanho dos grupos e percentual de ruído.

### 12.6. Modelo candidato selecionado

- Experimento: C.
- Algoritmo: KMeans.
- Parâmetro: 2.
- Silhouette: 0.3837.
- Estabilidade ARI: 0.9667.
- Davies–Bouldin: 1.0165.
- Calinski–Harabasz: 76.1778.
- Menor grupo: 45 distritos.
- Maior grupo: 53.12%.
- Ruído: 0.00%.
- Status: `candidato_pendente_revisao_humana`.

A seleção incorpora restrições de equilíbrio
e estabilidade. A Silhouette isolada
não determina o modelo vencedor.

A configuração selecionada é um candidato
para interpretação humana, e não um modelo
supervisionado de sucesso comercial.

### 12.7. Recomendação comercial distrital

A triagem por categoria utiliza:

- Lacuna relativa de oferta: 56,25%.
- População relativa: 43,75%.

A dimensão original de competitividade local
não é preenchida com estimativas distritais
quando não existem medições espaciais.

A oferta da categoria é expressa em pontos
mapeados por 10 mil habitantes.

O índice calculado é uma prioridade de
investigação, não probabilidade de lucro.

### 12.8. Competitividade espacial

A consulta PostGIS permite examinar pontos
Overture a 500 m, 1 km e 2 km de uma coordenada.

O resultado inclui contagens, confiança alta
e distância geodésica ao ponto mais próximo
encontrado dentro do limite consultado.

As distâncias não representam percursos
por ruas ou tempos de deslocamento.

### 12.9. Limitações

- Overture não garante cobertura comercial exaustiva.
- IPVS possui denominador próprio de população classificada.
- Fontes de anos diferentes não formam uma observação
  contemporânea de 2026.
- A renda considerada não é renda per capita.
- Não existem rótulos comprovados de sucesso empresarial.
- O clustering não mede demanda ou rentabilidade.
- A ausência de pontos não comprova ausência de negócios.

### 12.10. Reprodutibilidade

**EDA integrada:**
`notebooks/04_eda_integrado.ipynb`

**ML territorial:**
`notebooks/05_ml_clusterizacao.ipynb`

**Código:**
`src/citizentech/ml/apoket_entrega_v2.py`

**Relatórios:**
`reports/ml_v2/`

**Artefatos:**
`models/apoket_v2/`

**Testes:**
`tests/test_apoket_entrega_v2.py`

O treinamento não é executado automaticamente
pelos notebooks de análise.

## 13. Validação territorial e espacial — APOKET ML v2

### 13.1. Objetivo

Esta etapa teve como objetivo validar os resultados do agrupamento territorial produzido pelo Machine Learning v2, investigar individualmente os distritos pertencentes a cada cluster e avaliar o comportamento das consultas espaciais comerciais realizadas com Overture Maps e PostGIS.

As análises procuram responder:

1. Os agrupamentos formados possuem características estatísticas interpretáveis?
2. Quais distritos são mais representativos de cada grupo?
3. Os agrupamentos possuem heterogeneidade interna?
4. Os resultados podem ser representados geograficamente sem perda de distritos?
5. A quantidade de estabelecimentos mapeados varia coerentemente com o aumento do raio de consulta?
6. A oferta comercial observada é diferente entre pontos de territórios distintos?

A investigação não constitui previsão de sucesso econômico e não substitui estudos de mercado.

### 13.2. Integração e integridade territorial

Foram integrados os resultados do modelo `apoket_ml_v2` aos atributos dos 96 distritos administrativos do município de São Paulo.

A junção utilizou `cd_dist`, preservando a unicidade dos registros e evitando duplicações de colunas.

**Resultados da auditoria:**

| Verificação | Resultado |
|---|---|
| Distritos esperados | 96 |
| Distritos integrados | 96 |
| Atributos utilizados | 4 |
| GeoPackage original | 1.160 registros |
| Distritos municipais selecionados | 96 |
| Sistema de coordenadas de saída | EPSG:4326 |
| Perda de distritos na integração | Nenhuma |

O conjunto espacial foi selecionado pelos códigos distritais oficiais. Os mapas foram produzidos utilizando os polígonos da malha distrital.

Os atributos do clustering são `log_pop`, `log_renda`, `ipvs_alto_pct` e `participacao_empregos_comercio`.

Essa combinação corresponde ao experimento C selecionado na versão 2.

### 13.3. Modelo territorial selecionado

O modelo candidato da versão 2 é o K-Means, com dois agrupamentos.

| Indicador | Resultado |
|---|---:|
| Algoritmo | K-Means |
| Experimento | C |
| Número de grupos | 2 |
| Silhouette Score | 0,3837 |
| Estabilidade ARI | 0,9667 |
| Cluster 0 | 45 distritos |
| Cluster 1 | 51 distritos |

A seleção considerou estabilidade, distribuição dos grupos, tamanho mínimo e interpretabilidade, além das métricas tradicionais de clustering.

O modelo anterior, que agrupava 93 distritos em um grupo e apenas três em outro, não foi mantido como candidato principal.

A configuração v2 é estatisticamente mais equilibrada, mas permanece sujeita a revisão metodológica e humana.

### 13.4. Perfil socioeconômico dos clusters

As medianas ajudam a caracterizar cada agrupamento:

| Característica | Cluster 0 | Cluster 1 |
|---|---:|---:|
| Quantidade de distritos | 45 | 51 |
| Rendimento médio de referência — mediana distrital | R$ 2.819,71 | R$ 6.566,57 |
| IPVS alto/muito alto — mediana distrital | 28,56% | 2,30% |
| Pontos Overture por 10 mil moradores — mediana | 210,88 | 665,14 |

O **cluster 0** apresenta, em termos de mediana, menor renda, maior vulnerabilidade social e menor intensidade comercial mapeada.

O **cluster 1** apresenta, em termos de mediana, maior renda, menor vulnerabilidade social e maior intensidade comercial mapeada.

Essas diferenças são descritivas e não se aplicam necessariamente a todos os membros de cada grupo.

A oferta Overture não participou da formação dos grupos do experimento C; foi utilizada posteriormente para examinar características comerciais associadas aos perfis.

### 13.5. Distritos representativos

A representatividade foi avaliada pela distância dos atributos transformados ao centro estatístico do agrupamento.

Foram identificados como mais representativos:

**Cluster 0**

- Cachoeirinha — 0,0825
- Vila Jacuí — 0,1409
- Cidade Dutra — 0,1582
- Campo Limpo — 0,2893
- Raposo Tavares — 0,3087

**Cluster 1**

- Santa Cecília — 0,2122
- Belém — 0,2177
- Mooca — 0,2269
- Carrão — 0,2628
- Liberdade — 0,2640

Esses valores representam distâncias estatísticas no espaço das variáveis transformadas. Não são distâncias geográficas.

Um distrito próximo ao centro do cluster é um exemplo típico de seu perfil. Não é necessariamente um distrito mais adequado para um empreendimento.

### 13.6. Heterogeneidade dos agrupamentos

A avaliação individual identificou distritos relativamente distantes dos centros de seus agrupamentos.

Exemplos:

- Jardim Ângela — cluster 0, distância 1,0509.
- Pari — cluster 1, distância 1,4549.
- Marsilac — cluster 1, distância 1,6176.

Esses casos mostram que os agrupamentos apresentam diversidade interna mesmo após a seleção de um modelo mais equilibrado.

A presença de Marsilac no mesmo grupo de distritos como Mooca e Santa Cecília reforça a necessidade de interpretar as combinações dos quatro atributos, em vez de atribuir rótulos socioeconômicos absolutos.

O modelo sintetiza semelhanças estatísticas, não equivalência territorial completa.

### 13.7. Representação cartográfica

A distribuição dos clusters foi representada na malha oficial de distritos.

Arquivos produzidos:

- `reports/ml_v2/mapa_clusters_v2.png`
- `reports/ml_v2/mapa_cluster_0.png`
- `reports/ml_v2/mapa_cluster_1.png`

Os mapas permitem visualizar a localização dos membros de cada agrupamento e investigar possíveis padrões de distribuição geográfica.

O experimento C não utilizou latitude, longitude ou adjacência entre distritos como variáveis de treinamento.

Portanto, qualquer concentração espacial observada posteriormente é um resultado descritivo e não um critério espacial imposto ao algoritmo.

### 13.8. Validação do diagnóstico comercial espacial

Foram realizados quatro testes combinando dois locais e duas categorias Overture:

- Sé — academias.
- Sé — restaurantes.
- Cidade Tiradentes — academias.
- Cidade Tiradentes — restaurantes.

Foram consultados raios geodésicos acumulados de 500, 1.000 e 2.000 metros.

A Sé utilizou a coordenada de teste anteriormente verificada no PostGIS.

Cidade Tiradentes utilizou um ponto interno representativo, calculado a partir da geometria oficial do distrito.

O ponto representativo não corresponde necessariamente a um imóvel comercial ou ao centro de circulação econômica da região.

### 13.9. Resultados das consultas espaciais

| Local | Categoria | 500 m | 1 km | 2 km |
|---|---|---:|---:|---:|
| Sé | Academias | 14 | 25 | 108 |
| Sé | Restaurantes | 219 | 666 | 1.820 |
| Cidade Tiradentes | Academias | 0 | 3 | 16 |
| Cidade Tiradentes | Restaurantes | 17 | 70 | 176 |

Os testes confirmaram que as contagens acumuladas foram não decrescentes com o aumento dos raios.

Os resultados também respeitaram a restrição de que a quantidade de pontos de confiança alta não supera a quantidade total de pontos identificados no mesmo raio.

A existência de zero academias mapeadas em 500 metros do ponto de Cidade Tiradentes não prova ausência de academias reais nesse entorno.

### 13.10. Interpretação da competitividade local

No raio de 1 km:

- Sé: 25 academias mapeadas.
- Cidade Tiradentes: 3 academias mapeadas.
- Sé: 666 restaurantes mapeados.
- Cidade Tiradentes: 70 restaurantes mapeados.

Os pontos selecionados apresentam diferenças expressivas na concentração de oferta cadastrada nas categorias analisadas.

Essas diferenças são relevantes para caracterizar o ambiente competitivo mapeado ao redor dos pontos.

Entretanto, a quantidade de estabelecimentos não mede diretamente demanda, preferência de consumidores, faturamento, qualidade do serviço, acessibilidade ou capacidade de sustentação de novos negócios.

Assim, menor concorrência mapeada pode justificar investigação adicional, mas não demonstra automaticamente oportunidade econômica.

### 13.11. Distinção entre diagnóstico distrital e local

O APOKET utiliza duas escalas complementares.

**Escala distrital**

Inclui população total do distrito, indicadores socioeconômicos e oferta comercial normalizada por habitante.

É apropriada para comparar perfis e realizar triagens preliminares.

**Escala local**

Inclui contagens e distâncias dos pontos comerciais mapeados dentro de raios ao redor de coordenadas geográficas.

É apropriada para investigar o contexto comercial próximo a um local específico.

A população do distrito não foi apresentada como população residente nos raios de 500 m, 1 km ou 2 km.

Uma estimativa de população nesses raios dependerá de uma metodologia espacial adicional baseada em unidades censitárias e sua distribuição no território.

### 13.12. Arquivos produzidos

**Validação dos clusters:**

- `reports/ml_v2/lista_clusters_v2.csv`
- `reports/ml_v2/perfis_clusters_detalhados.csv`
- `reports/ml_v2/RELATORIO_VALIDACAO_TERRITORIAL.md`
- `reports/ml_v2/mapa_clusters_v2.png`
- `reports/ml_v2/mapa_cluster_0.png`
- `reports/ml_v2/mapa_cluster_1.png`

**Validação espacial:**

- `reports/ml_v2/validacao_espacial_v2.csv`
- `reports/ml_v2/diagnosticos_espaciais_v2.json`

**Código responsável:**

`src/citizentech/ml/validar_territorio_v2.py`

Os arquivos são produzidos independentemente do frontend e do agente, podendo ser lidos diretamente por outros componentes do projeto.

### 13.13. Limitações metodológicas

A validação apresenta as seguintes limitações:

1. As fontes possuem referências temporais diferentes.
2. O Overture pode não incluir todos os estabelecimentos existentes.
3. A confiança dos registros não garante funcionamento atual.
4. As distâncias calculadas são geodésicas e não representam percursos viários.
5. Os pontos espaciais utilizados são exemplos de teste, não locais selecionados mediante avaliação imobiliária.
6. A análise comparou dois pontos e duas categorias; não representa uma validação comercial abrangente de todos os distritos.
7. A estabilidade dos clusters foi examinada pelo protocolo de perturbação implementado, não por validação supervisionada.
8. Nenhum modelo prevê demanda comprovada, lucro ou sucesso comercial.

### 13.14. Conclusão

A etapa de validação territorial confirmou a integridade da integração dos 96 distritos, a produção dos mapas por cluster e a execução consistente das consultas espaciais para as quatro combinações analisadas.

O modelo K-Means do experimento C produziu dois perfis territoriais mais equilibrados que a configuração inicial e demonstrou alta estabilidade no protocolo utilizado.

A investigação individual mostrou que os clusters possuem características socioeconômicas distintas, embora também apresentem heterogeneidade interna.

A análise espacial demonstrou que o APOKET consegue diferenciar a oferta comercial distrital do contexto de estabelecimentos mapeados no entorno de um ponto.

A solução, portanto, apresenta uma base analítica funcional para apoiar a identificação de regiões que merecem investigação comercial, mantendo separadas as evidências disponíveis das hipóteses sobre viabilidade de novos negócios.

**Situação:** validação técnica concluída para os cenários executados. Homologação científica e comercial ampla ainda depende de análises adicionais e confirmação da qualidade dos dados em campo.

## 14. Validação operacional final

### 14.1. Ambiente e versão utilizada

A validação do módulo de Análise Exploratória de Dados e Machine Learning v2 foi realizada em ambiente Debian, utilizando Python 3.11.2 e scikit-learn 1.9.1.

O código foi executado a partir da branch `main`, sincronizada com `origin/main`, no commit `7a38c18`.

O módulo principal utilizado foi `src/citizentech/ml/apoket_ml_v2.py`.

### 14.2. Integridade e reprodutibilidade dos dados

Foram verificados quatro conjuntos analíticos exportados pelo ETL:

| Conjunto | Registros |
|---|---:|
| `distritos_eda_ml.parquet` | 96 |
| `oferta_categorias.parquet` | 148.704 |
| `observasampa_economia_historico.parquet` | 6.144 |
| `cobertura_fontes_distritos.parquet` | 96 |

A auditoria confirmou a integridade dos 96 códigos distritais, a compatibilidade dos hashes SHA-256 com os metadados do treinamento e a reprodução das 35 sinalizações IQR em 21 distritos.

Essas evidências demonstram consistência da execução com o snapshot analisado. Comparações entre máquinas dependem da utilização das mesmas versões dos arquivos de origem.

### 14.3. Treinamento e avaliação

Foram registrados 102 experimentos, contemplando diferentes conjuntos de atributos e configurações dos algoritmos K-Means, agrupamento aglomerativo e HDBSCAN.

O modelo candidato selecionado permaneceu o experimento C, com K-Means e dois clusters, apresentando os seguintes resultados:

| Métrica | Resultado |
|---|---:|
| Silhouette Score | 0,383669 |
| Estabilidade ARI | 0,966665 |
| Davies–Bouldin | 1,016498 |
| Calinski–Harabasz | 76,177781 |
| Distritos no cluster 0 | 45 |
| Distritos no cluster 1 | 51 |
| Ruído | 0% |

A seleção considerou a separação, a estabilidade, o equilíbrio dos agrupamentos e sua interpretabilidade. A configuração permanece identificada como `candidato_pendente_revisao_humana`.

### 14.4. Validação do recomendador

A função `apoket_ml_v2.recomendar()` foi executada diretamente em Python, utilizando dados reais do projeto.

Os testes confirmaram que a função aceita os parâmetros de nível, categoria, distrito e controle de gravação, e retorna um dicionário compatível com serialização JSON.

Os scores de triagem para os 96 distritos foram recalculados e comparados com os valores retornados pelo recomendador, respeitando tolerâncias de arredondamento.

A fórmula utilizada é:

**Score = 100 × (0,5625 × lacuna relativa + 0,4375 × população relativa)**

A ausência de dados de competitividade local por endereço exige a utilização apenas dos dois componentes distritais observados. O resultado não constitui previsão de faturamento, lucratividade ou sucesso empresarial.

### 14.5. Três exemplos reais de recomendação

Foram produzidas recomendações para a categoria `gym`, no nível `taxonomia`, considerando três distritos de São Paulo.

| Indicador | Cidade Tiradentes | Itaquera | Moema |
|---|---:|---:|---:|
| População — Censo 2022 | 194.177 | 210.960 | 81.899 |
| Academias mapeadas | 19 | 54 | 124 |
| Registros de confiança alta | 14 | 43 | 75 |
| Oferta por 10 mil habitantes | 0,9785 | 2,5597 | 15,1406 |
| Lacuna relativa | 0,6880 | 0,1837 | 0,0000 |
| Score de triagem | 76,067 | 49,069 | 14,128 |
| Cluster ML v2 | 0 | 0 | 1 |

A referência municipal da categoria foi de 3,1357 academias mapeadas por 10 mil habitantes.

Cidade Tiradentes apresentou a maior lacuna relativa entre os três exemplos, indicando menor disponibilidade comercial registrada por habitante. Itaquera apresentou uma posição intermediária na triagem. Moema apresentou oferta mapeada por habitante superior à referência municipal, não recebendo contribuição do componente de lacuna relativa.

Os resultados demonstram a capacidade do APOKET de distinguir situações comerciais entre distritos. Entretanto, não comprovam demanda reprimida nem a viabilidade econômica de abertura de estabelecimentos.

Os exemplos foram exportados em:

- `reports/ml_v2/exemplos_recomendacoes_3_distritos.json`
- `reports/ml_v2/exemplos_recomendacoes_3_distritos.csv`

### 14.6. Testes automatizados

Foi executado o arquivo `tests/test_apoket_entrega_v2.py`.

**Resultado:** cinco testes aprovados, um ignorado e nenhuma falha.

Os testes aprovados cobriram normalização de nomes distritais, integridade dos 96 distritos, rejeição de agrupamento excessivamente desequilibrado, consulta por nome e tratamento de categoria inválida.

O teste `test_competitividade_postgis` foi ignorado nessa execução. Portanto, a cobertura automatizada espacial não deve ser apresentada como integralmente aprovada nessa rodada.

### 14.7. Integração com a aplicação e o agente Lupa

O módulo disponibiliza a função `apoket_ml_v2.recomendar()` para consumo por componentes Python.

Foi identificada no backend a ferramenta `consultar_ml_territorial`, registrada em `backend/lupa_agent.py`, com chamada direta ao recomendador utilizando `salvar=False`.

A importação e o funcionamento isolado do recomendador foram validados. Também foram corrigidos erros de sintaxe em arquivos do backend, posteriormente aprovados pela compilação Python.

A execução completa do fluxo HTTP, agente Lupa, ferramenta de ML e frontend não foi homologada nesta rodada, pois depende do ambiente e das credenciais administradas pelo integrante responsável pelo agente.

Assim, **a interface do ML está validada e disponível; a homologação ponta a ponta da Lupa permanece sob responsabilidade da equipe de integração**.

### 14.8. Conclusão operacional

A validação confirmou que o módulo APOKET EDA e ML v2 apresenta resultados consistentes e reproduzíveis para o snapshot utilizado, com treinamento executável, artefatos íntegros, avaliação dos agrupamentos e recomendações distritais calculadas a partir de dados reais.

Os resultados estão disponíveis para análise, integração e apresentação, observadas as limitações metodológicas e as pendências específicas de homologação do sistema completo.
<!-- APOKET_V2_FIM -->
