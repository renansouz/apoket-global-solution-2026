# Objetivos de Desenvolvimento Sustentável

[Voltar ao README](../README.md)

O desafio exige que cada projeto identifique os ODS aos quais se conecta e explique como contribui para as metas. O PDF final também precisa mostrar **como o impacto poderia ser medido**. Este documento reúne a seleção do grupo e os indicadores que o app pode calcular.

> As metas abaixo foram resumidas pelo grupo por proximidade temática. Antes da entrega, a redação oficial de cada meta deve ser conferida em [sdgs.un.org](https://sdgs.un.org/goals) ou em [brasil.un.org](https://brasil.un.org/pt-br/sdgs).

## Resumo

| ODS | Relevância | Metas candidatas | Situação |
| --- | --- | --- | --- |
| 10. Redução das desigualdades | Principal | 10.2 | Está na lista de destaque da live |
| 11. Cidades e comunidades sustentáveis | Principal | 11.1, 11.3 | Está na lista de destaque da live |
| 9. Indústria, inovação e infraestrutura | Complementar | 9.3 | Está na lista de destaque da live. Justificativa a reforçar |
| 3. Saúde e bem-estar | Complementar | 3.4, 3.8 | Está na lista de destaque da live |
| 8. Trabalho decente e crescimento econômico | Opcional | 8.3 | Fora da lista, mas a live aceita outro ODS se fizer sentido para o problema |

**Decisão sobre o ODS 8.** A live esclareceu que outro ODS vale, desde que faça sentido para o problema. Como "aumento de emprego na região" é um dos quatro sinais do projeto, o ODS 8 pode entrar como complementar, com justificativa.

**Recomendação de foco.** O PDF é mais forte com poucos ODS bem medidos do que com muitos citados de passagem. Sugestão: **10 e 11 como principais**, e os demais como complementares só se houver indicador.

## ODS 10. Redução das desigualdades

**Meta 10.2.** Promover a inclusão social e econômica de todas as pessoas, independentemente de condição econômica ou de origem.

**Contribuição.** O app torna mensurável e comparável a diferença de acesso a serviços entre territórios e orienta novos negócios para onde há menor oferta.

**Como medir o impacto:**

- Diferença de oferta por habitante entre os territórios comparados, antes e depois de novos empreendimentos
- Distância média até o serviço mais próximo, por território
- Número de territórios classificados como de baixo acesso pelo agrupamento

## ODS 11. Cidades e comunidades sustentáveis

**Meta 11.1.** Garantir o acesso de todos a serviços básicos.

**Meta 11.3.** Ampliar a urbanização inclusiva e a capacidade de planejamento participativo e integrado.

**Contribuição.** Moradores informam o que falta e gestores veem a demanda no mapa, o que apoia o planejamento participativo.

**Como medir o impacto:**

- Número de feedbacks de moradores por região e por categoria de serviço
- Percentual de moradores que passa a ter o serviço a uma distância aceitável
- Quantidade de empreendedores que usaram a recomendação para decidir onde abrir

**Ponto a validar.** Farmácia, mercado e academia podem ou não ser enquadrados como serviços básicos. A justificativa deve tratar isso com cuidado.

## ODS 9. Indústria, inovação e infraestrutura

**Meta 9.3.** Ampliar o acesso de pequenas empresas a informações, serviços e mercados.

**Contribuição.** Pequenos empreendedores recebem informação baseada em dados para escolher onde se instalar, reduzindo a diferença em relação a grandes redes que já usam análise de localização.

**Como medir o impacto:**

- Número de recomendações geradas para pequenos empreendedores
- Quantidade de fatores de decisão que antes não estavam acessíveis a eles

**Ponto a validar.** A meta 9.3 trata sobretudo de serviços financeiros e integração a cadeias de valor. A relação é indireta e deve ser justificada.

## ODS 3. Saúde e bem-estar

**Meta 3.4.** Promover a saúde e o bem-estar, com ênfase na prevenção de doenças não transmissíveis.

**Meta 3.8.** Ampliar o acesso a serviços essenciais de saúde e a medicamentos.

**Contribuição.** O acesso a farmácias e a espaços de atividade física faz parte das condições de saúde da população.

**Como medir o impacto:**

- Farmácias e academias por mil habitantes, por território
- Distância média até a farmácia mais próxima

## ODS 8. Trabalho decente e crescimento econômico (opcional)

**Meta 8.3.** Apoiar atividades produtivas, a geração de emprego e o empreendedorismo.

**Contribuição.** Novos empreendimentos em territórios com menor oferta podem gerar vagas próximas à moradia.

**Como medir o impacto:**

- Estimativa de vagas geradas por novo empreendimento, apresentada em faixa e com premissas visíveis
- Indicador de emprego local já previsto entre os quatro sinais do projeto

## Pendências

- [ ] Conferir a redação oficial das metas citadas
- [ ] Decidir se o ODS 9 e o ODS 3 ficam, com base em haver indicador calculável
- [ ] Decidir se o ODS 8 entra como complementar
- [ ] Escolher um indicador por ODS e garantir que ele apareça no painel

## Recomendação para cada integrante: o que pesquisar sobre os ODS

**Renan.** Veja quais indicadores acima dá para calcular com os dados que você vai coletar (habitantes por setor, número de estabelecimentos, distância). Se um indicador não tem dado, ele não entra.

**JV.** Escolha quais indicadores viram número no modelo: oferta por habitante, distância média e perfil do território no K-Means. Pesquise como mostrar a diferença "antes e depois" de um novo empreendimento como cenário simulado, deixando claro que é simulação.

**Kevin.** Pesquise como o personagem pode explicar o impacto em linguagem simples, por exemplo: "esta região tem 1 farmácia para cada X mil moradores". Defina quais frases ligam cada indicador a um ODS.

**Talles.** Pesquise como mostrar no painel um indicador por ODS (um número grande, um gráfico ou um mapa de calor), de forma que apareça no vídeo.

**Thiese.** Confira a redação oficial das metas em sdgs.un.org e brasil.un.org e corrija este documento. Pesquise também a LGPD sobre os feedbacks dos moradores, que ligam o impacto social ao cuidado com os dados.
