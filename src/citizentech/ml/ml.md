# APOKET — Guia de EDA e Machine Learning v2

**Projeto:** FIAP Global Solution 2026.2 — CitizenTech  
**Versão operacional:** ML v2  
**Objetivo:** treinamento, análise territorial, diagnóstico comercial e testes reproduzíveis.

---

## 1. Visão geral

O módulo de inteligência territorial do APOKET possui três responsabilidades.

**EDA — Análise Exploratória de Dados:** verifica qualidade, distribuições, valores extremos, correlações e limitações dos dados.

**Machine Learning:** identifica grupos de distritos com características semelhantes, comparando diferentes algoritmos.

**Diagnóstico comercial:** compara a oferta de serviços por distrito e consulta estabelecimentos georreferenciados no entorno de um ponto.

Essas funcionalidades são complementares, mas não representam a mesma análise.

O clustering não prevê faturamento ou sucesso comercial. O recomendador calcula uma prioridade exploratória de investigação, com critérios transparentes.

---

## 2. Arquivos principais

### Código Python

| Arquivo | Finalidade |
|---|---|
| `apoket_ml.py` | Funções fundamentais e algoritmos do módulo |
| `apoket_entrega_v2.py` | Auditoria, treinamento v2, recomendação e consulta espacial |
| `validar_territorio_v2.py` | Análise individual dos clusters, mapas e testes territoriais |

Os arquivos devem ficar em:

`src/citizentech/ml/`

### Notebooks

| Arquivo | Finalidade |
|---|---|
| `00_eda_cobertura.ipynb` | Auditoria inicial das fontes |
| `01_eda_socioeconomico.ipynb` | População, renda e IPVS |
| `02_eda_oferta_comercial.ipynb` | Categorias e oferta Overture |
| `03_eda_historico_economico.ipynb` | Histórico ObservaSampa |
| `04_eda_integrado.ipynb` | Análise integrada atualizada v2 |
| `05_ml_clusterizacao.ipynb` | Avaliação dos resultados ML v2 |

Os notebooks 04 e 05 devem usar os artefatos da versão 2.

### Entradas

O diretório `data/exports/etl_v1/` deve conter:

- `distritos_eda_ml.parquet`;
- `oferta_categorias.parquet`;
- `observasampa_economia_historico.parquet`;
- `cobertura_fontes_distritos.parquet`.

Para os mapas de clusters também é necessário:

`data/raw/ibge/SP_distritos_CD2022.gpkg`

Para as consultas locais por raio é necessário o banco PostgreSQL/PostGIS carregado com o Overture.

---

## 3. Preparar o ambiente

Utilizar Python 3.11 e o ambiente virtual do projeto.

### Linux

Na raiz do repositório:

`source venv/bin/activate`

Se o ambiente utilizar `.venv`:

`source .venv/bin/activate`

Instalar as bibliotecas:

`python -m pip install pandas numpy pyarrow scipy scikit-learn joblib matplotlib geopandas pyogrio shapely pyproj pytest`

Verificar:

`python -m pip check`

### Windows

Não é necessário usar Bash.

Utilize PowerShell e execute:

`.\.venv\Scripts\python.exe -m pip install pandas numpy pyarrow scipy scikit-learn joblib matplotlib geopandas pyogrio shapely pyproj pytest`

Nos comandos seguintes, substituir `python` pelo executável do `.venv` caso o ambiente ainda não esteja ativado.

---

## 4. Ordem correta de execução

**Passo 1 — Verificar os dados e fazer o EDA**

`python -u src/citizentech/ml/apoket_entrega_v2.py auditar`

**Passo 2 — Treinar os modelos, quando necessário**

`python -u src/citizentech/ml/apoket_entrega_v2.py treinar`

**Passo 3 — Verificar a sintaxe do novo script de validação**

`python -m py_compile src/citizentech/ml/validar_territorio_v2.py`

**Passo 4 — Investigar os clusters e gerar os mapas**

`python -u src/citizentech/ml/validar_territorio_v2.py clusters`

**Passo 5 — Executar os testes espaciais**

`python -u src/citizentech/ml/validar_territorio_v2.py espacial`

**Passo 6 — Executar os testes automatizados existentes**

`python -m pytest tests/test_apoket_entrega_v2.py -v`

**Passo 7 — Abrir os notebooks 04 e 05**

No VS Code, selecionar o kernel Python e utilizar **Restart Kernel and Run All Cells**.

O notebook de análise não deve refazer o treinamento automaticamente.

### Importante sobre versões

A saída do notebook de ML deve identificar:

