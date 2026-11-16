# APOKET | Aplicação e Experiência do Usuário

**Projeto:** FIAP Global Solution 2026.2 | CitizenTech  
**Área:** Desenvolvimento Frontend, Engenharia de Software e Experiência do Usuário  
**Versão Operacional:** 1.0.0 (React 18 + Vite + Leaflet + Serviços Lupa & CitizenTech)

---

## 1. Visão Geral da Aplicação

O **APOKET Web** é a interface pública da plataforma de inteligência territorial. Sua missão é traduzir os dados complexos de engenharia (IBGE, IPVS, ObservaSampa, Overture Maps e Machine Learning) em uma experiência intuitiva, ágil e acessível para pequenos e médios empreendedores, associações locais e cidadãos interessados no desenvolvimento urbano de São Paulo.

A aplicação foi projetada sob o princípio de **inteligência com transparência metodológica**:

- Os mapas e cartões mostram evidências observadas sem promessas fáceis de retorno financeiro.
- A inteligência artificial (Lupa) está integrada de forma contextual, conversando com o usuário sobre o distrito e a categoria comercial que ele está visualizando na tela.
- O cidadão conta com o canal **Espaço do Morador**, permitindo que a comunidade informe incongruências, novos estabelecimentos e necessidades da vizinhança.

---

## 2. Princípios de Experiência e Usabilidade

1. **Contexto Geográfico Contínuo:** A navegação pelo mapa reflete imediatamente nos indicadores socioeconômicos e no contexto enviado à Lupa.
2. **Prevenção de Ambiguidade e Vieses:** Contagens de fontes diferentes (Overture e OpenStreetMap) são apresentadas de forma segregada para evitar dupla contagem.
3. **Resiliência e Continuidade Operacional (Offline Fallback):** Caso o backend da IA esteja indisponível ou desconectado, a interface não quebra: ela ativa automaticamente o modo de demonstração documentada (`LUPA_MODE = "demo"`), explicando os dados estáticos com total transparência.
4. **Design Sóbrio e Responsivo:** Cores neutras, contraste adequado, hierarquia tipográfica e tempo de resposta otimizado via Vite.

---

## 3. Arquitetura do Frontend

A aplicação reside no diretório `frontend/` e utiliza o ecossistema moderno do Node.js:

```text
frontend/
├── index.html                   # Ponto de entrada HTML com viewport responsivo
├── package.json                 # Metadados, scripts e dependencias (React, Leaflet, Vite)
├── src/
│   ├── main.jsx                 # Bootstrap da aplicacao React
│   ├── App.jsx                  # Componente raiz, gestao de estado e navegacao
│   ├── styles.css               # Folha de estilos CSS pura com variaveis e design system
│   ├── components/
│   │   ├── TerritoryMap.jsx     # Mapa interativo Leaflet dos distritos de SP
│   │   └── LupaChat.jsx         # Componente conversacional e sugestoes contextuais
│   ├── hooks/
│   │   └── useLupaChat.js       # Hook customizado de controle do ciclo de mensagens
│   ├── services/
│   │   ├── lupa.js              # Integracao HTTP com o backend FastAPI da Lupa
│   │   └── feedback.js          # Modulo de participacao cidada (Espaco do Morador)
│   └── data/
│       ├── adapter.js           # Adaptador de dados, calculo de indicadores e taxas
│       ├── geojson.js           # Geometrias vetoriais dos 96 distritos de SP
│       └── demo.json            # Base estatica demonstrativa de alta fidelidade
└── tests/
    ├── lupa.test.js             # Testes de contrato de API e regras de cautela
    └── feedback.test.js         # Testes de validacao e agregacao do Espaco do Morador
```

---

## 4. Funcionalidades da Aplicação

### 4.1. Exploração Territorial e Fichas Distritais

O usuário pode selecionar qualquer um dos **96 distritos administrativos de São Paulo** diretamente pelo mapa ou por menu suspenso. A ficha territorial exibe:

- **População Censitária Residente (Censo 2022)** e total de domicílios.
- **Rendimento Médio Mensal do Responsável (`V06004`)**.
- **Índice Paulista de Vulnerabilidade Social (IPVS):** classificação dos grupos e proporção de vulnerabilidade alta/muito alta.
- **Classificação de Cluster ML v2:** identificação do grupo socioeconômico (Cluster 0 ou 1 do modelo do JV).

### 4.2. Painel Setorial e Densidade Comercial

Ao selecionar uma categoria de negócio (ex.: Farmácias, Academias, Restaurantes ou Serviços de Beleza):

