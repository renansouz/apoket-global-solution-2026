# APOKET: Aplicação e Experiência (Frontend)

Documento técnico e de produto do frontend do APOKET (FIAP Global Solution 2026.2, CitizenTech). Descreve o que existe, como funciona, por que foi decidido assim e como expandir.

> Posicionamento: **Onde abrir. Onde falta. Onde importa.**

---

## 1. Visão geral

O APOKET é uma plataforma de inteligência territorial para os **96 distritos administrativos do município de São Paulo**. Combina dados demográficos, socioeconômicos, comerciais e geoespaciais para:

- **Empreendedores:** triar territórios onde vale investigar a abertura de um estabelecimento físico.
- **Moradores:** entender o próprio território e registrar necessidades locais.

O produto tem quatro pilares:

| Pilar | Papel |
|---|---|
| Engenharia de dados | Integra fontes públicas por distrito (código oficial de 9 dígitos) |
| Machine Learning | Score de triagem por categoria e agrupamento exploratório |
| Lupa | Agente conversacional que consulta a base e o modelo |
| Frontend | Une tudo em um ambiente único: conversa, mapa e ficha |

**Interpretação central:** o score indica *prioridade de investigação territorial*. Não é probabilidade de lucro, demanda ou sucesso.

---

## 2. Princípios de produto

1. **Um ambiente, não páginas soltas.** Conversa, mapa e ficha vivem no mesmo workspace e compartilham contexto.
2. **Entrada sem barreiras.** O usuário pode conversar com a Lupa ou explorar o mapa direto.
3. **Honestidade dos dados.** Valor ausente é `null` e aparece como "Não informado"/"Sem dado", nunca como zero. Falta de registro não é ausência de estabelecimento.
4. **Separação de camadas de informação:** fatos observados, valores calculados, estimativas de ML e interpretação da Lupa são exibidos separadamente.
5. **Sem vencedor artificial.** A comparação mostra diferenças, não declara distrito melhor ou pior.
6. **O mapa não é a única via.** A lista pesquisável de distritos é obrigatória (acessibilidade).
7. **Nada de funcionalidade prometida e não implementada.** Categorias só entram após verificação; o cluster está fora do mapa até revisão humana.
8. **O React não calcula indicadores.** Quintis de cor e formatação são visuais. Scores, posições e referências vêm prontos da exportação.

---

## 3. Tecnologia

| Item | Escolha |
|---|---|
| UI | React 19 |
| Build/dev | Vite 7 |
| Linguagem | JavaScript (sem TypeScript) |
| Roteamento | React Router DOM 7 (`createBrowserRouter`, rotas lazy) |
| Estado global | Zustand 5 (conversa da Lupa) |
| Validação | Zod 4 (respostas da Lupa) |
| Mapa | Leaflet 1.9.4 + React Leaflet 5 (sem basemap) |
| Markdown | react-markdown 10 (HTML desabilitado) |
| Ícones | lucide-react |
| Gráficos | recharts (instalado) |
| Fonte | Inter Variable |
| Testes | `node --test` (nativo), 105 testes |
| Backend | FastAPI + LangGraph |
| Banco | PostgreSQL 17 + PostGIS |
| ML | APOKET ML v2 (`apoket_ml_v2.py`) |
| LLM | Groq (via backend) |

Decisões: não migrar para Next.js nem TypeScript; reutilizar dependências existentes; não adicionar biblioteca cartográfica.

---

## 4. Estrutura do código