- Experimento: C;
- Algoritmo: K-Means;
- Parâmetro: 2;
- Silhouette: aproximadamente 0,3837;
- Estabilidade ARI: aproximadamente 0,9667;
- Distribuição: 45 e 51 distritos;
- Status: `candidato_pendente_revisao_humana`.

Se aparecer **experimento D, 93/3 distritos e relatório ML v1**, o notebook ainda está usando resultados antigos ou exibindo saídas salvas antes da atualização.

Não misturar modelos e relatórios de versões diferentes.

---

## 5. Como interpretar o EDA

### 5.1. Integridade

O conjunto analítico possui 96 distritos.

O EDA v2 confirmou ausência de valores ausentes nas sete variáveis numéricas avaliadas e ausência de variáveis constantes nesse conjunto.

### 5.2. Distribuições

População, renda e oferta comercial apresentam distribuições diferentes.

A oferta possui elevada assimetria. Alguns distritos com grande concentração de registros comerciais apresentam taxas muito superiores à mediana.

Essa característica é relevante porque algoritmos baseados em distância podem ser influenciados por extremos.

### 5.3. Valores atípicos

Foram registradas **35 sinalizações IQR em 21 distritos**.

Essas sinalizações não comprovam erros.

Elas identificam observações que merecem investigação antes da interpretação estatística.

Nenhum distrito foi excluído automaticamente.

### 5.4. Transformação logarítmica

A variável de oferta por 10 mil moradores apresentou assimetria aproximada de:

- **2,263** na escala original;
- **0,576** após `log1p`.

O objetivo da transformação é diminuir a influência relativa de valores elevados no espaço de atributos.

O logaritmo não altera os dados originais do ETL.

### 5.5. Correlações

A análise utilizou o coeficiente de Spearman.

Resultados relevantes:

| Variáveis | Correlação |
|---|---:|
| Renda × oferta mapeada | +0,868 |
| IPVS alto × oferta mapeada | −0,852 |
| Renda × IPVS alto | −0,829 |
| Oferta total × oferta de confiança alta | +0,998 |

A correlação não demonstra causalidade.

A relação quase perfeita entre oferta total e oferta de confiança alta justifica tratá-las como cenários alternativos, evitando duplicar informações semelhantes em um mesmo treinamento.

---

## 6. Como o Machine Learning funciona

A unidade de análise é o distrito administrativo.

O projeto utiliza aprendizado não supervisionado porque não dispõe de um resultado comprovado de sucesso comercial para servir como variável-alvo.

### Experimentos

| Experimento | Dados |
|---|---|
| A | População e renda |
| B | A + IPVS |
| C | B + estrutura econômica formal |
| D_bruto | C + oferta comercial original |
| D_log | C + oferta comercial transformada |
| D_confianca | C + oferta de confiança alta transformada |

São avaliados K-Means, agrupamento aglomerativo e HDBSCAN, conforme disponibilidade da biblioteca.

### Métricas

**Silhouette:** avalia separação relativa entre grupos. Valores maiores geralmente indicam maior separação no espaço utilizado.

**Davies–Bouldin:** mede dispersão relativa e separação. Valores menores são geralmente preferíveis.

**Calinski–Harabasz:** avalia a relação entre dispersão entre grupos e dentro dos grupos.

**Adjusted Rand Index:** compara partições e ajuda a estimar estabilidade sob pequenas perturbações.

**Tamanho dos grupos:** evita aprovar automaticamente soluções que apenas isolam poucos distritos extremos.

Nenhuma métrica isolada confirma utilidade comercial.

---

## 7. Resultado atual do ML v2

O candidato selecionado é:

**K-Means, experimento C, dois clusters.**

Resultados observados:

| Métrica | Resultado |
|---|---:|
| Silhouette | 0,3837 |
| Estabilidade ARI | 0,9667 |
| Distritos | 96 |
| Distribuição dos grupos | 45 / 51 |

A solução é mais equilibrada que a configuração antiga do experimento D, que separava 93 distritos de outros três.

A escolha do experimento C não significa que o Overture foi descartado do APOKET.

Ele continua sendo utilizado para análise comercial e consulta de concorrentes.

**O experimento C não utiliza Overture no treinamento dos clusters.**

### Interpretação dos grupos

As medianas indicam diferentes perfis socioeconômicos entre os grupos.

A renda mediana do responsável, a vulnerabilidade e a população ajudam a caracterizar esses perfis.

A oferta comercial Overture pode ser comparada posteriormente entre os clusters como variável externa de interpretação.

Não classificar os grupos como territórios bons ou ruins.

---

## 8. Investigação individual dos clusters

Comando:

`python -u src/citizentech/ml/validar_territorio_v2.py clusters`

Essa análise produz:

