# Registro de decisões

[Voltar ao README](../README.md)

Este documento registra as alternativas avaliadas pelo grupo e os motivos de cada escolha. Novas decisões devem ser acrescentadas ao final, com data.

## D1. Escolha do tema (outubro de 2026)

### Proposta adotada

Plataforma que cruza oferta de serviços, população e deslocamento para identificar lacunas de acesso e indicar onde novos empreendimentos teriam maior utilidade social e viabilidade econômica.

**Motivos da escolha**

- Parte de um problema observado no cotidiano e verificável com dados públicos.
- Atende a dois públicos com a mesma base de informação, o que dá sustentação ao modelo de negócio.
- Exige raciocínio analítico e modelagem, e não apenas desenvolvimento de interface.
- Permite um protótipo demonstrável com recorte territorial pequeno.
- Tem relação direta com os ODS 10 e 11.

### Alternativas avaliadas

| Alternativa | Situação | Motivo |
| --- | --- | --- |
| Cofre biométrico contra furto de celular | Descartada | O programa federal Celular Seguro já cobre o bloqueio de linha e aplicativos por meio da conta gov.br. Os sistemas Android e iOS não entregam a impressão digital aos aplicativos, o que inviabiliza o uso da biometria como identificador. Há ainda risco relevante de privacidade, pois dados biométricos são sensíveis pela LGPD. |
| Sistema de alerta de enchentes | Descartada | Tema já desenvolvido por integrante em projeto anterior. O grupo busca ampliar a variedade de áreas de atuação. |
| Mapa de desertos de serviços (versão inicial) | Evoluída | Foi ampliada com o lado do empreendedor, que dá sentido econômico e uma ação concreta à análise. |

### Pontos em aberto

- [ ] Existem ferramentas semelhantes, como soluções de geomarketing, e qual é o nosso diferencial em relação a elas?
- [ ] Como estimar a demanda de uma região sem prometer retorno financeiro? (ver D2: feedbacks dos moradores)
- [ ] Qual território servirá como caso principal do protótipo?

## D2. App com personagem de IA e dois usuários (3 de novembro de 2026)

Depois da live de orientações, o grupo evoluiu a proposta para um **app com um personagem de IA** que conversa com o usuário e apresenta diagnósticos e recomendações.

**Pergunta guia:** como decentralizar as regiões comerciais e democratizar serviços essenciais?

**Problema de fundo:** desigualdade territorial, observada por quatro sinais:

- Monopólio regional
- Alta demanda, comprovada com feedbacks
- Movimentação de locais
- Aumento de emprego na região

### Fluxo do empreendedor ("onde abrir?")

1. Escolhe a região e o tipo de negócio.
2. O sistema analisa cinco fatores: **movimentação na área, competitividade, valuation do local, valor do m² e riscos do local**.
3. O personagem apresenta o resultado como indicadores **bons e ruins**, em formato de carta (referência visual: jogo Reigns).
4. Saída: **recomendação de empreendimento**.

### Fluxo do morador ("o que falta aqui?")

1. Informa o que sente falta na sua área.
2. O personagem recebe o feedback e devolve um retorno.
3. Os feedbacks alimentam a análise de demanda.
4. Saída: **descentralização urbana**, com a demanda real visível no mapa.

### Conexão entre os dois lados

O feedback dos moradores vira o dado de **demanda** que o empreendedor vê. Isso responde ao ponto em aberto da D1 sobre estimar demanda sem prometer retorno.

**Motivos da decisão**

- Torna o projeto mais memorável e dá identidade própria, o que ajuda contra o risco de semelhança com outros grupos.
- Integra IA generativa ou serviços cognitivos às disciplinas de banco de dados, ML e nuvem.
- Combina as rotas 01, 02, 03, 05 e 07 sugeridas na live.

### Pontos em aberto

- [ ] O personagem usa IA de verdade (generativa ou AWS) ou é só interface? Recomendação: IA de verdade, com os números vindos do banco.
- [ ] Os feedbacks da POC serão reais (formulário coletado pelo grupo) ou simulados? Se simulados, isso deve estar declarado no PDF e no vídeo.
- [ ] Qual dado de **risco** será usado (segurança pública, alagamento ou vacância comercial)? Escolher um ou dois.
- [ ] Valuation e valor do m² serão aproximações por bairro, declaradas como estimativas.

## D3. Tecnologias alinhadas ao curso (3 de novembro de 2026)

A live informou que pesam as tecnologias vistas no curso e as implementações reais. A lista inicial do README (FastAPI, PostGIS, H3, OR-Tools, OSRM, React, MapLibre) foi considerada grande demais para 15 dias e pouco ligada às fases 5 a 7.

**Decisão:** priorizar o que o grupo estudou.

| Camada | Escolha |
| --- | --- |
| Banco | SQL (Oracle) e/ou MongoDB |
| Análise | Python, pandas, K-Means (scikit-learn) |
| Recomendação | Score em faixas, com premissas visíveis |
| Visualização | Streamlit com Folium ou Plotly |
| Personagem | IA generativa e/ou serviços cognitivos AWS (Translate, Polly) |
| Nuvem | AWS (hospedagem ou arquitetura documentada) |
| Segurança | LGPD, dados agregados, proteção de credenciais |
| Opcional | Algoritmo genético para escolher onde abrir N pontos |

Tecnologias fora do curso só entram se houver tempo e justificativa.

## D4. Escopo da POC (3 de novembro de 2026)