```text
frontend/
├── public/data/
│   ├── districts.geojson      # 96 geometrias (EPSG:4326)
│   ├── districts.json        # indicadores, catálogo, municipal, metadados
│   └── ml_scores.json        # score de triagem por categoria (opcional)
├── scripts/
│   ├── export_districts_data.py
│   ├── export_districts_geojson.py
│   ├── export_ml_scores.py
│   └── validate_territory_data.py
├── src/
│   ├── app/
│   │   ├── App.jsx
│   │   ├── router/index.jsx
│   │   ├── providers/ThemeProvider.jsx
│   │   ├── layouts/ (AppLayout, ThemeToggle)
│   │   └── pages/PlaceholderPage.jsx   # só página não encontrada
│   ├── features/
│   │   ├── lupa/        components, schemas, services, state
│   │   ├── workspace/   WorkspacePage, LupaConversation, ExplorerView
│   │   ├── territory/   components, data, hooks, state
│   │   ├── comparison/  ComparisonView, comparisonRows.js
│   │   ├── citizen/     CitizenPage
│   │   ├── methodology/ MethodologyPage, PrivacyPage, AboutPage
│   │   └── landing/     (responsabilidade de outro agente)
│   ├── services/feedback.js
│   ├── shared/ (api, ui)
│   ├── styles/ (tokens, themes, globals, motion)
│   └── assets/ (brand, lupa, landing)
└── tests/
```

Regra: cada feature é dona de seus componentes, hooks e estado. Funções de lógica pura ficam em `.js` (testáveis sem DOM); componentes ficam em `.jsx`.

---

## 5. Rotas

| Rota | Conteúdo |
|---|---|
| `/` | Landing (fora do `AppLayout`, carregada sob demanda) |
| `/workspace` | Conversa + Explorer (mapa, ficha, comparação) |
| `/participar` | Espaço do Morador |
| `/metodologia` | Metodologia |
| `/privacidade` | Privacidade |
| `/sobre` | Sobre o APOKET |
| `*` | Página não encontrada |

---

## 5.1 Modos de uso

O cabeçalho tem um seletor **Empreendedor / Morador** (rotas `/workspace` e `/participar`). Não são produtos separados: o distrito (`district` na URL) acompanha a pessoa de um modo ao outro. `/participar` lê e grava `district` na URL com `replace`.

---

## 6. Gerenciamento de estado

Cada tipo de estado tem um dono único. Nada é duplicado.

| Estado | Onde vive | Por quê |
|---|---|---|
| Distrito, comparação, categoria, camada, modo (`view`) | **URL** | Compartilhável, histórico do navegador funciona |
| Mensagens e fase da conversa | **Zustand** (`useLupaStore`) | Sobrevive à troca de abas |
| Identificador da sessão da Lupa | `sessionStorage` | Vale só para a aba |
| Tema | `localStorage` | Preferência persistente |
| Necessidades do morador | `localStorage` (`apoket_feedback_local_v1`) | Sem API confirmada |
| Rascunho do campo, aba ativa, altura do sheet | `useState` local | Efêmero |

### Parâmetros de URL

`district`, `category`, `layer`, `compare`, `view` (`map` indica Explorer).

- Selecionar distrito ou comparação: `push` (Voltar desfaz).
- Trocar categoria ou camada: `replace`.
- Camada padrão (`population`) não é escrita na URL.
- Parâmetros inválidos são descartados e reportados (`parseTerritoryParams`); a comparação sem distrito ou igual ao distrito é removida.
- Códigos são sempre **strings de 9 dígitos**, nunca números.

---

## 7. Integração com a Lupa

Endpoints: `POST /api/lupa/chat` e `DELETE /api/lupa/sessions/{id}`. Base configurável por `VITE_API_BASE_URL` (padrão `http://127.0.0.1:8000`).

Camadas do cliente (nenhum componente chama `fetch` direto):

| Arquivo | Responsabilidade |
|---|---|
| `shared/api/http.js` | HTTP, timeout, cancelamento, retry |
| `requestAdapter.js` | Monta o payload (mensagem, categoria, contexto territorial) |
| `wireFormat.js` | Normaliza os formatos canônico e embrulhado |
| `schemas/lupaResponse.js` | Validação Zod |
| `lupaClient.js` | Envio, reset, exclusão remota |
| `useLupaStore.js` | Mensagens, fase, `send`, `retry`, `cancel`, `reset` |

Contexto enviado: objetivo, distrito (código + nome), comparação (código + nome), categoria. O **nome vem do índice pelo código**, nunca de texto livre.