- Lista completa dos distritos de cada grupo.
- Perfil estatístico por cluster.
- Identificação de distritos mais próximos do centro de cada grupo.
- Mapa geral dos clusters.
- Mapas individuais dos agrupamentos.
- Relatório territorial em Markdown.

### Por que investigar cada distrito?

Medianas resumem grupos, mas podem esconder diferenças internas relevantes.

A lista detalhada permite identificar distritos típicos e casos que apresentam características diferentes do centro do próprio grupo.

### O que significa distrito representativo?

É um distrito com atributos próximos ao centro estatístico do cluster.

**Não significa melhor distrito para investimento.**

### Para que serve o mapa?

O mapa ajuda a observar a distribuição geográfica dos perfis, sua dispersão e possíveis concentrações territoriais.

O clustering não utiliza automaticamente coordenadas como atributos no experimento C.

A proximidade geográfica observada no mapa não demonstra que o modelo tenha agrupado distritos pela posição espacial.

---

## 9. Recomendação distrital

O comando básico é:

`python src/citizentech/ml/apoket_entrega_v2.py recomendar --nivel taxonomia --categoria gym --top 10`

Para consultar Cidade Tiradentes pelo nome:

`python src/citizentech/ml/apoket_entrega_v2.py recomendar --nivel taxonomia --categoria gym --distrito "Cidade Tiradentes"`

Para restaurantes:

`python src/citizentech/ml/apoket_entrega_v2.py recomendar --nivel basica --categoria restaurant --top 10`

### Como é calculado o índice?

A versão 2 da triagem distrital utiliza:

- **56,25%:** lacuna relativa de oferta;
- **43,75%:** população relativa.

Os pesos foram renormalizados porque o componente de competitividade local exige uma consulta espacial específica.

Esse índice não é uma previsão de faturamento.

O resultado deve ser utilizado para selecionar regiões que merecem investigação adicional.

### Interpretação

Uma quantidade reduzida de academias por habitante pode ser um sinal de menor disponibilidade observada.

Entretanto, a abertura de uma academia depende também de fatores não mensurados pelo índice, como custos, acessibilidade, características do público e existência de demanda efetiva.

---

## 10. Competitividade local no PostGIS

Essa análise considera os pontos georreferenciados do Overture Maps.

Comando de exemplo:

`python src/citizentech/ml/apoket_entrega_v2.py concorrencia --nivel taxonomia --categoria gym --lat -23.5505 --lon -46.6333`

### O que é medido?

- Pontos da categoria no raio de 500 m.
- Pontos da categoria no raio de 1 km.
- Pontos da categoria no raio de 2 km.
- Pontos classificados com confiança alta em 1 km.
- Distância ao ponto mais próximo localizado até 2 km.

### Resultado espacial já verificado na Sé

| Indicador | Resultado |
|---|---:|
| Academias mapeadas até 500 m | 14 |
| Academias mapeadas até 1 km | 25 |
| Academias mapeadas até 2 km | 108 |
| Pontos de confiança alta até 1 km | 12 |
| Distância mais próxima encontrada | 55,4 m |

O ponto da Sé é um caso de teste, não uma recomendação de imóvel.

Distância geodésica não corresponde necessariamente ao percurso caminhando pelas ruas.

A contagem do Overture não representa cobertura comprovadamente exaustiva de todos os negócios.

---

## 11. Comparação espacial de duas regiões

Comando:

`python -u src/citizentech/ml/validar_territorio_v2.py espacial`

O script compara:

- Sé — academias.
- Sé — restaurantes.
- Cidade Tiradentes — academias.
- Cidade Tiradentes — restaurantes.

São utilizados os raios de 500 m, 1 km e 2 km.

A posição de Cidade Tiradentes é obtida de um ponto interno representativo do GeoPackage.

**Esse ponto não é um endereço comercial selecionado.**

### Testes de integridade

As quantidades precisam obedecer à regra:

`0 ≤ pontos_500m ≤ pontos_1000m ≤ pontos_2000m`

Os pontos de confiança alta em 1 km não podem superar o total de pontos mapeados no mesmo raio.

### População distrital versus população do raio

A população do distrito é utilizada como contexto territorial.

Ela **não equivale** à população residente dentro de 500 m, 1 km ou 2 km do local.

A estimativa de moradores em um raio específico dependerá de integração espacial adicional com os setores censitários e de uma metodologia explícita.

Até essa implementação, o campo de população estimada no raio permanecerá nulo.

---

## 12. Saídas para integração

### Resultados do treinamento

`models/apoket_v2/metadata_v2.json`

`models/apoket_v2/clusters_v2.parquet`

`reports/ml_v2/experimentos_v2.csv`

`reports/ml_v2/relatorio_ml_v2.md`

### Resultados da validação territorial

`reports/ml_v2/lista_clusters_v2.csv`

