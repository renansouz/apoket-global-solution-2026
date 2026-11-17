# APOKET — Guia de EDA e Machine Learning v2

**Projeto:** FIAP Global Solution 2026.2 — CitizenTech  
**Versão operacional:** ML v2  
**Objetivo:** guia prático para preparar o ambiente, executar a EDA, reproduzir o ML v2, consultar recomendações e integrar o módulo em aplicações.  
**Revisão:** 17/11/2026.  
**Referência de validação:** branch `main`, commit `7a38c18`, snapshot do ETL auditado neste guia.  

> **Escopo:** este arquivo é o **manual técnico e operacional**. A justificativa acadêmica completa permanece em `docs/analise-e-machine-learning.md`; os resultados espaciais detalhados permanecem em `reports/ml_v2/RELATORIO_VALIDACAO_TERRITORIAL.md`.  Aqui documentamos apenas o contrato do módulo de ML e a integração identificada no backend.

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
| `apoket_ml_v2.py` | Implementação operacional v2: auditoria, treinamento, recomendação distrital e diagnóstico espacial |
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

Os notebooks 04 e 05 devem usar os artefatos da versão 2. Os notebooks são ferramentas de investigação; **o treinamento da aplicação não deve depender de executar o notebook 05**.

**Atenção à nomenclatura:** algumas versões antigas dos documentos e scripts utilizavam `apoket_entrega_v2.py`. Na `main` validada, a CLI e a função de recomendação estão em **`apoket_ml_v2.py`**. Verifique o repositório atual antes de reproduzir comandos em outra máquina.

### Entradas

O diretório `data/exports/etl_v1/` deve conter:

- `distritos_eda_ml.parquet`;
- `oferta_categorias.parquet`;
- `observasampa_economia_historico.parquet`;
- `cobertura_fontes_distritos.parquet`.

Para os mapas de clusters também é necessário:

`data/raw/ibge/SP_distritos_CD2022.gpkg`

Para as consultas locais por raio é necessário o banco PostgreSQL/PostGIS carregado com o Overture. **Auditoria, treinamento e recomendação distrital** usam os snapshots do ETL; não exigem iniciar a API da Lupa.

#### Integridade dos quatro snapshots validados

| Arquivo | Registros | SHA-256 (snapshot de referência) |
|---|---:|---|
| `distritos_eda_ml.parquet` | 96 | `06387d0693edcecf2d50583b980625db69ac8c92eca85dcfae6a93319da08a58` |
| `oferta_categorias.parquet` | 148.704 | `4fc46e36bb0a3f9a7e4acb33be25713f4c8814f06a15e51abd8d7c2fa4146f01` |
| `observasampa_economia_historico.parquet` | 6.144 | `3a0bf7056f685057979ae7ae3aea6d4bed78d6dedd941f41cb9512325c9fd0d7` |
| `cobertura_fontes_distritos.parquet` | 96 | `dff8a372db2ffbeebc958d606c3f44366279e011dae4066708b88037217c9a2b` |

Hash diferente **não indica automaticamente erro**: pode revelar outro snapshot, outra versão ou reexportação. Para reproduzir exatamente os resultados deste guia, comparar os arquivos de entrada e seus hashes com `metadata_v2.json`; não combinar metadados de uma extração com dados de outra.

**Importante sobre o Overture:** a contagem de pontos nos arquivos de origem pode diferir entre máquinas e etapas do ETL. O snapshot analítico validado contém **483.250 pontos por nível de classificação**; esse número não deve ser confundido com a quantidade bruta do arquivo geográfico.

---

## 3. Preparar o ambiente

Utilizar Python 3.11 e o ambiente virtual do projeto.

### Linux

Na raiz do repositório (executar `pwd` e conferir que `src/`, `data/` e `models/` estão presentes):

`source venv/bin/activate`

Se o ambiente utilizar `.venv`:

`source .venv/bin/activate`

Instalar as bibliotecas:

`python -m pip install pandas numpy pyarrow scipy scikit-learn joblib matplotlib geopandas pyogrio shapely pyproj pytest`

Verificar:

```bash
python --version
python -m pip check
python -u src/citizentech/ml/apoket_ml_v2.py --help
```

A execução validada usou **Python 3.11.2**, **scikit-learn 1.9.1**, **pytest 9.2.0**, com seed **42** para o experimento selecionado. Para reprodutibilidade em outra máquina, preferir as dependências fixadas pelo próprio repositório, quando presentes. A instalação avulsa acima é uma referência de bibliotecas, não um arquivo de lock.

### Windows

Não é necessário usar Bash.