Tratamento de respostas: números podem chegar como string; nulos permanecem nulos; códigos distritais são validados; erros têm tipos (`timeout`, `network`, `rate_limit`, `upstream`, `server`, `invalid_response`, `aborted`...) com mensagem em português e botão "Tentar novamente".

### Proteções do frontend contra problemas conhecidos do backend

- Aviso quando a categoria selecionada difere da categoria da resposta.
- Rótulo "Texto redigido por um modelo de linguagem. Em caso de divergência, vale o que está nos dados estruturados."
- Avisos do backend exibidos como notas.
- Texto da LLM tratado como entrada não confiável: Markdown sem HTML, sem imagens, links com `rel="noopener noreferrer"`.

---

## 8. Dados territoriais

Carregados **uma vez** (`loadTerritory`, cache em memória; erro permite nova tentativa).

- `districts.geojson`: 96 geometrias simplificadas, `cd_dist` string, `nm_dist`.
- `districts.json`: indicadores por distrito, `meta.catalogo_indicadores` (rótulo, unidade, fonte, período), `municipal` (referências), oferta por categoria e nível, histórico formal, cluster, cobertura.
- `ml_scores.json`: score por categoria e distrito, lacuna, população relativa, posição decrescente. **Carregamento opcional**: se falhar, `index.mlScores = null`, a camada fica "Sem dado" e o resto funciona.

`buildIndex` valida: 96 distritos únicos, mesmo conjunto no GeoJSON e no JSON, códigos válidos. Inconsistência lança erro claro.

### Exportação reproduzível

```bash
python3 frontend/scripts/export_districts_data.py
python3 frontend/scripts/export_ml_scores.py
python3 frontend/scripts/validate_territory_data.py
```

`export_ml_scores.py` chama `recomendar(top=96, pop_min=0, salvar=False)` para `pharmacy` e `gym` (nível `taxonomia`), valida 96 códigos, ausência de duplicatas e score entre 0 e 100, e grava metadados (fórmula, pesos, limitações). Zero ponto mapeado gera lacuna máxima; isso é sinalizado na legenda.

---

## 9. Workspace e conversa persistente

`WorkspacePage` é o orquestrador. Alterna entre:

- **Início:** Lupa ao centro, sugestões, "Explorar o mapa sem conversar".
- **Explorer:** mapa como área principal, conversa em painel contextual.

A conversa (`LupaConversation`) é movida entre os dois por um **portal com elemento host persistente**: o nó DOM só troca de pai, então histórico, rascunho e scroll nunca são remontados.

Funções da conversa:

- Chips de categoria (fonte única: `CATEGORY_OPTIONS`, só `pharmacy` e `gym`).
- Sugestões que definem categoria e preenchem o campo, sem enviar sozinhas.
- "Ver no mapa" por **código** validado contra o índice (recomendação e ranking). O mapa nunca se move por menção textual.
- Contexto editável: chips de distrito e comparação, com remoção.
- Campo com altura automática, Enter envia, Shift+Enter quebra linha, limite de caracteres, contador.
- Região `aria-live` para estados de carregamento e resposta.
- Aviso permanente: dados públicos, score não é lucro nem demanda, não compartilhar dados pessoais, processamento por provedor externo.

---

## 10. Explorer

### Layout

- **Desktop:** painel contextual (`clamp(380px, 30vw, 420px)`) + mapa. Nunca três colunas.
- **Mobile (≤767px):** mapa em tela cheia + **bottom sheet** com três alturas (compacto, intermediário, expandido), controlável por botões (não depende de arrastar). Usa `100dvh` e `safe-area-inset-bottom`.
- Barra compacta: nome do distrito, resumo da camada ativa (valor exportado) e botão "Ver detalhes".

### Abas do painel

Lupa, Distritos, Ficha, Comparar. Semântica `tablist/tab/tabpanel`, navegação por setas, Home e End. Painéis ficam montados (ocultos), preservando estado.

### Mapa

