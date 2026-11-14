# APOKET | Aplicação e Experiência do Usuário

**Projeto:** FIAP Global Solution 2026.2 | CitizenTech  
**Área:** Desenvolvimento de Software, Interface e Experiência do Usuário

---

## 1. Visão geral da aplicação

Apresentar a aplicação APOKET, seu propósito, público-alvo e principais funcionalidades.

Explicar como a plataforma transforma dados territoriais e indicadores comerciais em uma experiência acessível para pequenos empreendedores e pessoas interessadas em explorar oportunidades locais.

## 2. Objetivos da experiência

Descrever os princípios utilizados no desenvolvimento da interface:

- Facilidade de navegação.
- Clareza das informações.
- Visualização territorial.
- Comparação entre distritos.
- Acesso aos indicadores.
- Interação com o agente Lupa.
- Apresentação compreensível dos resultados analíticos.

Explicar como cada princípio se reflete nas funcionalidades implementadas.

## 3. Arquitetura da aplicação

Apresentar a arquitetura geral e a comunicação entre frontend, backend, banco de dados e serviços externos.

```text
Usuário
   │
   ▼
Frontend
   │
   ▼
Backend / API
   │
   ├── Serviços de negócio
   │
   ├── Consultas territoriais
   │
   ├── Integração com Lupa
   │
   └── Resultados analíticos
           │
           ▼
      PostgreSQL/PostGIS
```

Identificar as tecnologias, bibliotecas, frameworks e responsabilidades de cada camada.

## 4. Funcionalidades implementadas

Documentar individualmente cada funcionalidade da plataforma.

Para cada uma, apresentar:

- Objetivo.
- Descrição de funcionamento.
- Informações de entrada.
- Processamento realizado.
- Dados apresentados.
- Interações disponíveis.
- Resultado esperado para o usuário.

Incluir, quando implementados:

- Exploração territorial.
- Consulta de distritos.
- Visualização de indicadores.
- Comparação entre regiões.
- Consulta de estabelecimentos.
- Análises comerciais por categoria.
- Interação com a Lupa.

## 5. Interface e componentes visuais

Descrever a estrutura das telas e os principais componentes:

- Cabeçalho e navegação.
- Painéis de indicadores.
- Mapas.
- Gráficos.
- Tabelas.
- Filtros.
- Campos de busca.
- Componentes de comparação.
- Interface conversacional.

Apresentar capturas de tela com legendas explicativas.

## 6. Experiência cartográfica

Explicar como a aplicação apresenta as informações espaciais:

- Visualização dos distritos.
- Representação de estabelecimentos.
- Seleção de categorias.
- Filtros geográficos.
- Destaque de territórios.
- Interpretação de indicadores no mapa.
- Integração entre mapa e painéis analíticos.

Informar a tecnologia cartográfica utilizada, as camadas, o sistema de coordenadas e as fontes de informação geográfica.

## 7. Frontend

Apresentar:

- Framework e linguagem.
- Organização dos componentes.
- Estrutura de páginas e rotas.
- Gerenciamento de estado.
- Comunicação com APIs.
- Gerenciamento de formulários.
- Visualizações de dados.
- Responsividade.
- Bibliotecas utilizadas.

Incluir a estrutura dos diretórios relevantes e exemplos de componentes importantes.

## 8. Backend e APIs

Documentar:

- Linguagem e framework.
- Organização das rotas.
- Serviços e regras de negócio.
- Integração com PostgreSQL/PostGIS.
- Contratos de entrada e saída.
- Validação de parâmetros.
- Tratamento de exceções.
- Integração com o agente Lupa.
- Integração com os resultados de Machine Learning.

Apresentar uma tabela de endpoints efetivamente implementados:

| Método   | Endpoint  | Finalidade | Resposta  |
| -------- | --------- | ---------- | --------- |
| GET/POST | Preencher | Preencher  | Preencher |

## 9. Fluxos de utilização

Apresentar os principais percursos do usuário, desde a entrada na aplicação até a obtenção de informações.

Incluir diagramas de fluxo e exemplos de navegação.

Exemplos de cenários a documentar:

- Exploração de um distrito.
- Comparação entre regiões.
- Consulta de uma categoria comercial.
- Interpretação dos resultados.
- Utilização da Lupa.

## 10. Acessibilidade, responsividade e usabilidade

Descrever os critérios aplicados à experiência:

- Compatibilidade com diferentes tamanhos de tela.
- Hierarquia visual.
- Contraste e legibilidade.
- Navegação intuitiva.
- Clareza dos elementos interativos.
- Acessibilidade dos componentes.
- Apresentação de carregamento e feedback das operações.

Apresentar evidências visuais e testes realizados.

## 11. Testes da aplicação

Documentar os testes efetivamente executados:

- Componentes.
- Rotas.
- Integração frontend/backend.
- Contratos das APIs.
- Consultas.
- Fluxos completos.
- Responsividade.
- Interações com mapas e gráficos.

Identificar ferramentas utilizadas, cenários avaliados e resultados obtidos.

## 12. Referências e tecnologias

Relacionar as documentações oficiais dos frameworks, bibliotecas, APIs e ferramentas utilizadas.

---

**Diretrizes editoriais**

- Priorizar capturas reais da aplicação.
- Explicar funcionalidades pelo ponto de vista do usuário e pela implementação técnica.
- Utilizar diagramas para demonstrar fluxos e integrações.
- Incluir exemplos de requisições e respostas das APIs.
- Relacionar cada funcionalidade às informações efetivamente disponibilizadas pelo sistema.
- Evitar apresentar protótipos como funcionalidades concluídas.
