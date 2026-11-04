<p align="center">
  <img src="assets/banner.svg" alt="CitizenTech | Global Solution FIAP 2026" width="100%">
</p>

<p align="center">
  <img alt="FIAP Global Solution 2026" src="https://img.shields.io/badge/FIAP-Global%20Solution%202026-ED145B?style=for-the-badge">
  <img alt="Semestre" src="https://img.shields.io/badge/Semestre-2%C2%BA%20de%202026-0B1F3A?style=for-the-badge">
  <img alt="Fase" src="https://img.shields.io/badge/Fase-Desenvolvimento-0E6F78?style=for-the-badge">
  <img alt="Documento" src="https://img.shields.io/badge/Documento-Rascunho%20v0.2-6B7280?style=for-the-badge">
</p>

# QUERO CONCORRER

> **Grupo:** (**A definir**: nome do grupo)
> **Turma:** (**A definir**)

> Este repositório reúne a proposta, as decisões, o código e a documentação do nosso grupo para o desafio CitizenTech do Global Solution FIAP 2026. O material está em construção. Os pontos ainda sem resposta estão marcados como **A definir** ou **TODO**.

## Sumário

1. [A competição](#1-a-competição)
2. [O desafio](#2-o-desafio)
3. [Nossa proposta](#3-nossa-proposta)
4. [História e motivação](#4-história-e-motivação)
5. [O problema](#5-o-problema)
6. [Como o app funciona](#6-como-o-app-funciona)
7. [Por que esta proposta é adequada ao desafio](#7-por-que-esta-proposta-é-adequada-ao-desafio)
8. [Objetivos de Desenvolvimento Sustentável](#8-objetivos-de-desenvolvimento-sustentável)
9. [Integração entre disciplinas](#9-integração-entre-disciplinas)
10. [Tecnologias](#10-tecnologias)
11. [Fontes de dados candidatas](#11-fontes-de-dados-candidatas)
12. [Riscos e cuidados](#12-riscos-e-cuidados)
13. [Testes e limitações](#13-testes-e-limitações)
14. [Como executar](#14-como-executar)
15. [Cronograma e próximos passos](#15-cronograma-e-próximos-passos)
16. [Equipe e responsabilidades](#16-equipe-e-responsabilidades)
17. [Mensagem para cada integrante](#17-mensagem-para-cada-integrante)
18. [Entrega](#18-entrega)
19. [Documentação complementar](#19-documentação-complementar)
20. [Referências](#20-referências)

---

## 1. A competição

O Global Solution é uma competição acadêmica da FIAP aberta a estudantes das graduações presencial, online e semipresencial. Nesta edição, referente ao segundo semestre de 2026, o tema é **CitizenTech**. Os vencedores recebem brindes exclusivos FIAP, e a página oficial menciona Claro e CIX Brasil como parceiros.

**Datas principais:**

| Data | Evento |
| --- | --- |
| 03/11, 19h30 | Live de orientações gerais |
| 04/11, 19h | Abertura da entrega na plataforma e kickoff geral |
| 17/11, 19h30 | Plantão de dúvidas gerais (não avalia projetos) |
| **19/11** | **Prazo final da entrega** |

Página oficial: [experience.fiap.com.br/global-solution-citizen-tech](https://experience.fiap.com.br/global-solution-citizen-tech)

## 2. O desafio

CitizenTech designa tecnologias criadas a partir das necessidades reais das pessoas. A pergunta central do desafio é: **como os conhecimentos de inteligência artificial e das disciplinas cursadas podem solucionar um problema real e melhorar a vida das pessoas?**

O produto exigido é uma **POC demonstrável**, seguindo o método: observar o cenário, entender quem é afetado, levantar dados, prototipar e validar, e mostrar o impacto. Cada projeto deve também identificar os ODS aos quais se conecta e explicar como contribui para as metas.

Os detalhes estão em [docs/desafio.md](docs/desafio.md).

## 3. Nossa proposta

**Nome:** (**A definir**)
**Personagem:** (**A definir**)

Um **app com um personagem de IA** que conversa com o usuário e entrega diagnósticos e recomendações. O app atende dois usuários com a mesma base de informação:

| Usuário | O que o app oferece |
| --- | --- |
| **Empreendedor** | Recomendação de onde abrir um negócio (academia, farmácia, mercado), com indicadores bons e ruins do local apresentados pelo personagem em formato de carta. |
| **Morador** | Um canal para dizer o que sente falta na sua região. O personagem recebe o feedback e devolve um retorno. |
| **Poder público e organizações locais** | Mapa de demanda real dos moradores, para priorizar incentivos, parcerias e ações. |

**Pergunta que guia o projeto:** como decentralizar as regiões comerciais e democratizar serviços essenciais?

**Princípio central.** A recomendação combina a lacuna de oferta com a demanda potencial. Considerar apenas a primeira apontaria regiões sem viabilidade econômica. Considerar apenas a segunda reproduziria a concentração de investimentos em áreas nobres. O feedback dos moradores é o que traz a demanda real para a análise.

## 4. História e motivação

A ideia surgiu de uma observação cotidiana feita por integrantes do grupo. Um de nós mora na Mooca, em São Paulo, e tem três academias na rua de trás de casa e farmácias a poucos quarteirões. Em bairros da zona leste, como Teotônio Vilela, relatos indicam que pode haver apenas uma academia, a cerca de um quilômetro de distância. Esse relato é uma observação inicial e será verificado com dados.

Essa diferença é vivida diariamente, mas raramente é medida e apresentada de forma comparável. Ainda precisamos confirmar se existem ferramentas semelhantes, como soluções de geomarketing, e definir o nosso diferencial.

A ideia evoluiu em duas etapas: de um mapa de desertos de serviços para uma plataforma que também orienta o empreendedor, e depois para um app com personagem de IA, após a live de orientações. O histórico das decisões está em [docs/decisoes.md](docs/decisoes.md).

## 5. O problema

**Desigualdade territorial.** Observada por quatro sinais, que viram indicadores no painel:

1. **Monopólio regional.** Quando um único prestador atende uma grande população, há menos competição, o que pode afetar preço e qualidade.
2. **Alta demanda, comprovada com feedbacks.** Moradores dizem o que falta e a demanda aparece no mapa.
3. **Movimentação de locais.** Fluxo de pessoas e de estabelecimentos em cada área.
4. **Aumento de emprego na região.** Novos empreendimentos podem gerar vagas próximas à moradia e reduzir deslocamentos para o trabalho.

**Falta de informação para empreender.** Pequenos empreendedores decidem a localização com poucos dados, o que favorece áreas que já são bem atendidas.

Essas hipóteses serão verificadas com dados e com conversas com pessoas afetadas.

## 6. Como o app funciona

### Fluxo do empreendedor: "onde abrir?"

1. Escolhe a região e o tipo de negócio.
2. O sistema analisa cinco fatores: **movimentação na área, competitividade, valuation do local, valor do m² e riscos do local**.
3. O personagem apresenta o resultado como indicadores **bons e ruins** do local, em formato de carta.
4. Saída: **recomendação de empreendimento**, com o motivo de cada indicador.

### Fluxo do morador: "o que falta aqui?"

1. Informa o que sente falta na sua área.
2. O personagem recebe o feedback e devolve um retorno.
3. Os feedbacks se somam e alimentam a análise de demanda.
4. Saída: **descentralização urbana**, com a demanda real visível no mapa.

### Conexão entre os dois lados

O feedback dos moradores vira o dado de **demanda** que o empreendedor vê. Com isso, a demanda não vem só de estatística, mas de pessoas reais.

### O personagem

O personagem é a "cara" da IA. Ele explica os resultados em linguagem simples, para o empreendedor e para o morador. Regra de ouro: **ele só fala com base nos números do banco, sem inventar dados**.

## 7. Por que esta proposta é adequada ao desafio

| O que o desafio pede | Como a proposta responde |
| --- | --- |
| Começar pela vida real | O ponto de partida é uma situação observada no cotidiano, com hipóteses a validar junto aos afetados. |
| Problema real com público definido | Moradores de territórios com menor oferta e pequenos empreendedores locais. |
| Dados com origem e limitações | Dados públicos de população, estabelecimentos e deslocamento, com a qualidade medida e informada. |
| Programa funcional com conteúdo das disciplinas | App com banco de dados, agrupamento, recomendação, IA e nuvem. |
| Tabela, indicador ou gráfico | Painel de indicadores e mapa de demanda. |
| Testes e limitações | Seção própria neste README e no PDF. |
| Conexão com os ODS | ODS 10 e 11 como principais. |
| Problema local com oportunidade em escala | O método independe do bairro e pode ser aplicado a qualquer município com dados abertos. |

## 8. Objetivos de Desenvolvimento Sustentável

<p>
  <img alt="ODS 10" src="https://img.shields.io/badge/ODS%2010-Redu%C3%A7%C3%A3o%20das%20Desigualdades-DD1367?style=for-the-badge&labelColor=DD1367">
  <img alt="ODS 11" src="https://img.shields.io/badge/ODS%2011-Cidades%20e%20Comunidades%20Sustent%C3%A1veis-FD9D24?style=for-the-badge&labelColor=FD9D24">
  <img alt="ODS 9" src="https://img.shields.io/badge/ODS%209-Ind%C3%BAstria%2C%20Inova%C3%A7%C3%A3o%20e%20Infraestrutura-F36D25?style=for-the-badge&labelColor=F36D25">
  <img alt="ODS 3" src="https://img.shields.io/badge/ODS%203-Sa%C3%BAde%20e%20Bem--Estar-4C9F38?style=for-the-badge&labelColor=4C9F38">
</p>

| ODS | Relevância | Como medimos o impacto (exemplos) |
| --- | --- | --- |
| **10. Redução das desigualdades** | Principal | Diferença de oferta por habitante entre territórios e distância média até o serviço mais próximo |
| **11. Cidades e comunidades sustentáveis** | Principal | Feedbacks por região e percentual de moradores com serviço a distância aceitável |
| **9. Indústria, inovação e infraestrutura** | Complementar | Recomendações geradas para pequenos empreendedores |
| **3. Saúde e bem-estar** | Complementar | Farmácias e academias por mil habitantes |

O ODS 8 (trabalho decente) pode entrar como complementar, ligado ao sinal "aumento de emprego". As metas, justificativas e indicadores estão em [docs/ods.md](docs/ods.md).

## 9. Integração entre disciplinas

A live informou que integrar o máximo de disciplinas pesa no pódio. Esta é a nossa integração:

| Disciplina estudada | Onde aparece no projeto |
| --- | --- |
| SQL e MongoDB | Armazenar estabelecimentos, territórios, feedbacks e indicadores, com JOIN, agregação e subconsultas |
| Pipeline de dados para IA | Transformar os dados brutos em dataset para análise |
| Machine Learning não supervisionado | K-Means para agrupar territórios por perfil de acesso |
| Sistemas de recomendação | Score de recomendação de local para o empreendedor |
| Algoritmos genéticos (opcional) | Escolher onde abrir N novos pontos |
| IA generativa e serviços cognitivos AWS | Personagem que explica resultados e responde ao morador |
| AWS | Hospedagem do app e do banco |
| Cibersegurança e Direito Digital (LGPD) | Dados agregados, proteção de credenciais e cuidado com os feedbacks |
| Visualização interativa | Mapa de demanda e painel de indicadores |

## 10. Tecnologias

| Camada | Escolha | Situação |
| --- | --- | --- |
| Banco | SQL (Oracle) e/ou MongoDB | A definir |
| Análise e modelagem | Python, pandas, scikit-learn (K-Means) | Provável |
| Visualização e app | Streamlit com Folium ou Plotly | Provável |
| Personagem | IA generativa e/ou serviços AWS (Translate, Polly) | A definir |
| Nuvem | AWS | A definir |
| Opcional | Algoritmo genético | Se sobrar tempo |

As tecnologias priorizam o que foi visto nas fases 5 a 7, conforme a live. A justificativa está em [docs/decisoes.md](docs/decisoes.md).

## 11. Fontes de dados candidatas

| Fonte | Uso previsto | Observação |
| --- | --- | --- |
| IBGE, Censo Demográfico 2022 | População por setor ou bairro | Confirmar formato e nível de detalhe |
| OpenStreetMap | Pontos de interesse (academias, farmácias) e malha viária | Completude varia conforme o território |
| Feedbacks de moradores | Demanda real | Formulário coletado pelo grupo. Se simulado, declarar |
| Estimativas de valor do m² e de risco | Indicadores do empreendedor | Aproximações por bairro, declaradas como estimativas |
| Receita Federal, cadastro de CNPJ | Estabelecimentos por atividade (CNAE) | Trabalho futuro, pois exige geocodificar os endereços |

## 12. Riscos e cuidados

- **Estimativas de demanda e retorno.** Apresentadas em faixas, com premissas visíveis, nunca como valor único ou promessa de rendimento.
- **Feedbacks simulados.** Se os feedbacks da POC forem simulados, isso será declarado no PDF e no vídeo.
- **Qualidade dos dados.** Endereços e pontos de interesse podem conter erros. A qualidade será medida e informada.
- **Valorização imobiliária.** Novos empreendimentos podem elevar custos locais. O projeto discute o efeito e propõe formas de mitigar.
- **Privacidade.** Apenas dados públicos e agregados, em conformidade com a LGPD. Feedbacks sem identificação pessoal.
- **O personagem inventando dados.** Ele só fala com base nos números do banco.
- **Negócios já existentes.** Prestadores locais fazem parte do território e não são tratados apenas como concorrentes.
- **Escopo.** A POC começa por uma região e uma ou duas categorias.

## 13. Testes e limitações

> **TODO:** preencher durante o desenvolvimento. A GS proíbe apresentar como funcional o que a equipe não testou.

**Testes realizados**

| Teste | Resultado | Evidência |
| --- | --- | --- |
| (A definir) | (A definir) | (A definir) |

**O que o protótipo ainda não faz**

- (A definir)

## 14. Como executar

> **TODO:** preencher com as instruções reais assim que houver código.

```bash
# 1. Clonar o repositório
# 2. Criar o ambiente e instalar as dependências
# 3. Configurar as credenciais (nunca versionar chaves no repositório)
# 4. Executar o app
```

## 15. Cronograma e próximos passos

| Período | Entrega |
| --- | --- |
| 04 a 06/11 | Território e categorias definidos, dados coletados, personagem esboçado |
| 07 a 11/11 | Banco pronto, indicadores calculados, telas básicas |
| 12 a 15/11 | Personagem integrado, app funcionando de ponta a ponta |
| 16 a 17/11 | Testes, limitações e vídeo gravado |
| 18/11 | PDF final revisado e enviado (1 dia de folga) |
| 19/11 | Prazo final. Atraso significa SUB GS |

A plataforma costuma ficar instável perto do prazo. Enviar em 18/11 ou antes.

**Próximos passos**

- [ ] Definir o nome do projeto e do personagem
- [ ] Escolher o território e as categorias de serviço
- [ ] Verificar a viabilidade e a qualidade dos dados (OpenStreetMap, Censo 2022)
- [ ] Pesquisar ferramentas semelhantes e definir o diferencial
- [ ] Definir como estimar demanda e como comunicar a incerteza
- [ ] Cada integrante conversar com ao menos uma pessoa afetada
- [ ] Confirmar com as tutoras no Teams os critérios de avaliação
- [ ] Confirmar o acesso da conta `fiap-tutoria` ao repositório
- [ ] Gravar o vídeo (até 5 minutos, YouTube "Não listado")

## 16. Equipe e responsabilidades

| # | Integrante | RM | Papel | Disciplinas principais |
| --- | --- | --- | --- | --- |
| 1 | Renan | (TODO) | Dados e Banco | SQL, NoSQL, pipeline de dados |
| 2 | JV | (TODO) | Análise e Machine Learning | ML não supervisionado, recomendação, algoritmos genéticos |
| 3 | Kevin | (TODO) | Personagem de IA | IA generativa, serviços cognitivos AWS, agentes |
| 4 | Talles | (TODO) | App e Interface | Visualização interativa, Python |
| 5 | Thiese | (TODO) | Nuvem, Segurança, Testes e Entrega | AWS, cibersegurança, direito digital |

**Dependência principal:** Renan destrava JV e Talles. Nos primeiros dias, ele entrega um CSV pequeno de teste para os outros começarem em paralelo.

**Tarefas de todos:** gravar no vídeo a explicação da própria parte, conversar com um morador ou empreendedor e fazer revisão cruzada do PDF.

## 17. Mensagem para cada integrante

Cada mensagem diz o que você é responsável por fazer, o que pesquisar primeiro e o que entregar primeiro. Se algo não fizer sentido ou travar, avise o grupo cedo.

### 1. Renan: Dados e Banco

Você é a base do projeto. Sem dados no banco, o JV e o Talles ficam parados, então o ritmo dos primeiros dias depende de você.

**Pesquise primeiro:**

- O OpenStreetMap tem academias e farmácias suficientes na Mooca e em Teotônio Vilela? A completude é parecida entre as duas regiões?
- O Censo 2022 está disponível por setor censitário ou bairro, e em que formato?
- Como modelar o banco (MER) para estabelecimentos, territórios, feedbacks e indicadores? O que fica em SQL e o que fica em MongoDB?
- Onde achar dados de valor do m² e de risco por bairro, mesmo que aproximados?

**Primeira entrega:** um CSV pequeno de teste, em até dois dias. Depois, o banco modelado e as consultas com JOIN, agregação e subconsultas.

**No PDF:** origem e tratamento dos dados, e a qualidade de cada fonte.

### 2. JV: Análise e Machine Learning

Você transforma os dados em decisão. É o que dá a parte "inteligente" e comprovável da recomendação.

**Pesquise primeiro:**

- Como medir "monopólio regional" com os dados disponíveis (por exemplo, habitantes por estabelecimento)?
- Como combinar os cinco fatores do empreendedor em um score, e como pesar cada um?
- Quantos grupos usar no K-Means e como justificar essa escolha?
- Como apresentar incerteza em faixas, sem prometer retorno?
- Opcional: como um algoritmo genético escolheria onde abrir N pontos?

**Primeira entrega:** uma função em Python que recebe um território e devolve os indicadores. Depois, o K-Means e o score.

**No PDF:** pelo menos uma tabela e um gráfico com o resultado.

### 3. Kevin: Personagem de IA

Você cuida da alma do projeto e do maior diferencial. É o personagem que o grupo vai mostrar no vídeo.

**Pesquise primeiro:**

- Qual IA usar (generativa via API ou serviços AWS) e qual o custo e o limite de uso?
- Como instruir o personagem para falar **apenas** com base nos números recebidos, sem inventar dados?
- Como ele responde ao morador que envia um feedback?
- Como adaptar o estilo de cartas com indicadores bons e ruins para o nosso contexto?
- Opcional: voz com Polly e tradução com Translate.

**Primeira entrega:** a ficha do personagem (nome, personalidade, tom de voz) e um prompt que transforma uma lista de indicadores em uma fala. Depois, a arte do personagem e das cartas.

**No PDF:** como o personagem foi construído e como evitamos que ele invente dados.

### 4. Talles: App e Interface

Você é o que o usuário vê. Se o app estiver bonito e funcionando, o vídeo se explica sozinho.

**Pesquise primeiro:**

- Como fazer um mapa com Folium ou Plotly dentro do Streamlit?
- Como desenhar a carta do personagem com indicadores bons e ruins?
- Como montar o formulário do morador e gravar no banco?
- Quais telas vão aparecer no vídeo de 5 minutos?

**Primeira entrega:** um protótipo de tela com dados falsos, para o grupo aprovar o formato. Depois, a integração com o banco, a análise e o personagem.

**No PDF:** imagens das telas e o registro do funcionamento.

### 5. Thiese: Nuvem, Segurança, Testes e Entrega

Você garante que o projeto funciona de verdade e que a entrega chega completa. É o papel que mais protege a nota do grupo.

**Pesquise primeiro:**

- Qual é a arquitetura mínima na AWS que dá para demonstrar dentro do que temos de acesso?
- Como tratar a LGPD nos feedbacks (dados agregados, sem identificação pessoal)?
- Qual é a estrutura exata do PDF exigida pela live?
- O convite à conta **`fiap-tutoria`** está enviado e funcionando? Sem acesso, o trabalho fica sem nota.

**Primeira entrega:** o esqueleto do PDF e a confirmação do acesso da `fiap-tutoria`. Depois, a seção de testes e limitações e a coordenação do vídeo.

**No PDF:** evidências dos testes, limitações, ODS e links do vídeo e do repositório.

### Para todos

- Converse com pelo menos uma pessoa afetada (morador ou empreendedor) e registre a conversa. Isso é o passo 2 do método e vira evidência.
- Prepare 40 a 60 segundos para explicar a sua parte no vídeo.
- Escreva o código do seu papel com comentários claros. O PDF exige códigos explicados, e código em print é proibido.
- Faça commits pequenos e frequentes. O repositório congela após o prazo.

## 18. Entrega

A entrega oficial é um único PDF, enviado na plataforma por um integrante com o RM de todos.

**Checklist final:**

- [ ] Nome completo de todos e a turma na 1ª página
- [ ] Introdução, Desenvolvimento, Resultados e Conclusões
- [ ] Problema, público, objetivo, funcionamento e justificativa das tecnologias
- [ ] Dados (origem e tratamento), códigos explicados e evidências dos testes
- [ ] Imagens, gráficos, tabelas ou diagramas do protótipo
- [ ] ODS e como medir o impacto
- [ ] Link do vídeo (YouTube "Não listado", com "QUERO CONCORRER" no início)
- [ ] Link do repositório privado, compartilhado com `fiap-tutoria`
- [ ] Sem código em print, sem .zip, sem vídeo público
- [ ] Nada apresentado como funcional sem ter sido testado

## 19. Documentação complementar

| Documento | Conteúdo |
| --- | --- |
| [docs/desafio.md](docs/desafio.md) | Resumo do enunciado e da live, requisitos, regras e agenda |
| [docs/ods.md](docs/ods.md) | ODS escolhidos, metas, indicadores e justificativas |
| [docs/decisoes.md](docs/decisoes.md) | Alternativas avaliadas, decisões e tarefas de cada integrante |

## 20. Referências

Indicadas na página oficial do desafio:

- UN-Habitat. [Diretrizes internacionais para cidades inteligentes centradas nas pessoas](https://unhabitat.org/sites/default/files/2025/03/international_guidelines_on_people_centred_smart_cities_tc_6.3.2025_1.pdf)
- FAO. [Recursos sobre agricultura digital](https://www.fao.org/e-agriculture/resources)
- PNUD. [Estratégia de transformação digital inclusiva](https://www.undp.org/digital/Digital-Strategy)
- ONU. [Objetivo de Desenvolvimento Sustentável 11](https://sdgs.un.org/goals/goal11)

---

<sub>Documento em construção. Última atualização: 3 de novembro de 2026.</sub>