- Leaflet sem basemap, fundo neutro, 96 polígonos, tooltip com nome.
- Seleção em laranja; comparação com contorno branco tracejado.
- Importado sob demanda (chunk próprio, ~157 kB), com `MapBoundary` para falhas e fallback de carregamento.
- Nunca é desmontado ao trocar de aba ou camada: só as classes dos polígonos mudam.

### Camadas

| Camada | Fonte |
|---|---|
| População | Censo 2022 |
| Oferta por 10 mil hab. | Overture Maps + Censo (calculado na exportação) |
| Renda média do responsável | Censo 2022 |
| Vulnerabilidade (IPVS) | IPVS |
| Score de triagem (ML) | `ml_scores.json` |

Classificação em **quintis** (5 classes), com quebras arredondadas às casas decimais da legenda **antes** de classificar, para cor e texto sempre concordarem. Classes CSS `tmap-d--c1` a `c5`; `tmap-d--nodata` para ausência. A rampa é independente da cor da marca e redefinida por tema. Legenda recolhível (fechada em telas pequenas), com unidade, fonte, período sem repetição, contagens e notas específicas (oferta e score).

### Busca e lista

Ignora acento e caixa, mostra os 96 distritos, autocomplete, navegação por teclado, seleção sempre por código. Aliases de bairros **não** foram implementados e não devem ser inventados sem validação.

### Ficha territorial

Cabeçalho (nome, código, ações), Visão geral, Contexto social (recolhível, aberta), Oferta comercial por categoria (pontos, por 10 mil, referência municipal, posição, confiança alta), Machine Learning (score, posição, grupo, notas; recolhível) e Economia formal (recolhível, fechada). Progressive disclosure com `<details>` nativo. Renda formatada como "R$ X por mês".

---

## 11. Score de triagem (ML)

```text
score = 100 × (0,5625 × lacuna_relativa + 0,4375 × populacao_relativa)
```

- Lacuna: `clip(1 − taxa_local / taxa_municipal, 0, 1)`.
- População relativa: percentil de população entre os 96.
- Pesos originais (45/35) renormalizados porque a concorrência local por raio não é estimada.
- O frontend **só exibe** o valor exportado. Não existe segundo score.

---

## 12. Comparação territorial

- Entrada: botão "Comparar com outro distrito" na ficha; segundo distrito pela busca ou pelo **modo "Escolher no mapa"** (o sheet recolhe e uma faixa instrui o clique).
- Estado na URL (`compare`).
- Cada indicador: valor A, valor B, unidade, fonte; para oferta e score, uma **faixa de posição** entre os 96 com marcadores A (círculo) e B (quadrado), distinguíveis sem depender de cor.
- Sem tabela horizontal: duas colunas por indicador, igual no mobile.
- "Pedir à Lupa para explicar" preenche o campo com texto neutro ("principais diferenças entre A e B").
- Lógica em `comparisonRows.js` (pura, testada). Não declara vencedor.

---

## 13. Espaço do Morador (`/participar`)

Jornada: escolher distrito, ver dados em linguagem simples, registrar necessidade, ver os próprios registros.

- Usa `feedback.js` existente: distrito de 9 dígitos, categorias `pharmacy`/`gym`, importância `baixa|media|alta`, comentário até 300 caracteres, bloqueio de e-mail e telefone.
- Sem API confirmada: grava em `localStorage`. A mensagem **"Sua contribuição está salva neste dispositivo."** aparece no modo local; se `VITE_FEEDBACK_API_URL` estiver definida, a tela informa envio à API.
- O comentário **não** é guardado localmente.
- "Seus registros" deixa claro que os números vêm só do dispositivo e não representam a comunidade. Botão para apagar.

---

## 14. Páginas editoriais

`Editorial.css` compartilhado (`.edit`).