- Apresenta contagens de estabelecimentos mapeados no Overture Maps.
- Isola os pontos de confiança alta ($\ge 0{,}75$).
- Exibe o indicador **Oferta por 10 mil habitantes**, permitindo comparar a densidade local com a referência média da cidade.

### 4.3. Comparador de Distritos

Permite confrontar dois distritos lado a lado (ex.: Itaquera vs. São Miguel Paulista ou Moema vs. Água Rasa), avaliando:

- Diferenças de densidade comercial.
- Perfis socioeconômicos contrastantes.
- Nível de saturação aparente da categoria escolhida.

### 4.4. Interface Conversacional Lupa (Chat Integrado)

Disponível tanto em painel dedicado quanto em botão flutuante persistente:

- **Envio Automático de Contexto:** Ao clicar em perguntar à Lupa, o frontend monta um payload contendo o distrito em foco, a categoria selecionada e as contagens atuais.
- **Perguntas Rápidas Sugeridas:** Botões de um clique para dúvidas recorrentes ("Qual a concorrência nesta região?", "O que o Machine Learning estima?", "Como interpretar oferta por 10 mil hab.?").
- **Exibição de Ressalvas:** Avisos metodológicos e lacunas de dados destacados visualmente.

### 4.5. Espaço do Morador (CitizenTech)

Componente de participação pública onde moradores e comerciantes locais podem:

- Reportar carência de comércios ou serviços essenciais no bairro.
- Registrar se um estabelecimento mapeado fechou ou mudou de local.
- No modo cliente, valida campos obrigatórios, higieniza comentários e persiste no armazenamento local (`localStorage`), agregando métricas por distrito e categoria.

---

## 5. Experiência Cartográfica (`TerritoryMap.jsx`)

- **Biblioteca:** Leaflet 1.9 com suporte a azulejos OpenStreetMap.
- **Projeção e Coordenadas:** EPSG:4326 (WGS 84).
- **Camadas:**
  - Camada base: OpenStreetMap Standard Tiles.
  - Polígonos distritais: GeoJSON oficial com preenchimento temático coroplético baseado na intensidade de oferta ou vulnerabilidade.
  - Interação: Destaque de borda ao passar o mouse (_hover_), clique para selecionar distrito e popups informativos com população e densidade.

---

## 6. Integração com a API da Lupa (`lupa.js`)

A comunicação entre o Frontend React e o Backend FastAPI é gerenciada exclusivamente pelo módulo `frontend/src/services/lupa.js`.

### 6.1. Variável de Ambiente

Configurada em `frontend/.env.local` (ou injetada no ambiente):

```env
VITE_LUPA_API_URL=http://localhost:8000/api/lupa/chat
```

Se a variável estiver em branco, o sistema automaticamente inicializa no modo **Demonstração**.

### 6.2. Ciclo de Requisição e Validação

1. **`buildLupaPayload(message, district, category)`:** Constrói o corpo da requisição com sanitização de texto, contexto do território e indicadores demográficos.
2. **`fetch(LUPA_API_URL, { method: "POST", ... })`:** Executa a chamada HTTP com timeout de segurança e controle via `AbortController`.
3. **`parseLupaResponse(data)`:** Valida se a resposta possui `status === "ok"` e `message`. Caso a API devolva erro ou esquema inesperado, joga exceção controlada para tratamento no componente React.

---

## 7. Testes Automatizados da Aplicação

O frontend conta com suíte de testes unitários automatizados executados nativamente via `node --test` (Node.js 18+).

### 7.1. Execução

```bash
cd frontend && npm test
```

### 7.2. Resultados Aferidos (100% de Aprovação)

```text
✔ valida campos essenciais, código distrital e comentário
✔ agrega contagens por distrito, categoria e importância
✔ sem API, persiste apenas dados agregáveis no navegador e permite limpar
✔ envia contexto geográfico e indicadores com as duas fontes separadas
✔ rejeita pergunta vazia
✔ demo não inventa ranking/garantia
✔ contrato da API aceita resposta válida
✔ contrato rejeita resposta inválida ou indisponível

ℹ tests 8 | pass 8 | fail 0 | duration_ms 102.6
```

---

## 8. Como Executar e Compilar

### 8.1. Ambiente de Desenvolvimento

```bash
cd frontend
npm install
npm run dev
```

A aplicação iniciará no endereço local exibido pelo Vite (ex.: `http://localhost:5173`).

### 8.2. Compilação para Produção

```bash
cd frontend
npm run build
```

O build estático otimizado é gerado no diretório `frontend/dist/`, pronto para ser servido por servidores Nginx, Apache ou serviços de hospedagem estática.