Utilize PowerShell e execute:

`.\.venv\Scripts\python.exe -m pip install pandas numpy pyarrow scipy scikit-learn joblib matplotlib geopandas pyogrio shapely pyproj pytest`

Nos comandos seguintes, substituir `python` pelo executável do `.venv` caso o ambiente ainda não esteja ativado. Exemplo PowerShell:

```powershell
.\.venv\Scripts\python.exe src/citizentech/ml/apoket_ml_v2.py auditar
.\.venv\Scripts\python.exe src/citizentech/ml/apoket_ml_v2.py treinar
.\.venv\Scripts\python.exe -m pytest tests/test_apoket_entrega_v2.py -v
```

No Windows, usar barras e comandos do **PowerShell**; não colar `source`, `\` de continuação Bash ou heredocs `python - <<'PY'`.

---

## 4. Ordem correta de execução

**Passo 0 — Verificar o checkout e o ambiente**

```bash
git branch --show-current
git status --short
git log -1 --oneline
python -u src/citizentech/ml/apoket_ml_v2.py --help
```

O registro de validação usou a `main` em `7a38c18`. O comando `git status` pode apontar arquivos de resultados modificados após uma reprodução: ver seção 16.

**Passo 1 — Verificar os dados e fazer a EDA**

`python -u src/citizentech/ml/apoket_ml_v2.py auditar`

**Passo 2 — Treinar os modelos, quando necessário**

Antes de treinar, verificar se os arquivos `models/apoket_v2/` e `reports/ml_v2/` já existem. O treinamento pode **sobrescrever** artefatos; preservar uma cópia externa ao repositório caso seja necessário comparar as versões.

`python -u src/citizentech/ml/apoket_ml_v2.py treinar`

**Passo 3 — Verificar a sintaxe do novo script de validação**

`python -m py_compile src/citizentech/ml/validar_territorio_v2.py`

**Passo 4 — Investigar os clusters e gerar os mapas**

`python -u src/citizentech/ml/validar_territorio_v2.py clusters`

**Passo 5 — Executar os testes espaciais**

`python -u src/citizentech/ml/validar_territorio_v2.py espacial`

**Passo 6 — Executar os testes automatizados existentes**

`python -m pytest tests/test_apoket_ml_v2.py -v`

**Passo 7 — Abrir os notebooks 04 e 05**

No VS Code, selecionar o kernel Python e utilizar **Restart Kernel and Run All Cells**.

O notebook de análise não deve refazer o treinamento automaticamente.

**Comandos mínimos para o responsável pelo ML (Linux):**

```bash
python -u src/citizentech/ml/apoket_ml_v2.py auditar
python -u src/citizentech/ml/apoket_ml_v2.py treinar
python -m pytest -v tests/test_apoket_entrega_v2.py
python -u src/citizentech/ml/apoket_ml_v2.py recomendar \
  --nivel taxonomia --categoria gym --distrito "Cidade Tiradentes"