- **Metodologia:** fluxo do dado à resposta, fontes, score, cluster (exploratório), métricas (K-Means, K=2, silhouette 0,384, ARI 0,967, Davies-Bouldin 1,016, Calinski-Harabasz 76,2; grupos de 45 e 51), limitações, `<details>` técnicos.
- **Privacidade:** o que vai ao provedor externo, o que fica em `sessionStorage` e `localStorage`, o que não é feito. Informa que o servidor associa o histórico ao identificador da sessão e que "Nova conversa" pede a exclusão (`DELETE /api/lupa/sessions/{id}`). Informa que, neste ambiente, o histórico fica só na memória do servidor (`MemorySaver` do LangGraph) e se perde ao reiniciar. Não afirma retenção em produção, anonimização nem prazo, e o provedor de IA processa as mensagens fora do servidor.
- **Sobre:** propósito, origem, público, responsabilidade.

---

## 15. Design system

- **Marca:** `#FE5F03`. Lente da Lupa: `#FFF1E7`.
- **Tokens** (`tokens.css`): tipografia, espaçamento, raios, movimento, z-index (Leaflet usa até 1000; header 1100, sheet 1200), alvos de toque de 44px, `--viewport-height` com `100dvh`.
- **Temas** (`themes.css`): claro (padrão) e escuro (`[data-theme='dark']`), por variáveis CSS.
- **Contraste:** laranja como preenchimento com texto escuro (`--on-brand`); `--brand-text` mais escuro para links no claro.
- **Escala de dados** independente da marca (`--scale-1..5`). Atenção: no tema escuro a rampa é invertida (mais escuro = menor valor), por isso a legenda diz "da menor faixa à maior".
- **Componentes compartilhados:** `Button` (primary, secondary, ghost; sm), mascote, chips, `Editorial.css`.

---

## 16. A Lupa

Personagem oficial 2D (aro laranja, lente creme, dois olhos, boca pequena). Oito expressões em PNG: idle, greeting, listening, thinking, speaking, success, uncertain, blink.

| Estado | Uso |
|---|---|
| greeting | Primeira apresentação (também pisca) |
| listening | Usuário digitando |
| thinking | Aguardando resposta |
| speaking / success | Resposta / resultado estruturado |
| uncertain | Erro, dados indisponíveis, estados vazios |

O piscar é ocasional (4 a 7 s), respeita `prefers-reduced-motion`. Os originais não são alterados.

---

## 17. Acessibilidade

- Skip link para o conteúdo; foco gerenciado na troca de modo.
- `:focus-visible` consistente (3px).
- Lista de distritos como alternativa ao mapa; região do mapa rotulada.
- `aria-pressed`, `aria-selected`, `role=tablist/tabpanel`, `aria-live`, `role=alert/status`.
- Valores da comparação com rótulo oculto visualmente (leitor de tela lê "Distrito: valor").
- Faixa de posição com descrição textual.
- Alvos de toque ≥ 44px; inputs ≥ 16px.
- `prefers-reduced-motion` respeitado em scroll, piscar e transições.

---

## 18. Segurança e privacidade

- Nenhuma credencial no frontend; sem variável Vite com segredo.
- Sem SQL no navegador; sem endpoints inventados.
- Markdown sem HTML, sem `dangerouslySetInnerHTML`.
- Respostas externas validadas (Zod); parâmetros de URL validados contra os 96 distritos.
- Sem envio automático de localização.
- Aviso de provedor externo na conversa e na página de Privacidade.

---

## 19. Testes e build

105 testes com `node --test`, cobrindo: cliente, store, sessão, formato de resposta, contexto da requisição, parâmetros de URL, classificação do mapa, dados reais, camada de score e linhas da comparação.

```bash
cd frontend
npm test
npm run build
```

Testes automatizados não substituem uso real no navegador; ambos são exigidos.

---

## 20. Como executar

```bash
# banco
docker ps        # container apoket-db (porta 5433)

# backend (porta 8000)
uvicorn api:app --reload --port 8000

# frontend
cd frontend && npm run dev   # http://127.0.0.1:5173
```

---

## 21. Limitações conhecidas

