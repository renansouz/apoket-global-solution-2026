<p align="center">
  <img src="assets/banner.svg" alt="CitizenTech | Global Solution FIAP 2026" width="100%">
</p>

<p align="center">
  <img alt="FIAP Global Solution 2026" src="https://img.shields.io/badge/FIAP-Global%20Solution%202026-ED145B?style=for-the-badge">
  <img alt="Semestre" src="https://img.shields.io/badge/Semestre-2%C2%BA%20de%202026-0B1F3A?style=for-the-badge">
  <img alt="Fase" src="https://img.shields.io/badge/Fase-Idea%C3%A7%C3%A3o-0E6F78?style=for-the-badge">
  <img alt="Documento" src="https://img.shields.io/badge/Documento-Rascunho%20v0.1-6B7280?style=for-the-badge">
</p>

> Este repositório reúne a proposta, as decisões e a documentação do nosso grupo para o desafio CitizenTech do Global Solution FIAP 2026. O material está em fase inicial e deve ser revisado, corrigido e ampliado por todos os integrantes. Os pontos ainda sem resposta estão marcados como **A definir** ou **TODO**.

## Sumário

1. [A competição](#1-a-competição)
2. [O desafio](#2-o-desafio)
3. [Nossa proposta](#3-nossa-proposta)
4. [História e motivação](#4-história-e-motivação)
5. [O problema](#5-o-problema)
6. [Por que esta proposta é adequada ao desafio](#6-por-que-esta-proposta-é-adequada-ao-desafio)
7. [Objetivos de Desenvolvimento Sustentável](#7-objetivos-de-desenvolvimento-sustentável)
8. [Respostas preliminares às seis perguntas do desafio](#8-respostas-preliminares-às-seis-perguntas-do-desafio)
9. [Tecnologias previstas](#9-tecnologias-previstas)
10. [Fontes de dados candidatas](#10-fontes-de-dados-candidatas)
11. [Riscos e cuidados](#11-riscos-e-cuidados)
12. [Próximos passos](#12-próximos-passos)
13. [Documentação complementar](#13-documentação-complementar)
14. [Equipe](#14-equipe)
15. [Referências](#15-referências)

---

## 1. A competição

O Global Solution é uma competição acadêmica da FIAP aberta a estudantes das graduações presencial, online e semipresencial. Nesta edição, referente ao segundo semestre de 2026, o tema é **CitizenTech**. Os vencedores recebem um shape e uma camiseta temáticos, e a página oficial menciona Claro e CIX Brasil como parceiros.

O encontro digital de apresentação do desafio ocorre em **4 de novembro, às 19h**, em formato online.

Página oficial: [experience.fiap.com.br/global-solution-citizen-tech](https://experience.fiap.com.br/global-solution-citizen-tech)

## 2. O desafio

CitizenTech designa tecnologias criadas a partir das necessidades reais das pessoas, que podem assumir a forma de aplicativo, plataforma, serviço, modelo de negócio ou uma combinação desses formatos. O desafio consiste em criar uma solução capaz de melhorar a vida das pessoas nas cidades, no campo ou nas comunidades.

A orientação central do enunciado é partir da vida real: observar o cenário, identificar o problema, entender quem é afetado, pesquisar, conversar com as pessoas, conectar dados, construir um protótipo, validar as principais hipóteses e demonstrar como a proposta pode ser implementada. Cada projeto deve também identificar os Objetivos de Desenvolvimento Sustentável (ODS) aos quais se conecta e explicar de que forma contribui para as metas correspondentes.

Uma boa proposta deve deixar claro:

- qual problema será resolvido;
- quem é o cidadão beneficiado;
- como a solução vai funcionar;
- quais tecnologias serão usadas;
- quem participará do ecossistema;
- quais resultados a solução pode gerar.

Os detalhes do enunciado estão resumidos em [docs/desafio.md](docs/desafio.md).

## 3. Nossa proposta

**Nome:** (**A definir**)

Propomos uma plataforma que identifica onde faltam serviços e comércios essenciais do cotidiano, como academias, farmácias e mercados, e indica onde a abertura de um novo empreendimento teria maior utilidade social e viabilidade econômica. A plataforma cruza a oferta existente em cada território com dados sobre a população e sobre os deslocamentos necessários para acessá-la, e produz um mapa de lacunas de acesso e de oportunidades.

| Público                             | O que a plataforma oferece                                                                                                               |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Moradores                           | Diagnóstico de acesso do próprio território, comparável ao de outras regiões da cidade.                                                  |
| Pequenos empreendedores             | Indicação de locais com demanda não atendida, com estimativas de demanda e de retorno apresentadas em faixas e com premissas explícitas. |
| Poder público e organizações locais | Subsídio para priorizar incentivos, parcerias e ações em territórios com menor oferta.                                                   |

**Princípio central.** A recomendação combina duas variáveis: a lacuna de oferta e a demanda potencial. Considerar apenas a primeira apontaria regiões sem viabilidade econômica. Considerar apenas a segunda reproduziria a concentração de investimentos em áreas nobres. A combinação das duas é o ponto técnico e social mais importante do projeto.

## 4. História e motivação

A ideia surgiu de uma observação cotidiana feita por integrantes do grupo. Um de nós mora na Mooca, em São Paulo, e tem três academias na rua de trás de casa e farmácias a poucos quarteirões. Em bairros da zona leste, como Teotônio Vilela, relatos indicam que pode haver apenas uma academia, a cerca de um quilômetro de distância. Esse relato é uma observação inicial e será verificado com dados.

Percebemos que essa diferença é vivida diariamente, mas raramente é medida e apresentada de forma comparável. Ainda precisamos confirmar se existem ferramentas semelhantes acessíveis ao cidadão (ver [Próximos passos](#12-próximos-passos)).

Nossa primeira versão da ideia era um mapa de desertos de serviços, voltado a medir o tempo de deslocamento até serviços essenciais. Em seguida, decidimos incluir o lado do empreendedor: o mesmo mapa que mostra a carência passa a indicar onde um novo negócio atenderia uma demanda real. Com isso, a solução deixa de ser apenas um diagnóstico e passa a apontar um caminho para sustentar a mudança.

As alternativas avaliadas antes desta e os motivos das escolhas estão registrados em [docs/decisoes.md](docs/decisoes.md).

## 5. O problema

Trabalhamos com as seguintes hipóteses, que serão verificadas com dados e com conversas com pessoas afetadas:

1. **Desigualdade territorial de acesso.** Territórios periféricos tendem a ter menos opções de serviços e comércio cotidianos e maiores distâncias até eles.
2. **Pouca concorrência em áreas pequenas.** Quando um único prestador atende uma grande população, há menos competição, o que pode afetar preço e qualidade.
3. **Falta de informação para empreender.** Pequenos empreendedores decidem a localização de seus negócios com poucos dados, o que favorece áreas que já são bem atendidas.
4. **Efeito sobre o trabalho.** Novos empreendimentos em territórios com menor oferta podem gerar vagas próximas à moradia e reduzir deslocamentos para o trabalho.

## 6. Por que esta proposta é adequada ao desafio

| O que o desafio pede                                    | Como a proposta responde                                                                                            |
| ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Começar pela vida real                                  | O ponto de partida é uma situação observada no cotidiano, com hipóteses a validar junto aos afetados.               |
| Identificar o cidadão beneficiado                       | Moradores de territórios com menor oferta e pequenos empreendedores locais.                                         |
| Conectar dados                                          | Cruza dados públicos de população, estabelecimentos e deslocamento.                                                 |
| Combinar tecnologia, viabilidade e impacto              | Análise geoespacial e modelagem de demanda aplicadas a uma decisão concreta: onde abrir um negócio e onde investir. |
| Construir e validar um protótipo                        | Um recorte territorial pequeno permite demonstrar a solução de ponta a ponta no prazo.                              |
| Ecossistema entre empresas, comunidades e poder público | Os três públicos usam a mesma base de informação com finalidades complementares.                                    |
| Conexão com os ODS                                      | Relação direta com redução das desigualdades e cidades sustentáveis (ver seção seguinte).                           |
| Um problema local que revela oportunidade em escala     | O método independe do bairro e pode ser aplicado a qualquer município com dados abertos disponíveis.                |

## 7. Objetivos de Desenvolvimento Sustentável

<p>
  <img alt="ODS 10" src="https://img.shields.io/badge/ODS%2010-Redu%C3%A7%C3%A3o%20das%20Desigualdades-DD1367?style=for-the-badge&labelColor=DD1367">
  <img alt="ODS 11" src="https://img.shields.io/badge/ODS%2011-Cidades%20e%20Comunidades%20Sustent%C3%A1veis-FD9D24?style=for-the-badge&labelColor=FD9D24">
  <img alt="ODS 9" src="https://img.shields.io/badge/ODS%209-Ind%C3%BAstria%2C%20Inova%C3%A7%C3%A3o%20e%20Infraestrutura-F36D25?style=for-the-badge&labelColor=F36D25">
  <img alt="ODS 3" src="https://img.shields.io/badge/ODS%203-Sa%C3%BAde%20e%20Bem--Estar-4C9F38?style=for-the-badge&labelColor=4C9F38">
</p>

| ODS                                         | Relevância   | Justificativa                                                                                                             |
| ------------------------------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------- |
| **10. Redução das desigualdades**           | Principal    | Torna visível a diferença de acesso entre territórios e orienta investimentos para as regiões que hoje ficam à margem.    |
| **11. Cidades e comunidades sustentáveis**  | Principal    | Oferece informação territorial para o planejamento urbano inclusivo e para a ampliação do acesso a serviços do cotidiano. |
| **9. Indústria, inovação e infraestrutura** | Complementar | Apoia pequenos negócios com informação para decidir onde se instalar e com base em dados e tecnologia.                    |
| **3. Saúde e bem-estar**                    | Complementar | Considera o acesso a farmácias e a espaços de atividade física, que influenciam a saúde e o bem-estar da população.       |

As metas específicas de cada ODS, a justificativa detalhada e as pendências de confirmação estão em [docs/ods.md](docs/ods.md).

## 8. Respostas preliminares às seis perguntas do desafio

| Pergunta                         | Resposta preliminar                                                                                                                                                                 | Situação  |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------- |
| Qual problema será resolvido?    | Acesso desigual a serviços e comércio essenciais entre territórios e falta de informação para empreender em áreas menos atendidas.                                                  | Rascunho  |
| Quem é o cidadão beneficiado?    | Moradores de territórios com menor oferta e pequenos empreendedores locais. Falta detalhar personas.                                                                                | Rascunho  |
| Como a solução vai funcionar?    | Plataforma web que cruza dados abertos de oferta, população e deslocamento e apresenta um mapa de lacunas e recomendações de localização.                                           | Rascunho  |
| Quais tecnologias serão usadas?  | Ver [seção 9](#9-tecnologias-previstas).                                                                                                                                            | A definir |
| Quem participará do ecossistema? | Moradores, empreendedores, associações de bairro, prefeituras e fontes de dados públicos. Parceiros financeiros e de telecomunicações a avaliar.                                    | A definir |
| Quais resultados pode gerar?     | Maior clareza sobre a desigualdade de acesso, novos empreendimentos em áreas pouco atendidas, mais concorrência local e vagas próximas à moradia. Indicadores de sucesso a definir. | A definir |

## 9. Tecnologias previstas

| Camada                       | Opções em avaliação                       | Situação     |
| ---------------------------- | ----------------------------------------- | ------------ |
| Backend e API                | Python, FastAPI                           | Provável     |
| Análise de dados e modelagem | pandas, GeoPandas, scikit-learn, OR-Tools | Em avaliação |
| Dados geoespaciais           | PostgreSQL com PostGIS, índice H3         | Em avaliação |
| Rotas e deslocamento         | OpenStreetMap, OSRM ou r5py               | Em avaliação |
| Frontend e mapas             | React ou Next.js, MapLibre ou Leaflet     | Em avaliação |
| Infraestrutura               | Docker, Vercel, Railway ou Oracle Cloud   | A definir    |

## 10. Fontes de dados candidatas

| Fonte                             | Uso previsto                                       | Observação                                       |
| --------------------------------- | -------------------------------------------------- | ------------------------------------------------ |
| IBGE, Censo Demográfico 2022      | População, setores censitários e grade estatística | Confirmar formato e nível de detalhe disponíveis |
| Receita Federal, cadastro de CNPJ | Estabelecimentos por atividade econômica (CNAE)    | Os endereços precisam ser geocodificados         |
| OpenStreetMap                     | Malha viária e pontos de interesse                 | Completude varia conforme o território           |
| CNES                              | Estabelecimentos de saúde                          | Avaliar a utilidade para farmácias               |
| Dados abertos municipais          | Complementos locais, como transporte               | Depende da cidade escolhida                      |

## 11. Riscos e cuidados

- **Estimativas de demanda e retorno.** Serão apresentadas em faixas, com premissas visíveis, e nunca como valor único ou promessa de rendimento.
- **Qualidade da geolocalização.** Endereços de estabelecimentos podem conter erros. A qualidade dos dados será medida e informada ao usuário.
- **Valorização imobiliária.** Novos empreendimentos podem elevar custos locais. O projeto deve discutir esse efeito e propor formas de mitigá-lo.
- **Privacidade.** Serão utilizados apenas dados públicos e agregados, em conformidade com a LGPD.
- **Negócios já existentes.** Prestadores locais fazem parte do território e devem ser considerados na análise, e não tratados apenas como concorrentes.
- **Escopo.** O protótipo deve começar por uma região e por três categorias de serviço.

## 12. Próximos passos

- [ ] Participar do encontro digital de 4 de novembro e registrar prazos, entregáveis e critérios de avaliação em [docs/desafio.md](docs/desafio.md)
- [ ] Definir o nome do projeto
- [ ] Escolher o recorte territorial inicial
- [ ] Escolher as categorias de serviço do protótipo
- [ ] Verificar a viabilidade e a qualidade dos dados (CNPJ geocodificado, Censo 2022, OpenStreetMap)
- [ ] Pesquisar ferramentas semelhantes existentes e definir o diferencial
- [ ] Definir como estimar demanda e retorno e como comunicar a incerteza
- [ ] Conversar com ao menos um morador e um empreendedor do território escolhido
- [ ] Confirmar os ODS, as metas e a possibilidade de incluir o ODS 8
- [ ] Definir a arquitetura e a divisão de tarefas
- [ ] Definir a estratégia de apresentação

## 13. Documentação complementar

| Documento                            | Conteúdo                                                       |
| ------------------------------------ | -------------------------------------------------------------- |
| [docs/desafio.md](docs/desafio.md)   | Resumo do enunciado, exemplos de temas e informações pendentes |
| [docs/ods.md](docs/ods.md)           | ODS escolhidos, metas e justificativas                         |
| [docs/decisoes.md](docs/decisoes.md) | Alternativas avaliadas e motivos das decisões                  |

## 14. Referências

Indicadas na página oficial do desafio:

- UN-Habitat. [Diretrizes internacionais para cidades inteligentes centradas nas pessoas](https://unhabitat.org/sites/default/files/2025/03/international_guidelines_on_people_centred_smart_cities_tc_6.3.2025_1.pdf)
- FAO. [Recursos sobre agricultura digital](https://www.fao.org/e-agriculture/resources)
- PNUD. [Estratégia de transformação digital inclusiva](https://www.undp.org/digital/Digital-Strategy)
- ONU. [Objetivo de Desenvolvimento Sustentável 11](https://sdgs.un.org/goals/goal11)

---

<sub>Documento em construção. Última atualização: 31 de outubro de 2026.</sub>