```

**Não é obrigatório treinar** para cada consulta: se os Parquets e artefatos correspondentes já estiverem disponíveis, chamar diretamente `recomendar()`.

Para reproduzir os experimentos completos, o comando `treinar` reexecuta avaliações de K-Means, aglomerativo e HDBSCAN. Os avisos `FutureWarning` de versões futuras do scikit-learn não significam falha quando a execução termina com `[OK]`.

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

**K-Means, experimento C, dois clusters.** O arquivo `reports/ml_v2/experimentos_v2.csv` contém **102 avaliações registradas** na reprodução validada. A seleção considera as restrições de estabilidade e equilíbrio, e não apenas a maior Silhouette.

Resultados observados:

| Métrica | Resultado |
|---|---:|
| Silhouette | 0,3837 |
| Estabilidade ARI | 0,9667 |
| Distritos | 96 |
| Distribuição dos grupos | 45 / 51 |
| Davies–Bouldin | 1,016498 |
| Calinski–Harabasz | 76,177781 |
| Menor grupo | 45 distritos |
| Maior grupo | 53,125% dos distritos |
| Ruído | 0% |
| Seed | 42 |
| Status | `candidato_pendente_revisao_humana` |

A solução é mais equilibrada que a configuração antiga do experimento D, que separava 93 distritos de outros três.

A escolha do experimento C não significa que o Overture foi descartado do APOKET.

Ele continua sendo utilizado para análise comercial e consulta de concorrentes.

**O experimento C não utiliza Overture no treinamento dos clusters.**

### Interpretação dos grupos

As medianas indicam diferentes perfis socioeconômicos entre os grupos.

A renda mediana do responsável, a vulnerabilidade e a população ajudam a caracterizar esses perfis.

A oferta comercial Overture pode ser comparada posteriormente entre os clusters como variável externa de interpretação.

Não classificar os grupos como territórios bons ou ruins.

### Perfis estatísticos observados

| Indicador — mediana distrital | Cluster 0 | Cluster 1 |
|---|---:|---:|
| Distritos | 45 | 51 |
| População (pessoas) | 149.700 | 80.880 |
| Renda média do responsável (R$) | 2.819,71 | 6.566,57 |
| IPVS alto/muito alto (%) | 28,56 | 2,30 |
| Oferta total Overture/10 mil habitantes | 210,88 | 665,14 |

O **cluster 0** apresenta, em mediana, maior população, menor renda e maior vulnerabilidade; o **cluster 1** apresenta, em mediana, menor população, maior renda e menor vulnerabilidade. Essas são descrições agregadas e não classificações individuais ou previsões de demanda.

**Quatro features do experimento C:** `log_pop`, `log_renda`, `ipvs_alto_pct`, `participacao_empregos_comercio`. A oferta Overture não entra na formação destes clusters; serve como variável externa de análise comercial e como insumo para o recomendador por categoria.

A pasta `models/apoket_v2/` contém **`clusters_v2.parquet` e `metadata_v2.json`**. Na validação realizada não foi identificado um estimador serializado `.joblib`; o contrato disponível para a aplicação é a função Python, não uma chamada genérica a `model.predict()`.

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

`python src/citizentech/ml/apoket_ml_v2.py recomendar --nivel taxonomia --categoria gym --top 10`

Para consultar Cidade Tiradentes pelo nome:

`python src/citizentech/ml/apoket_ml_v2.py recomendar --nivel taxonomia --categoria gym --distrito "Cidade Tiradentes"`

Para restaurantes:

`python src/citizentech/ml/apoket_ml_v2.py recomendar --nivel basica --categoria restaurant --top 10`

### Como é calculado o índice?

A versão 2 da triagem distrital utiliza:

- **56,25%:** lacuna relativa de oferta;
- **43,75%:** população relativa.

Os pesos foram renormalizados porque o componente de competitividade local exige uma consulta espacial específica.

Esse índice não é uma previsão de faturamento.

O resultado deve ser utilizado para selecionar regiões que merecem investigação adicional.

### Fórmula reproduzida e validada

```text
oferta_por_10mil = (pontos_categoria / populacao_censo_2022) * 10.000
referencia_municipal_10mil = (total_pontos_categoria / total_populacao) * 10.000
lacuna_relativa = clip(1 - oferta_por_10mil / referencia_municipal_10mil, 0, 1)
populacao_relativa = percentil_de_posicao_da_populacao_entre_os_96_distritos
score_triagem_0_100 = 100 * (
    0.5625 * lacuna_relativa + 0.4375 * populacao_relativa
)
```

A chamada de validação conferiu os **96 scores**, sem códigos distritais duplicados, com scores entre 0 e 100 e tolerância de arredondamento para os campos apresentados em JSON. A fórmula usa apenas a triagem **distrital**, sem simular concorrência em um raio.

### Exemplos reais, mesma categoria — `taxonomia/gym`

| Distrito | Cluster | População | Academias mapeadas | Alta confiança | Oferta/10 mil | Lacuna | Score |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cidade Tiradentes | 0 | 194.177 | 19 | 14 | 0,9785 | 0,6880 | **76,067** |
| Itaquera | 0 | 210.960 | 54 | 43 | 2,5597 | 0,1837 | **49,069** |
| Moema | 1 | 81.899 | 124 | 75 | 15,1406 | 0,0000 | **14,128** |

Referência municipal para academias: **3,1357 pontos por 10 mil habitantes**. Cidade Tiradentes foi priorizada nessa triagem porque sua oferta mapeada por habitante está relativamente mais abaixo da referência; Moema apresentou oferta acima da referência e recebeu lacuna igual a zero. **Pontuação alta não garante viabilidade econômica; pontuação baixa não prova inviabilidade.**

Os dados reais desses três casos foram salvos em:

- `reports/ml_v2/exemplos_recomendacoes_3_distritos.json`
- `reports/ml_v2/exemplos_recomendacoes_3_distritos.csv`

Para reproduzi-los, consultar os três distritos com o mesmo nível e categoria, sem misturar versões de snapshots.

### Interpretação

Uma quantidade reduzida de academias por habitante pode ser um sinal de menor disponibilidade observada.

Entretanto, a abertura de uma academia depende também de fatores não mensurados pelo índice, como custos, acessibilidade, características do público e existência de demanda efetiva.

---

## 10. Competitividade local no PostGIS

Essa análise considera os pontos georreferenciados do Overture Maps.

Comando de exemplo:

`python src/citizentech/ml/apoket_ml_v2.py concorrencia --nivel taxonomia --categoria gym --lat -23.5505 --lon -46.6333`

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

O ponto da Sé é um caso de teste, não uma recomendação de imóvel. Os resultados representam uma **validação espacial anterior**; o teste automatizado `test_competitividade_postgis` ficou **ignorado** na rodada de 17/11/2026, portanto essa rodada não homologou novamente a conectividade espacial.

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

### Três exemplos prontos para consumo

`reports/ml_v2/exemplos_recomendacoes_3_distritos.json`

`reports/ml_v2/exemplos_recomendacoes_3_distritos.csv`

### Como outro código pode consumir os resultados?

O colega poderá:

- Ler o Parquet de clusters pelo código `cd_dist`.
- Ler os JSONs de recomendação por categoria e distrito.
- Ler a saída da competitividade espacial para uma coordenada.
- Exibir as justificativas e avisos associados aos indicadores.

**Não é necessário executar notebooks em uma aplicação.**

### Contrato Python validado para integração

**Assinatura real da função:**

```python
recomendar(
    nivel,
    categoria,
    distrito=None,
    top=10,
    pop_min=30000,
    salvar=True,
)
```

- `nivel`: `"taxonomia"` ou `"basica"`.
- `categoria`: nome técnico da categoria, como `"gym"` (`taxonomia`) ou `"restaurant"` (`basica`).
- `distrito`: nome de um distrito de São Paulo; `None` solicita ranking, não um distrito específico.
- `top`: número máximo de resultados quando o distrito não é informado (padrão: 10).
- `pop_min`: filtro mínimo de população para listas de resultados (padrão: 30.000); para avaliar todos os 96 distritos, utilizar `pop_min=0, top=96`.
- `salvar`: define a gravação de relatórios; para integração com APIs/agentes, **usar `salvar=False`**.

**Exemplo de importação direta, executável a partir da raiz do projeto:**

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src/citizentech/ml").resolve()))

import apoket_ml_v2

resposta = apoket_ml_v2.recomendar(
    nivel="taxonomia",
    categoria="gym",
    distrito="Cidade Tiradentes",
    salvar=False,
)

assert resposta["versao"] == "apoket_recomendacao_v2"
print(resposta["resultados"][0]["score_triagem_0_100"])
# 76.067 no snapshot de referência
```