`reports/ml_v2/perfis_clusters_detalhados.csv`

`reports/ml_v2/mapa_clusters_v2.png`

`reports/ml_v2/RELATORIO_VALIDACAO_TERRITORIAL.md`

### Diagnósticos comerciais

`reports/ml_v2/triagem_taxonomia_gym.json`

`reports/ml_v2/validacao_espacial_v2.csv`

`reports/ml_v2/diagnosticos_espaciais_v2.json`

### Como outro código pode consumir os resultados?

O colega poderá:

- Ler o Parquet de clusters pelo código `cd_dist`.
- Ler os JSONs de recomendação por categoria e distrito.
- Ler a saída da competitividade espacial para uma coordenada.
- Exibir as justificativas e avisos associados aos indicadores.

**Não é necessário executar notebooks em uma aplicação.**

---

## 13. Testes automatizados

Executar:

`python -m pytest tests/test_apoket_entrega_v2.py -v`

O arquivo de testes deve existir no repositório.

Para os testes espaciais adicionais, executar separadamente o script de validação territorial com Docker/PostGIS funcionando.

### O que conferir?

| Teste | Resultado esperado |
|---|---|
| Integridade territorial | 96 distritos únicos |
| Valores das features | Sem infinitos ou nulos inesperados |
| Seleção de modelo | 93×3 não aprovado automaticamente |
| Recomendação por nome | Distrito identificado |
| Categoria inválida | Erro explicativo |
| Mapa distrital | 96 polígonos com grupos |
| Raios espaciais | Contagens não decrescentes |
| Confiança alta | Nunca superior ao total |
| Exportação | Arquivos produzidos |
| Metadados | Versão e origem rastreáveis |

Não marcar os testes como aprovados antes de executá-los.

---

## 14. Erros comuns

**`FileNotFoundError` de Parquet:** conferir se o ETL foi recebido e se `data/exports/etl_v1/` existe.

**`ModuleNotFoundError`:** instalar a biblioteca no Python do ambiente virtual.

**GeoPackage ausente:** solicitar `SP_distritos_CD2022.gpkg`, necessário para os mapas e a localização representativa de distritos.

**Banco não encontrado:** iniciar Docker Desktop e verificar o container `apoket-db`.

**`relation does not exist`:** conferir restauração ou migrações do banco.

**Notebook mostrando ML v1:** atualizar o notebook 05 e executar novamente todas as células.

**Score diferente entre v1 e v2:** conferir a fórmula. A versão 2 utiliza apenas lacuna e população na triagem distrital.

**Erro ao consultar categoria:** verificar se o nível é `basica` ou `taxonomia` e se o nome técnico existe no Overture.

**Modelo não aprovado:** revisar estabilidade, interpretação, equilíbrio e qualidade de dados. Não alterar regras apenas para forçar aprovação.

---

## 15. Limitações científicas

- Os dados econômicos selecionados chegam até 2021.
- A população e a renda utilizam o Censo 2022.
- A população classificada pelo IPVS possui denominador próprio.
- O Overture pode não registrar todos os estabelecimentos.
- Confiança alta não comprova funcionamento atual.
- As métricas de clustering são avaliações não supervisionadas.
- Os grupos não classificam distritos bons ou ruins.
- O score não estima probabilidade de lucro.
- Não existe variável-alvo comprovada de sucesso empresarial.
- Relações estatísticas não demonstram causalidade.


## 16. Resumo rápido

**Para auditar:** executar `apoket_entrega_v2.py auditar`.

**Para treinar:** executar `apoket_entrega_v2.py treinar`.

**Para investigar os clusters:** executar `validar_territorio_v2.py clusters`.

**Para comparar concorrentes por região:** executar `validar_territorio_v2.py espacial`.

**Para recomendar um distrito:** executar `apoket_entrega_v2.py recomendar` com categoria e nome, ou sem nome para ranking.

**Para consultar um endereço:** executar `apoket_entrega_v2.py concorrencia` com latitude e longitude.

**Para visualizar a pesquisa:** abrir os notebooks EDA 04 e ML 05 no VS Code.

---

## 17. Conclusão

O APOKET utiliza a Análise Exploratória para avaliar a integridade e compreender as características das fontes, o Machine Learning para identificar perfis territoriais e o Overture/PostGIS para apresentar diagnósticos comerciais específicos.

O resultado final é um sistema de apoio à decisão, voltado a reduzir assimetrias de informação e ampliar a investigação de oportunidades comerciais.

O módulo não substitui pesquisas de mercado, análises de custos ou validações presenciais.

**Status:** implementação v2 com treinamento e consultas principais executados; mapas, novos casos espaciais e homologação final dependem da execução dos testes de validação territorial.