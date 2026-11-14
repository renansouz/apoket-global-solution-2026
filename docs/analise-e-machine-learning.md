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