O retorno é um `dict` compatível com JSON e contém `versao`, `tipo`, `categoria`, `nivel`, `pesos_renormalizados`, `competitividade_local_disponivel`, `referencia_municipal_10mil` e `resultados`. Cada resultado contém `cd_dist`, `distrito`, `populacao_censo_2022`, `pontos_categoria`, `pontos_confianca_alta`, `oferta_por_10mil`, `lacuna_relativa`, `populacao_relativa`, `score_triagem_0_100` e `avisos`.

**Atenção:** `cluster_ml_v2` foi acrescentado aos JSONs de exemplos por uma **junção** com `models/apoket_v2/clusters_v2.parquet`, usando `cd_dist`; ele não apareceu como campo nativo no retorno direto de `recomendar()` validado. Se a aplicação precisar do cluster, implementar essa associação explicitamente.

**Restrições:** categoria sem cobertura mínima ou nível inválido podem gerar `ValueError`. A integração deve devolver erro controlado em vez de assumir que toda chamada é válida.

### Contato com o agente Lupa

No backend compartilhado, foi localizada a ferramenta `consultar_ml_territorial` em `backend/lupa_agent.py`. Ela chama `apoket_ml_v2.recomendar(nivel=..., categoria=..., distrito=..., salvar=False)` e está registrada na coleção `TOOLS`.

A API em `backend/api.py` possui as rotas `POST /chat` e `POST /api/lupa/chat`. O frontend só utiliza a API configurada quando `VITE_LUPA_API_URL` está definida; sem ela, o serviço pode operar em modo demonstração.

**Estado da integração:** interface Python e recomendador testados; ferramentas de backend identificadas; erros de sintaxe do backend corrigidos e compilação aprovada. **O fluxo HTTP → agente → ferramenta → frontend ainda não foi executado de ponta a ponta nesta validação**, pois requer ambiente, dependências e credenciais sob responsabilidade do integrante da Lupa. Não informar que esse teste passou até que o responsável o execute e registre evidências.

