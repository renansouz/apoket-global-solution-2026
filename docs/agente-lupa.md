# APOKET | Agente Inteligente Lupa

**Projeto:** FIAP Global Solution 2026.2 | CitizenTech  
**Área:** Inteligência Artificial, agentes conversacionais e integração de dados

---

## 1. Visão geral

Apresentar a Lupa, agente inteligente integrado ao APOKET, responsável por facilitar a interpretação dos indicadores territoriais e auxiliar os usuários na compreensão das informações produzidas pela plataforma.

Explicar seu propósito, público-alvo, principais capacidades e relação com os dados e modelos analíticos do sistema.

## 2. Objetivos e capacidades

Documentar as funcionalidades implementadas:

- Interpretação de indicadores territoriais.
- Explicação de perfis distritais.
- Consulta de informações comerciais.
- Interpretação dos agrupamentos de Machine Learning.
- Comparação entre distritos.
- Apresentação de informações contextuais.
- Orientação conversacional para investigação de oportunidades.

Diferenciar respostas baseadas em dados efetivamente consultados de explicações gerais fornecidas pelo modelo de linguagem.

## 3. Arquitetura do agente

Apresentar o fluxo completo de funcionamento:

```text
Usuário
   │
   ▼
Interface APOKET
   │
   ▼
Backend / API
   │
   ▼
Agente Lupa
   │
   ├── Modelo de linguagem
   │
   ├── Contexto e instruções
   │
   ├── Ferramentas de consulta
   │
   └── Dados estruturados
           │
           ▼
      PostgreSQL/PostGIS
           │
           ▼
      Resultados analíticos
           │
           ▼
      Resposta ao usuário
```

Descrever os componentes, responsabilidades e mecanismos de comunicação entre eles.

## 4. Modelo de linguagem e configuração

Informar:

- Provedor e modelo utilizados.
- Versão ou identificação do modelo.
- API de integração.
- Configurações de geração.
- Limites de contexto.
- Formato das mensagens.
- Estratégia de instruções.
- Parâmetros utilizados na geração de respostas.

Incluir documentação oficial do fornecedor.

## 5. Contexto e acesso às informações

Explicar como a Lupa recebe as informações necessárias para responder às perguntas.

Documentar:

- Contexto da conversa.
- Histórico de mensagens.
- Dados territoriais disponíveis.
- Resultados dos modelos analíticos.
- Indicadores e categorias comerciais.
- Consultas ao banco.
- Estratégia de seleção das informações relevantes.

Identificar a origem dos dados apresentados ao agente e como sua atualidade é controlada.

## 6. Ferramentas e integração

Relacionar cada ferramenta efetivamente implementada, sua finalidade e sua interface.

Para cada ferramenta, apresentar:

| Elemento      | Informação esperada                |
| ------------- | ---------------------------------- |
| Nome          | Identificador da ferramenta        |
| Finalidade    | O que permite realizar             |
| Entrada       | Parâmetros recebidos               |
| Processamento | Operação executada                 |
| Saída         | Estrutura retornada                |
| Dependências  | APIs, banco ou serviços envolvidos |

Documentar integração com PostgreSQL/PostGIS, consultas espaciais, funções analíticas e demais serviços utilizados.

## 7. Fluxo conversacional

Apresentar exemplos reais de interação.

Explicar:

- Como a intenção do usuário é identificada.
- Como a Lupa decide quais informações consultar.
- Como as ferramentas são acionadas.
- Como os resultados são transformados em respostas compreensíveis.
- Como perguntas de acompanhamento são tratadas.

Incluir capturas de tela das conversas e exemplos de entradas e saídas.

## 8. Precisão e confiabilidade das respostas

Documentar mecanismos utilizados para manter as respostas vinculadas às evidências disponíveis:

- Separação entre dados consultados e conteúdo gerado.
- Referência aos indicadores utilizados.
- Identificação das fontes.
- Preservação das unidades e períodos.
- Interpretação dos valores ausentes.
- Limitação de conclusões sem fundamentação.
- Tratamento de informações não disponíveis.

Explicar como a Lupa evita apresentar estimativas exploratórias como garantias de rentabilidade ou sucesso comercial.

## 9. Segurança e privacidade

Descrever:

- Proteção das informações enviadas às APIs.
- Tratamento de dados pessoais.
- Gestão de credenciais.
- Isolamento de contexto entre usuários.
- Limites de acesso às ferramentas.
- Proteção contra instruções maliciosas.
- Cuidados com informações sensíveis.
- Conformidade com a LGPD.

## 10. Avaliação e testes

Apresentar os cenários utilizados para avaliar o agente:

- Interpretação de indicadores.
- Consultas territoriais.
- Comparações distritais.
- Uso correto das ferramentas.
- Fidelidade aos dados retornados.
- Coerência das respostas.
- Tratamento de perguntas sem dados suficientes.

Incluir exemplos de testes, critérios de avaliação, resultados e evidências de execução.

## 11. Experiência de uso

Explicar como a Lupa se integra à interface do APOKET, como o usuário inicia uma conversa, consulta informações e interpreta os resultados.

Incluir capturas da interface e exemplos de utilização.

## 12. Referências técnicas

Incluir documentação oficial do modelo de linguagem, APIs, frameworks, serviços e publicações utilizados na implementação.

---

**Diretrizes editoriais**

- Explicar o funcionamento técnico, não apenas a proposta conceitual.
- Apresentar exemplos reais de conversas.
- Diferenciar capacidades implementadas e planejadas.
- Documentar entradas, saídas e ferramentas com precisão.
- Utilizar diagramas para representar arquitetura e fluxo de execução.
- Evitar afirmações genéricas sobre inteligência ou autonomia do agente.