- **1 região** (sugestão: Mooca e Teotônio Vilela, que originaram a ideia) e **1 ou 2 categorias** (academia e farmácia).
- Poucas fontes de dados, em CSV ou GeoJSON. CNPJ geocodificado fica como trabalho futuro se der problema.
- O protótipo deve ser **testado de ponta a ponta** e ter uma seção de limitações. A GS proíbe apresentar como funcional o que não foi testado.
- Estimativas de retorno financeiro só entram se puderem ser validadas. Caso contrário, aparecem como hipótese.

## D5. Divisão de responsabilidades (3 de novembro de 2026)

| # | Integrante | Papel | Disciplinas principais |
| --- | --- | --- | --- |
| 1 | Renan | Dados e Banco | SQL, NoSQL, pipeline de dados |
| 2 | JV | Análise e Machine Learning | ML não supervisionado, recomendação, algoritmos genéticos |
| 3 | Kevin | Personagem de IA | IA generativa, serviços cognitivos AWS, agentes |
| 4 | Talles | App e Interface | Visualização interativa, Python |
| 5 | Thiese | Nuvem, Segurança, Testes e Entrega | AWS, cibersegurança, direito digital |

**Dependência principal:** Renan destrava JV e Talles. Nos primeiros dias, ele entrega um CSV pequeno de teste para que os outros comecem em paralelo.

**Tarefas de todos:** gravar o vídeo explicando a própria parte, conversar com um morador ou empreendedor e fazer revisão cruzada do PDF.

### Cronograma interno

| Período | Entrega |
| --- | --- |
| 04 a 06/11 | Território e categorias definidos, dados coletados, personagem esboçado |
| 07 a 11/11 | Banco pronto, indicadores calculados, telas básicas |
| 12 a 15/11 | Personagem integrado, app funcionando de ponta a ponta |
| 16 a 17/11 | Testes, limitações e vídeo gravado |
| 18/11 | PDF final revisado e enviado (1 dia de folga antes do prazo de 19/11) |

## Recomendações para cada integrante: o que pesquisar e fazer primeiro

### 1. Renan: Dados e Banco

**Fazer:** escolher o território com o grupo, coletar dados, limpar com pandas, modelar o banco (MER) e escrever consultas com JOIN, agregação e subconsultas.

**Pesquisar primeiro:**

- O OpenStreetMap tem academias e farmácias suficientes na Mooca e em Teotônio Vilela? A completude é parecida entre as duas regiões?
- O Censo 2022 está disponível por setor censitário ou por bairro, e em que formato?
- Como modelar a tabela de feedbacks (SQL ou MongoDB) e a de indicadores?
- Onde achar dados de valor do m² e de risco por bairro, mesmo que aproximados?

**Primeira entrega:** um CSV pequeno de teste, nos primeiros dois dias.

### 2. JV: Análise e Machine Learning

**Fazer:** calcular os indicadores (movimentação, competitividade, m², risco, monopólio, emprego), agrupar territórios com K-Means, criar o score de recomendação em faixas e gerar tabela e gráfico para o PDF.

**Pesquisar primeiro:**

- Como medir "monopólio regional" com os dados disponíveis (por exemplo, estabelecimentos por mil habitantes ou habitantes por estabelecimento)?
- Como combinar os cinco fatores do empreendedor em um score e pesar cada um?
- Quantos grupos usar no K-Means e como justificar a escolha?
- Como apresentar incerteza (faixas) sem prometer retorno?
- Opcional: como um algoritmo genético escolheria onde abrir N pontos?

**Primeira entrega:** uma função em Python que recebe um território e devolve os indicadores.

### 3. Kevin: Personagem de IA

**Fazer:** definir nome, personalidade, tom e estilo visual, integrar a IA para explicar os resultados e criar a arte do personagem e das cartas.

**Pesquisar primeiro:**

- Qual IA usar (generativa via API ou serviços da AWS) e qual o custo e o limite de uso?
- Como instruir o personagem para falar **apenas** com base nos números recebidos, sem inventar dados?
- Como o personagem responde ao morador que envia um feedback?
- Como adaptar a referência de cartas (indicadores bom e ruim) para o nosso contexto?
- Opcional: voz com Polly e tradução com Translate.

**Primeira entrega:** ficha do personagem e um prompt que transforma uma lista de indicadores em uma fala.

### 4. Talles: App e Interface

**Fazer:** montar as telas dos dois fluxos, o mapa de demanda e o painel de indicadores, e integrar com banco, análise e personagem.

**Pesquisar primeiro:**

- Como fazer um mapa com Folium ou Plotly dentro do Streamlit?
- Como desenhar a carta do personagem com indicadores bons e ruins no Streamlit?
- Como montar o formulário do morador e gravar no banco?
- Que telas aparecem no vídeo de 5 minutos?

**Primeira entrega:** protótipo de tela com dados falsos, para o grupo ver o formato.

### 5. Thiese: Nuvem, Segurança, Testes e Entrega

**Fazer:** subir o app ou o banco na AWS, cuidar de segurança e LGPD, escrever testes e limitações, montar o README, o PDF final e coordenar o vídeo.

**Pesquisar primeiro:**

- Qual a arquitetura mínima na AWS que dá para demonstrar e que está dentro do orçamento do laboratório ou da conta?
- Como tratar a LGPD nos feedbacks dos moradores (dados agregados, sem identificação)?
- Qual a estrutura exata do PDF exigida pela live?
- O convite à conta **`fiap-tutoria`** está enviado e funcionando?

**Primeira entrega:** README com "QUERO CONCORRER" e instruções de execução, e o esqueleto do PDF.

## Pendências gerais

- [ ] Definir o nome do projeto e do personagem
- [ ] Confirmar com as tutoras no Teams os critérios de avaliação
- [ ] Pesquisar ferramentas semelhantes (geomarketing) e definir o diferencial
- [ ] Cada integrante conversar com ao menos uma pessoa afetada