A ferramenta da Lupa deve manter o aviso de que o score é triagem exploratória, não probabilidade de lucro, e não deve apresentar `competitividade_local_disponivel=false` como se a competitividade já tivesse sido calculada.

---

## 13. Testes automatizados

Executar:

`python -m pytest tests/test_apoket_ml_v2.py -v`

**Resultado efetivamente observado em 17/11/2026:** `5 passed, 1 skipped in 1.16s` com **pytest 9.2.0**. Os cinco testes aprovados foram: normalização distrital, integridade dos 96 distritos, rejeição de agrupamento 93/3, consulta por nome e erro para categoria inválida. O teste `test_competitividade_postgis` ficou ignorado (`SKIPPED`).

Além dos testes automatizados, foram realizados testes manuais: integridade de quatro snapshots e hashes, reprodução do treinamento (102 avaliações, experimento C), inspeção dos artefatos e validação da fórmula de score em 96 distritos, bem como chamada direta de `recomendar(..., salvar=False)` e serialização JSON.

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

**`bash: erro de sintaxe ...` ao colar `apoket_ml_v2.recomendar(...)`:** a chamada com parênteses é **código Python**, não Bash. Executar dentro do interpretador Python, de um script `.py` ou de `python - <<'PY' ... PY` no Linux.

**`No module named uvicorn`:** problema do ambiente **do backend da Lupa**, não do recomendador distrital; o responsável pela Lupa deve preparar `backend/requirements.txt` e as credenciais necessárias.

**`SyntaxError` em `backend/api.py`:** no Python 3.11, aspas internas das `f-strings` devem ser compatíveis. O arquivo foi corrigido e passou por `py_compile` na execução relatada, mas isso não equivale a um teste de conversa da Lupa.

**`NameError: SP` ou `NameError: Path` no backend:** conferir a string padrão para São Paulo e a importação `from pathlib import Path` na implementação do agente.

**`FutureWarning` do HDBSCAN:** aviso de compatibilidade futura do scikit-learn; por si só não indica que o treinamento falhou.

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


## 16. Resumo rápido e cuidados de entrega

**Antes de fazer commit após novo treinamento:**

```bash
git status --short
git diff --stat
git diff -- reports/ml_v2/triagem_taxonomia_gym.json
git diff --check
```

Na reprodução de 17/11/2026, os relatórios e `metadata_v2.json` apareceram como modificados, e o arquivo `triagem_taxonomia_gym.json` apresentou uma redução de conteúdo no diff. **Não usar `git add .`, `git restore` ou `git reset` indiscriminadamente**: comparar o arquivo com o backup antes de incluí-lo no commit. As alterações em `backend/api.py` e `backend/lupa_agent.py` devem ser alinhadas com o responsável pela Lupa.

O `gitignore` pode excluir alguns snapshots grandes de `data/exports/etl_v1/`. Um clone novo do GitHub pode, portanto, precisar **gerar ou receber o mesmo snapshot de ETL** para reproduzir o treinamento; o código sozinho não recria automaticamente as fontes.

**Para auditar:** executar `apoket_ml_v2.py auditar`.

**Para treinar:** executar `apoket_ml_v2.py treinar`.

**Para investigar os clusters:** executar `validar_territorio_v2.py clusters`.

**Para comparar concorrentes por região:** executar `validar_territorio_v2.py espacial`.

**Para recomendar um distrito:** executar `apoket_ml_v2.py recomendar` com categoria e nome, ou sem nome para ranking.

**Para consultar um endereço:** executar `apoket_ml_v2.py concorrencia` com latitude e longitude.

**Para visualizar a pesquisa:** abrir os notebooks EDA 04 e ML 05 no VS Code.

---

## 17. Conclusão

O APOKET utiliza a Análise Exploratória para avaliar a integridade e compreender as características das fontes, o Machine Learning para identificar perfis territoriais e o Overture/PostGIS para apresentar diagnósticos comerciais específicos.

O resultado final é um sistema de apoio à decisão, voltado a reduzir assimetrias de informação e ampliar a investigação de oportunidades comerciais.

O módulo não substitui pesquisas de mercado, análises de custos ou validações presenciais.

**Status em 17/11/2026:** EDA v2, treinamento do experimento C, integridade de artefatos, score dos 96 distritos, consulta Python/JSON e exemplos de três distritos **validados**. A validação territorial/mapas e os testes espaciais descritos neste manual possuem resultados anteriores registrados; a execução automatizada PostGIS desta rodada foi ignorada.