**Produto**
- Só `pharmacy` e `gym` verificadas. `restaurant` e `personal_or_beauty_service` documentadas, mas não validadas no fluxo.
- Cluster (K-Means, K=2) é candidato pendente de revisão humana e **não** aparece no mapa.
- Concorrência por raio não entra no score.
- Pontos mapeados (Overture) não equivalem a estabelecimentos em funcionamento.
- Indicadores econômicos chegam até 2021; fontes têm referências temporais diferentes.
- Feedback do morador é local; não há endpoint confirmado.
- Sem aliases de bairros.

**Backend (registrados, não corrigidos no frontend)**
- Textos sem acento em avisos.
- Narrativa com "ponto ideal para seu negócio" e pergunta sobre investimento.
- Categoria da resposta divergente da selecionada (o frontend avisa).
- Interpretação histórica de "10 mil habitantes" como valor de investimento (sugestões evitam o termo).

**Interface**
- Rampa do tema escuro invertida (mitigada por texto da legenda).
- Chunk principal acima de 500 kB; PNGs da Lupa pesados (candidatos a WebP).

---

## 22. Arquitetura de expansão

### Nova categoria
1. Garantir cobertura de 96 distritos no ETL (`oferta_categorias`) e verificar na API da Lupa.
2. Incluir em `export_districts_data.py` (`--categories`) e `export_ml_scores.py`.
3. Adicionar rótulo em `CATEGORY_LABELS` (`territoryData.js`) e em `CATEGORY_OPTIONS` (`LupaConversation.jsx`).
4. Incluir em `VALID_CATEGORIES` (`feedback.js`).
5. Rodar a validação e os testes.

### Nova camada de mapa
1. Entrada em `LAYERS` (`territoryParams.js`) e `LAYER_META` (`mapLayers.js`).
2. `case` em `layerValue`. Ler apenas valor exportado.
3. Para camada categórica (como cluster): criar classificação própria em vez de quintis, com classes CSS e legenda categórica. Lembrar de nota sobre "sem melhor/pior".
4. Resumo do sheet (`layerSummary`) e testes.

### Ligar o cluster
Depende de aprovação humana do modelo. Dado já exportado em `district.cluster.id`. Exige legenda categórica, paleta distinguível sem depender de cor, texto descritivo (nunca "melhor/pior") e atualização da Metodologia.

### Endpoint de feedback centralizado
`feedback.js` já suporta `VITE_FEEDBACK_API_URL` (`POST /api/feedback`, `GET /api/feedback/summary`). Ao existir backend: definir contrato, ajustar a mensagem de confirmação, revisar a página de Privacidade e descrever retenção real.

### Novos recortes territoriais
Os dados são indexados por código oficial. Para outro município: novo GeoJSON + JSON, ajuste de `DISTRICT_CODE_RE`, validação do total (hoje 96 fixo em `buildIndex` e scripts), e catálogo de indicadores.

### Aliases de bairros
Criar tabela validada (alias → `cd_dist`) consumida por `searchDistricts`. Em ambiguidade, oferecer alternativas.

### Dados maiores
Se o GeoJSON crescer: simplificação adicional, divisão por tiles ou vector tiles; manter carregamento único e cache.

### Estado e arquitetura
Manter URL para território, Zustand para conversa, storage para preferências. Antes de adicionar nova store, verificar se o dado cabe na URL.

### Internacionalização
Textos estão em português dentro dos componentes. Para i18n, extrair para dicionário por feature; formatadores já usam `Intl` com `pt-BR`.

### Qualidade contínua
Pipeline de CI com `npm test` e `npm run build`; testes de regressão visual; auditoria de contraste automatizada; testes de usabilidade com 3 a 5 pessoas externas ao projeto.

---

## 23. Pendências

- Se o backend migrar para checkpointer persistente (o código indica `PostgresSaver` para produção), atualizar a Privacidade com a retenção real.
- Camada de cluster (depende de revisão humana).
- WebP dos PNGs, rampa escura, auditoria de contraste, navegação mobile por modo, QA em Safari iOS.
- Correções de backend listadas na seção 21.
- Testes de usabilidade reais (nenhum foi realizado até aqui).
