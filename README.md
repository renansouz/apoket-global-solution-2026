<div align="center">

<img src="assets/logo-slogan.jpeg" alt="APOKET: Onde abrir. Onde falta. Onde importa." width="560">

<br><br>

**Inteligência territorial para conectar quem deseja empreender aos territórios onde um negócio pode encontrar contexto, necessidade e espaço para contribuir com a comunidade.**

<br>

![FIAP Global Solution 2026.2](https://img.shields.io/badge/FIAP-Global%20Solution%202026.2-FE5F03?style=flat-square)
![CitizenTech](https://img.shields.io/badge/desafio-CitizenTech-0E6F78?style=flat-square)
![São Paulo](https://img.shields.io/badge/recorte-S%C3%A3o%20Paulo%20%C2%B7%2096%20distritos-191919?style=flat-square)

<br>

<img src="assets/hero.png" alt="APOKET em laptop, tablet e celular" width="900">

<sub>Composição ilustrativa com telas reais da aplicação.</sub>

<br><br>

**[Vídeo demonstrativo](https://youtu.be/VI2bw8Sazy8)** · https://youtu.be/VI2bw8Sazy8

</div>

---

## Sumário

1. [Apresentação](#1-apresentação)
2. [O problema](#2-o-problema)
3. [A proposta](#3-a-proposta)
4. [Conheça a plataforma](#4-conheça-a-plataforma)
5. [Funcionalidades e rotas](#5-funcionalidades-e-rotas)
6. [Lupa: o agente](#6-lupa-o-agente)
7. [Engenharia de dados](#7-engenharia-de-dados)
8. [Análise exploratória e Machine Learning](#8-análise-exploratória-e-machine-learning)
9. [Arquitetura full stack](#9-arquitetura-full-stack)
10. [Resultados e evidências](#10-resultados-e-evidências)
11. [Segurança, privacidade e responsabilidade](#11-segurança-privacidade-e-responsabilidade)
12. [Impacto e ODS](#12-impacto-e-ods)
13. [Tecnologias](#13-tecnologias)
14. [Equipe](#14-equipe)
15. [Documentação técnica](#15-documentação-técnica)
16. [Como executar](#16-como-executar)
17. [Estrutura do repositório](#17-estrutura-do-repositório)
18. [Referências](#18-referências)

---

## 1. Apresentação

O **APOKET** é uma plataforma de inteligência territorial. Ela reúne dados demográficos, socioeconômicos, históricos, comerciais e geoespaciais dos **96 distritos administrativos do município de São Paulo** e os coloca em um único ambiente, onde conversa, mapa e ficha territorial trabalham juntos.

Ele foi feito para duas pessoas que olham para a mesma cidade de lados diferentes:

- **Quem quer empreender** e precisa saber onde vale a pena investigar a abertura de um estabelecimento físico.
- **Quem vive no território** e quer entender o que os dados públicos mostram sobre o seu distrito e registrar uma necessidade local.

A experiência é conduzida pela **Lupa**, uma assistente conversacional que consulta a base de dados e o modelo de Machine Learning e explica os resultados em linguagem natural, sempre separando o que foi observado, o que foi calculado e o que é estimativa.

> **O que o APOKET não é.** Ele não prevê faturamento, lucro ou sucesso de um negócio. O score que ele apresenta indica **prioridade de investigação territorial**, e a decisão continua sendo de quem empreende.

## 2. O problema

Serviços e estabelecimentos não se distribuem de forma uniforme dentro de uma mesma cidade. Em alguns distritos, certas categorias estão bem representadas. Em outros, moradores precisam ir mais longe para encontrar um serviço parecido.

Do outro lado, pequenos empreendedores precisam juntar população, renda, vulnerabilidade social e oferta existente antes de escolher uma região. Esses dados estão espalhados em fontes, formatos e unidades diferentes, o que torna a comparação lenta e difícil.

O problema tem duas perspectivas complementares:

| Perspectiva      | Necessidade                                                                                              |
| ---------------- | -------------------------------------------------------------------------------------------------------- |
| **Empreendedor** | Entender população, oferta comercial mapeada e contexto socioeconômico antes de escolher onde investigar |
| **Morador**      | Entender o próprio território e ter uma forma de registrar o que falta perto de casa                     |

As personagens da abertura do vídeo (Dona Maria, Pedro e Júlia) são ilustrativas. Elas não representam pesquisas nem casos reais documentados.

## 3. A proposta

O APOKET organiza tudo em torno de uma unidade comum, o **distrito**, identificado pelo código oficial de nove dígitos. Cada distrito pode ser lido por cinco dimensões, que permanecem separadas:

1. **Demográfica:** população e domicílios (IBGE, Censo 2022).
2. **Socioeconômica:** rendimento médio do responsável e vulnerabilidade social (IBGE e IPVS/Seade).
3. **Histórica:** estabelecimentos e empregos formais ao longo do tempo (ObservaSampa).
4. **Oferta comercial mapeada:** pontos por categoria, por 10 mil habitantes e em relação à referência municipal (Overture Maps).
5. **Comunitária:** necessidades registradas pelo morador, no dispositivo dele.

A decisão final envolve o que o APOKET não mede: imóvel, aluguel, fluxo de pessoas, concorrência efetiva, custos e características do negócio.

## 4. Conheça a plataforma

O APOKET transforma dados territoriais em uma experiência visual e conversacional.

### Landing page

A página inicial conta o problema pelos dois lados da cidade, apresenta a Lupa, explica como a inteligência funciona e leva o usuário a um de dois caminhos: **Empreendedor** ou **Morador**.

![Landing page do APOKET](docs/images/readme/01-landing-hero.png)

![Storytelling da landing page](docs/images/readme/02-landing-storytelling.png)

### A Lupa

A conversa acontece no workspace. A Lupa responde com texto, dados estruturados, avisos e fontes.

![Conversa com a Lupa](docs/images/readme/03-lupa-conversa.png)

### Explorer territorial

Os 96 distritos em um mapa interativo, com cinco camadas e busca.

![Mapa dos 96 distritos](docs/images/readme/04-explorer-mapa.png)

### Ficha territorial

Indicadores do distrito com unidade, fonte e período, organizados em seções recolhíveis.

![Ficha territorial](docs/images/readme/05-ficha-territorial.png)

### Comparação

Dois distritos lado a lado, sem declarar vencedor.

![Comparação de distritos](docs/images/readme/06-comparacao.png)

### Espaço do Morador

![Espaço do Morador](docs/images/readme/07-espaco-morador.png)

### Metodologia

![Página de metodologia](docs/images/readme/08-metodologia.png)

### No celular

No mobile, o mapa ocupa a tela e o painel vira um _bottom sheet_ com três alturas.

![APOKET no celular](docs/images/readme/09-apoket-mobile.png)

## 5. Funcionalidades e rotas

| Rota           | Funcionalidade                                                    |
| -------------- | ----------------------------------------------------------------- |
| `/`            | Landing page                                                      |
| `/workspace`   | Lupa e Explorer territorial (mapa, distritos, ficha e comparação) |
| `/participar`  | Espaço do Morador                                                 |
| `/metodologia` | Transparência metodológica                                        |
| `/privacidade` | Informações de privacidade                                        |
| `/sobre`       | Apresentação institucional                                        |

O cabeçalho tem um seletor **Empreendedor / Morador**. Os modos não são excludentes: o distrito escolhido (parâmetro `district` na URL) acompanha a pessoa de um modo ao outro.

### Workspace e Lupa

- Conversa com o agente, com categorias selecionáveis (farmácias e academias, as verificadas).
- Contexto territorial editável: distrito e comparação aparecem como chips que podem ser removidos.
- Respostas separadas em texto, **dados observados**, **valores calculados** e **estimativas do modelo**.
- Aviso quando a categoria da resposta difere da selecionada.
- Botão **"Ver no mapa"** que leva ao distrito pelo código oficial. O mapa nunca se move por uma simples menção no texto.
- A conversa continua intacta ao alternar entre o início e o Explorer.

### Explorer

- Mapa dos 96 distritos (Leaflet, sem mapa-base), com seleção, tooltip e legenda recolhível.
- **Camadas:** população, oferta por 10 mil habitantes, renda média do responsável, vulnerabilidade (IPVS) e score de triagem (ML), todas em quintis.
- Busca sem distinção de acento ou maiúsculas e lista dos 96 distritos, como alternativa acessível ao mapa.
- Ficha territorial com visão geral, contexto social, oferta comercial, Machine Learning e economia formal.
- Estado territorial na URL (`district`, `category`, `layer`, `compare`, `view`): o botão Voltar do navegador funciona e os links são compartilháveis.

### Comparação territorial

- O segundo distrito pode ser escolhido pela busca ou clicando no mapa.
- Cada indicador mostra valor A, valor B, unidade e fonte.
- Para oferta e score, uma faixa de posição entre os 96 distritos, com marcadores A (círculo) e B (quadrado) que não dependem de cor.
- A Lupa pode explicar as diferenças. Nenhum distrito é apontado como melhor ou pior.

### Espaço do Morador

- Escolha do distrito, dados em linguagem simples e registro de uma necessidade (serviço, importância e comentário opcional).
- Validações: código de nove dígitos, categorias disponíveis, comentário de até 300 caracteres e bloqueio de e-mail e telefone.
- Neste protótipo, o registro fica **salvo apenas no dispositivo** (`localStorage`), e a tela informa isso. O comentário não é guardado localmente.
- Os registros **não** alimentam o banco, o mapa nem o Machine Learning.

## 6. Lupa: o agente

A Lupa é o agente conversacional do APOKET, implementado com **LangGraph** e exposto por uma API **FastAPI**. Ela não calcula indicadores: consulta a base e o modelo por ferramentas e redige a resposta com um modelo de linguagem (**Groq**).

```mermaid
flowchart TD
    U[Usuário] --> F[Frontend APOKET<br/>React]
    F -->|POST /api/lupa/chat| A[FastAPI]
    A --> L[Agente Lupa<br/>LangGraph]
    L --> S[Consultas SQL<br/>PostgreSQL + PostGIS]
    L --> M[Machine Learning v2<br/>consultar_ml_territorial]
    L --> G[Modelo de linguagem<br/>Groq]
    S --> R[Resposta estruturada]
    M --> R
    G --> R
    R --> F
```

| Aspecto             | Como funciona                                                                                                                                                                                                                                              |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Contrato            | `POST /api/lupa/chat` devolve texto, recomendação, ranking, avisos, fontes e metadados                                                                                                                                                                     |
| Contexto            | O frontend envia categoria, distrito e comparação por **código**, e o nome vem do índice, não de texto livre                                                                                                                                               |
| Sessões             | O identificador fica em `sessionStorage`. No servidor, o histórico é associado a ele e, neste ambiente, fica **na memória do processo** (`MemorySaver` do LangGraph), perdendo-se ao reiniciar. O código indica `PostgresSaver` como caminho para produção |
| Reinício            | "Nova conversa" chama `DELETE /api/lupa/sessions/{id}`                                                                                                                                                                                                     |
| Fatos e estimativas | A interface separa dados observados, calculados e estimativas do modelo                                                                                                                                                                                    |
| Erros               | O cliente trata timeout, falha de rede, limite de requisições e resposta inválida, com mensagem em português e nova tentativa                                                                                                                              |

Detalhes de roteamento, ferramentas e avaliação estão em [docs/agente-lupa.md](docs/agente-lupa.md).

### Limitações conhecidas do agente

O frontend protege a experiência destes problemas, que seguem registrados para o backend:

- Textos de alguns avisos chegam sem acentuação.
- A narrativa gerada pelo modelo de linguagem pode usar expressões comerciais não sustentadas pelos dados (por exemplo, "ponto ideal"). Por isso a interface avisa que, em caso de divergência, **vale o dado estruturado**.
- A categoria da resposta pode divergir da selecionada, e a interface sinaliza.

## 7. Engenharia de dados

O recorte inicial é o município de São Paulo: **96 distritos** e **27.301 setores censitários**.

| Fonte                                      | Uso no APOKET                                                                                                 |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------- |
| **IBGE, Censo 2022**                       | População, domicílios, rendimento do responsável e malhas territoriais                                        |
| **IPVS / Seade**                           | Vulnerabilidade social por distrito                                                                           |
| **ObservaSampa**                           | Indicadores históricos: estabelecimentos e empregos formais (séries até 2021)                                 |
| **Overture Maps (Places)**                 | Pontos comerciais mapeados, categorias, confiança e proveniência                                              |
| **OpenStreetMap e Receita Federal (CNPJ)** | Incorporados ao ETL como referência complementar. [confirmar se alimentam algum indicador exibido no produto] |

O fluxo vai dos arquivos de origem até o que a interface consome:

```mermaid
flowchart LR
    A[Fontes públicas] --> B[data/raw]
    B --> C[Auditoria e ETL<br/>Python]
    C --> D[data/processed<br/>Parquet]
    D --> E[(PostgreSQL 17<br/>PostGIS 3.7)]
    E --> F[Snapshots<br/>data/exports]
    F --> G[Exportação para o frontend<br/>districts.json, geojson, ml_scores.json]
```

**Regras de qualidade:**

- Códigos territoriais sempre como texto.
- Validação de chaves e cardinalidade nas junções.
- Valor ausente nunca vira zero.
- Cada indicador preserva período e fonte.
- Geometrias validadas e associação espacial de pontos aos setores e distritos.
- Quantidades e hashes dos arquivos exportados registrados (o modelo guarda o SHA-256 das quatro bases de origem em `models/apoket_v2/metadata_v2.json`).

**Exportação para o frontend** (reprodutível, na raiz do repositório):

```bash
python3 frontend/scripts/export_districts_data.py
python3 frontend/scripts/export_ml_scores.py
python3 frontend/scripts/validate_territory_data.py
```

O frontend consome três arquivos estáticos: `districts.geojson` (96 geometrias), `districts.json` (indicadores, catálogo e referências) e `ml_scores.json` (score de triagem, opcional). Se o último falhar ao carregar, o restante do Explorer continua funcionando.

Detalhes do ETL, das migrações e do banco estão em [docs/dados.md](docs/dados.md).

## 8. Análise exploratória e Machine Learning

A unidade de análise é o distrito (96 observações). O módulo é o `apoket_ml_v2.py`.

### Agrupamento exploratório (K-Means)

| Item               | Valor                                                                                                                                        |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Algoritmo          | K-Means, experimento C, K = 2, semente 42                                                                                                    |
| Variáveis          | População e renda (em escala logarítmica), % de população em vulnerabilidade alta ou muito alta (IPVS) e participação do emprego no comércio |
| Silhouette         | 0,3837                                                                                                                                       |
| Estabilidade (ARI) | 0,9667                                                                                                                                       |
| Davies-Bouldin     | 1,0165                                                                                                                                       |
| Calinski-Harabasz  | 76,18                                                                                                                                        |
| Grupos             | 45 e 51 distritos                                                                                                                            |
| Status             | `candidato_pendente_revisao_humana`                                                                                                          |

Os dois grupos descrevem **semelhanças estatísticas** entre distritos. Eles não indicam território melhor ou pior e, por estarem pendentes de revisão humana, **ainda não aparecem como camada no mapa**.

### Score de triagem

```text
score = 100 × (0,5625 × lacuna_relativa + 0,4375 × população_relativa)
```

- **Lacuna relativa:** compara os pontos mapeados por 10 mil habitantes do distrito com a taxa do município. Quanto menor a oferta mapeada, maior a lacuna.
- **População relativa:** posição do distrito entre os 96 por população.
- Os pesos originais da proposta (45 e 35) foram renormalizados porque o terceiro fator, a concorrência local por raio, ainda não é estimado.

O score é calculado no módulo de ML e **o frontend apenas exibe o valor exportado**, sem recalcular. Ele cobre os 96 distritos para farmácias (de 1,37 a 76,73) e academias (de 0,91 a 76,07), no nível `taxonomia`.

> **Interpretação:** prioridade de investigação territorial. Não é probabilidade de lucro, de demanda ou de sucesso. A concorrência por raio não entra no cálculo, e um distrito sem nenhum ponto mapeado recebe a maior lacuna, o que não prova ausência de oferta.

Notebooks, métricas e perfis estão em [docs/analise-e-machine-learning.md](docs/analise-e-machine-learning.md).

## 9. Arquitetura full stack

```mermaid
flowchart TD
    subgraph Dados
        S[IBGE · IPVS · ObservaSampa · Overture] --> E[ETL em Python]
    end
    subgraph Banco
        E --> P[(PostgreSQL 17 + PostGIS 3.7)]
    end
    subgraph Analitica[Camada analítica]
        P --> EDA[EDA]
        P --> ML[ML v2<br/>K-Means e score de triagem]
    end
    subgraph Agente
        L[Lupa<br/>LangGraph + Groq]
    end
    subgraph API
        API[FastAPI]
    end
    subgraph Frontend
        UI[React 19 · Vite 7 · Leaflet]
    end
    P --> L
    ML --> L
    L --> API
    API --> UI
    ML -.exportação estática.-> UI
    P -.exportação estática.-> UI
```

| Responsabilidade  | Onde                                       |
| ----------------- | ------------------------------------------ |
| Dados e ETL       | `src/citizentech/etl/`                     |
| Banco e migrações | `sql/migrations/`, `infra/`                |
| Machine Learning  | `src/citizentech/ml/`, `models/apoket_v2/` |
| Agente e API      | `backend/`                                 |
| Frontend          | `frontend/`                                |

**No frontend**, o estado tem um dono para cada tipo de dado:

| Estado                                         | Onde vive        |
| ---------------------------------------------- | ---------------- |
| Distrito, comparação, categoria, camada e modo | URL              |
| Mensagens e fase da conversa                   | Zustand          |
| Identificador da sessão                        | `sessionStorage` |
| Tema e registros do morador                    | `localStorage`   |

Mais detalhes em [docs/aplicacao-e-experiencia.md](docs/aplicacao-e-experiencia.md).

## 10. Resultados e evidências

### Dados consolidados (ETL v1, fechamento de 13/11/2026)

| Indicador                                      |  Resultado |
| ---------------------------------------------- | ---------: |
| Distritos administrativos                      |         96 |
| Setores censitários                            |     27.301 |
| População residente de referência              | 11.451.999 |
| Domicílios                                     |  4.996.529 |
| Pontos Overture após consolidação              |    483.250 |
| Pontos Overture de confiança alta              |    213.781 |
| Observações tratadas do ObservaSampa           |    295.948 |
| Combinações de oferta por categoria e distrito |    148.704 |

A consolidação do Overture agrupou 245 registros por uma regra determinística. É uma etapa técnica e não significa que cada registro agrupado seja uma duplicidade confirmada. Os pontos são **mapeados** e não equivalem a estabelecimentos em funcionamento.

### Testes automatizados

Os testes ficam em suítes separadas e não são somados.

| Suíte                          | Resultado                                              | Comando                        |
| ------------------------------ | ------------------------------------------------------ | ------------------------------ |
| Frontend (Node, `node --test`) | **105 aprovados, 0 falhas**                            | `cd frontend && npm test`      |
| Backend e ML (pytest)          | [46 aprovados, 1 opcional ignorado: confirmar rodando] | `pytest tests/ -v`             |
| Build de produção do frontend  | Compila com sucesso                                    | `cd frontend && npm run build` |

O frontend cobre cliente da Lupa, store, sessão, formato de resposta, contexto da requisição, parâmetros de URL, classificação do mapa, dados reais, camada de score e linhas da comparação. O backend cobre integração espacial, migrações, funções PostGIS, estabilidade do K-Means e o recomendador de ML v2.

Testes automatizados não substituem o uso real. A interface foi validada manualmente no navegador. Testes de usabilidade com pessoas externas ao projeto **ainda não foram realizados**.

## 11. Segurança, privacidade e responsabilidade

- **Credenciais:** nenhuma chave no frontend e nenhuma variável Vite com segredo. O backend lê o ambiente a partir de arquivo `.env`, que não é versionado.
- **Banco:** o navegador nunca executa SQL. Só o backend acessa o PostgreSQL.
- **Validação:** respostas da Lupa são validadas (Zod). Códigos de distrito e parâmetros de URL são validados contra os 96 distritos.
- **Conteúdo gerado:** o texto do modelo de linguagem é tratado como entrada não confiável. O Markdown é renderizado sem HTML, sem imagens e com links seguros.
- **CORS:** a API é consumida pelo frontend com origem configurada.
- **Privacidade e LGPD:** a conversa avisa que as mensagens são processadas por um provedor externo de IA e pede que não se compartilhem dados pessoais. O frontend não envia localização automaticamente. A página [/privacidade](frontend/src/features/methodology/PrivacyPage.jsx) descreve as práticas reais.
- **Feedback do morador:** local ao dispositivo, sem endpoint central. Não é apresentado como opinião da comunidade.
- **Transparência:** cada indicador mostra fonte, unidade e período, e a Metodologia descreve fórmulas e limitações.

Não há certificação ou auditoria de segurança formal.

### Limitações

- Só `pharmacy` e `gym` estão verificadas no fluxo. `restaurant` e `personal_or_beauty_service` estão documentadas, mas não validadas.
- Pontos mapeados (Overture) não equivalem a estabelecimentos em funcionamento. Zero ponto não prova ausência de concorrência.
- Indicadores econômicos chegam até 2021, e as fontes têm datas de referência diferentes.
- A concorrência por raio não entra no score.
- O agrupamento K-Means é exploratório e aguarda revisão humana.
- Não há dados de faturamento.
- Não há aliases de bairros: a busca usa os nomes oficiais dos distritos.

## 12. Impacto e ODS

| ODS                                             | Relação com a proposta                                                                      |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------- |
| **8. Trabalho decente e crescimento econômico** | Informação territorial para apoiar pequenos empreendedores na investigação de oportunidades |
| **10. Redução das desigualdades**               | Tornar visíveis as diferenças socioeconômicas e de oferta entre distritos                   |
| **11. Cidades e comunidades sustentáveis**      | Leitura integrada do território e visibilidade de necessidades locais                       |
| **3. Saúde e bem-estar** (complementar)         | Investigar a distribuição de farmácias e academias, as categorias analisadas                |

A contribuição é um **objetivo e potencial de impacto**. O projeto não afirma ter reduzido desigualdades nem gerado empregos. Para medir impacto seriam necessários, por exemplo, a quantidade de investigações realizadas, o uso do Espaço do Morador com um canal central e o acompanhamento da oferta mapeada nos distritos ao longo do tempo.

## 13. Tecnologias

| Área                        | Tecnologias                                                                                                                                        |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Frontend**                | React 19, Vite 7, JavaScript, React Router 7, Zustand 5, Zod 4, Leaflet 1.9 e React Leaflet 5, react-markdown 10, Recharts, Lucide, Inter Variable |
| **Backend**                 | Python, FastAPI, Uvicorn                                                                                                                           |
| **Inteligência Artificial** | LangGraph, Groq                                                                                                                                    |
| **Machine Learning**        | scikit-learn, pandas, K-Means                                                                                                                      |
| **Engenharia de dados**     | Python 3.11, pandas, GeoPandas, Shapely, PyProj, PyArrow, DuckDB, ijson, SciPy                                                                     |
| **Banco de dados**          | PostgreSQL 17, PostGIS 3.7, SQLAlchemy, GeoAlchemy2, psycopg 3                                                                                     |
| **Infraestrutura**          | Docker Compose                                                                                                                                     |
| **Testes**                  | pytest, `node --test`                                                                                                                              |

As versões do frontend vêm do `frontend/package.json`. As demais seguem o `requirements.txt`.

## 14. Equipe

| Photo                                                             | Name                                                             |
| ----------------------------------------------------------------- | ---------------------------------------------------------------- |
| <img src="https://github.com/renansouz.png" width="100">          | [Renan Souza](https://github.com/renansouz)                      |
| <img src="https://github.com/Jv131103.png" width="100">           | [João Vitor Justino](https://github.com/Jv131103)                |
| <img src="https://github.com/TallesDuran.png" width="100">        | [Talles Duran das Virgens](https://github.com/TallesDuran)       |
| <img src="https://github.com/KevinSS456.png" width="100">         | [Kevin Souza Santiago](https://github.com/KevinSS456)            |
| <img src="https://github.com/thiesenovaes-debug.png" width="100"> | [Thiese Barros de Novaes](https://github.com/thiesenovaes-debug) |

## 15. Documentação técnica

| Documento                                                                         | Conteúdo                                                                                            |
| --------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| [Engenharia de Dados](docs/dados.md)                                              | Fontes, auditoria, ETL, PostgreSQL/PostGIS, geoinformação, indicadores, qualidade e testes          |
| [Análise e Machine Learning](docs/analise-e-machine-learning.md)                  | EDA, variáveis, experimentos, K-Means, métricas, score de triagem e interpretação                   |
| [Agente Lupa](docs/agente-lupa.md)                                                | Arquitetura do agente, ferramentas, contexto, sessões, segurança e avaliação                        |
| [Aplicação e Experiência](docs/aplicacao-e-experiencia.md)                        | Frontend, rotas, estado, mapa, ficha, comparação, Morador, design system, acessibilidade e expansão |
| [Infraestrutura, Segurança e Entrega](docs/infraestrutura-seguranca-e-entrega.md) | Ambiente, containers, segurança, privacidade, LGPD e reprodução                                     |

## 16. Como executar

### Pré-requisitos

Python 3.11, Node.js, Docker e Docker Compose.

### 1. Ambiente Python

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

### 2. Variáveis de ambiente

Crie o seu `.env` a partir do modelo de ambiente do repositório (por exemplo `backend/env.example`) e preencha as credenciais localmente. **Nunca versione o `.env` nem compartilhe chaves.**

### 3. Banco de dados (PostgreSQL + PostGIS)

```bash
docker compose --env-file .env -f infra/docker-compose.yml up -d
```

### 4. Backend e Lupa (porta 8000)

```bash
cd backend
uvicorn api:app --reload --port 8000
```

A documentação interativa fica em `http://localhost:8000/docs`.

### 5. Frontend

```bash
cd frontend
npm install
npm run dev
```

Abra `http://127.0.0.1:5173`. O frontend usa `http://127.0.0.1:8000` como API, ajustável pela variável `VITE_API_BASE_URL`.

### 6. Testes e build

```bash
pytest tests/ -v
cd frontend && npm test && npm run build
```

### Fechamento do ETL (opcional)

```bash
python -u src/citizentech/etl/fechar_etl.py
```

O passo a passo completo de auditoria, tratamento, migração e carga está em [docs/dados.md](docs/dados.md).

## 17. Estrutura do repositório

```text
apoket-global-solution-2026/
├── assets/                      # Logo e imagem de apresentação
├── backend/                     # API FastAPI e agente Lupa (LangGraph)
├── data/
│   ├── raw/                     # Fontes originais
│   ├── processed/               # Bases processadas
│   ├── sample/                  # Amostras versionadas
│   └── exports/                 # Snapshots e relatórios do ETL
├── docs/                        # Documentação técnica
│   ├── images/readme/           # Capturas de tela do README
│   └── development/             # Relatórios e memórias de cálculo
├── frontend/
│   ├── public/data/             # districts.geojson, districts.json, ml_scores.json
│   ├── scripts/                 # Exportação e validação dos dados do frontend
│   ├── src/
│   │   ├── app/                 # Router, layout, tema
│   │   ├── features/            # lupa, workspace, territory, comparison,
│   │   │                        # citizen, methodology, landing
│   │   ├── services/            # Feedback do morador
│   │   ├── shared/              # Cliente HTTP e componentes
│   │   └── styles/              # Tokens, temas e estilos globais
│   └── tests/                   # Testes do frontend (105)
├── infra/                       # Docker Compose (PostgreSQL + PostGIS)
├── models/                      # Modelos e metadados de ML v2
├── notebooks/                   # EDA e modelagem territorial
├── reports/                     # Diagnósticos de EDA e ML
├── sql/migrations/              # Migrações do banco
├── src/citizentech/             # ETL, ML e analytics
├── tests/                       # Testes de backend e ML
├── requirements.txt
└── README.md
```

## 18. Referências

### Dados e geoinformação

- [IBGE, Censo Demográfico 2022](https://censo2022.ibge.gov.br/)
- [IBGE, portal institucional](https://www.ibge.gov.br/)
- [Fundação Seade, Índice Paulista de Vulnerabilidade Social](https://www.governoaberto.sp.gov.br/dataset/seade-ipvs-versao-2022)
- [ObservaSampa, portal de indicadores](https://observasampa.prefeitura.sp.gov.br/)
- [Overture Maps, Places](https://docs.overturemaps.org/guides/places/)
- [Overture Maps, atribuição](https://docs.overturemaps.org/attribution/)
- [OpenStreetMap, copyright e licença (ODbL)](https://www.openstreetmap.org/copyright)

### Tecnologias

- [React](https://react.dev/) · [Vite](https://vite.dev/) · [React Router](https://reactrouter.com/)
- [Leaflet](https://leafletjs.com/) · [React Leaflet](https://react-leaflet.js.org/)
- [FastAPI](https://fastapi.tiangolo.com/) · [PostgreSQL](https://www.postgresql.org/docs/) · [PostGIS](https://postgis.net/documentation/)
- [pandas](https://pandas.pydata.org/docs/) · [GeoPandas](https://geopandas.org/en/stable/) · [DuckDB](https://duckdb.org/docs/) · [pytest](https://docs.pytest.org/)

### Inteligência Artificial e Machine Learning

- [LangGraph](https://langchain-ai.github.io/langgraph/)
- [Groq](https://console.groq.com/docs)
- [scikit-learn, K-Means](https://scikit-learn.org/stable/modules/clustering.html#k-means)

### Objetivos de Desenvolvimento Sustentável

- [ODS 3](https://sdgs.un.org/goals/goal3) · [ODS 8](https://sdgs.un.org/goals/goal8) · [ODS 10](https://sdgs.un.org/goals/goal10) · [ODS 11](https://sdgs.un.org/goals/goal11)

---

<p align="center">
  <strong>APOKET: Onde abrir. Onde falta. Onde importa.</strong><br>
  <sub>FIAP Global Solution 2026.2 · CitizenTech</sub>
</p>
