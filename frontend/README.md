# APOKET · Frontend React (Talles)

Esta pasta é uma **primeira implementação do frontend** do APOKET, isolada do pipeline de ETL e das migrações SQL existentes.

## O que funciona neste protótipo

- Navegação responsiva entre **Visão geral**, **Explorar territórios**, **Comparar regiões**, **Espaço do morador** e **Lupa**.
- Cards de população e oferta comercial, extraídos do `data/sample/distritos_v0.csv` **real**.
- Mapa interativo Leaflet com os pontos do CSV do Renan, filtros de região, categoria, fonte, confiança do Overture e busca por nome.
- Camada de **acesso por setor censitário** com 817 pontos representativos do CSV `setores_v0.csv` e distâncias até serviço Overture ≥ 0,75. **Não** são polígonos dos setores.
- Importação de polígonos distritais de arquivo **GeoJSON WGS84 EPSG:4326** por botão, com clique para selecionar distrito, ou leitura automática de `public/data/districts.geojson` quando disponível.
- Comparação de oferta por 10 mil habitantes entre Itaquera, Mooca e Tatuapé.
- Formulário de morador com validação, mensagens de confirmação/erro, **persistência de demonstração no localStorage** (somente região/categoria/importância), contagens agregadas por distrito/categoria e botão para limpar os registros. Não envia dados a outros usuários sem API.
- Interface da Lupa, com **respostas programadas e identificadas como demonstração**, ainda sem serviço de IA.

**Não implementado:** índice de oportunidade do JV, arquivo de limites distritais oficial no ZIP (a interface já aceita importação), chatbot generativo do Kevin, API FastAPI, persistência compartilhada dos relatos entre usuários (requer API), resultados reais de recomendação. Essas funcionalidades estão preparadas como próximos passos, mas não devem ser apresentadas como concluídas.

## Executar

Requer Node.js 20.19+ ou 22.12+, npm e internet na primeira instalação para buscar as dependências.

```bash
cd frontend
npm install
npm run dev
```

Abrir o endereço local impresso pelo Vite, geralmente `http://127.0.0.1:5173`.

Para preparar a versão de produção:

```bash
npm run build
npm run preview
```

## Atualizar dados a partir das amostras

O arquivo `src/data/demo.json` é **gerado** a partir dos CSVs originais do repositório, não contém números inventados.

Na raiz do repositório:

```bash
python frontend/scripts/generate_demo.py
```

O script lê quatro fontes em `data/sample/`: `distritos_v0.csv`, `estabelecimentos_v0.csv`, `setores_v0.csv`, `v0_metadata.json` e gera o arquivo de frontend. Códigos IBGE permanecem strings e as duas origens comerciais nunca são somadas.

## Limites da demonstração

- São três distritos prioritários para a navegação. Dados para 96 distritos existem no CSV, mas o mapa desta demo utiliza os pontos publicados na **amostra**.
- Os CSVs do ZIP não incluem polígonos GeoJSON: **os limites oficiais não são desenhados até importar um arquivo de malha confiável**. Os marcadores dos setores são pontos representativos, não contornos.
- A nova camada de acesso utiliza distâncias precomputadas da **Overture ≥ 0,75** para pontos representativos de setores. A métrica de população a até 1 km é uma **aproximação por setor** e não a localização individual de residentes. 
- Os filtros de confiança e de origem afetam os pontos desenhados, **não** os indicadores distritais já agregados pelo Renan, que permanecem em Overture ≥ 0,75.
- O CSV contém 410 registros de estabelecimentos, com possibilidade de duplicidade. A fonte e a confiança são apresentadas separadamente.
- O OSM pode conter subregistro; a amostra Overture não comprova funcionamento atual do estabelecimento.
- Para os indicadores de densidade exibidos, a seleção Overture utiliza o corte de confiança de 0,75.
- Os dados vieram das fontes Censo 2022, OSM e Overture segundo os metadados do pipeline. Não há cálculo de sucesso de negócios.
- O mapa utiliza tiles públicos do OpenStreetMap, o que requer internet e observância de seus termos de uso.
- Os registros do morador, enquanto não houver API, ficam no localStorage **apenas do navegador atual**, persistem após recarregar e podem ser apagados pelo botão. O comentário opcional não é persistido no modo local; com API configurada, ele poderá ser enviado para o servidor após validação e cuidados de privacidade.


## Etapa 2 — mapa e limites dos distritos (T03)

Ao abrir **Explorar territórios**:

1. Escolha **Itaquera**, **Mooca** ou **Tatuapé**, e **Farmácias** ou **Academias**.
2. Teste os filtros de **fonte** e **confiança** e pesquise um estabelecimento pelo nome.
3. Selecione **Acesso por setor** para visualizar os pontos representativos dos 817 setores da amostra, coloridos por distância em linha reta até o estabelecimento Overture ≥ 0,75 mais próximo: verde até 500 m, amarelo até 1 km, vermelho acima de 1 km, cinza sem distância disponível.
4. Leia as métricas da coluna direita. As quantidades de Overture e OSM são mostradas separadas, sem somar fontes.
5. Para carregar polígonos de distrito, use o botão **Importar limites (GeoJSON)** e selecione um GeoJSON `FeatureCollection` com `CD_DIST` / `district_code` (ou `NM_DIST`) e coordenadas longitude-latitude **EPSG:4326**. O arquivo permanece apenas nesta sessão do navegador. Alternativamente, armazene-o em `frontend/public/data/districts.geojson` para carregar automaticamente.

**Como produzir o arquivo GeoJSON com a malha do Renan:** se ele disponibilizar `SP_distritos_CD2022.gpkg` com campo `CD_DIST`, execute da raiz do repositório, no Python que já possui geopandas:

```powershell
python frontend/scripts/export_districts_geojson.py data/raw/ibge/SP_distritos_CD2022.gpkg
```

O script valida o código IBGE dos três distritos e converte a malha para EPSG:4326 antes da exportação. **Confirme a procedência e versão da malha com Renan**: caso a origem seja a união de setores, ela não deve ser descrita como malha oficial de distrito sem revisão. GeoJSON importado também precisa de origem comprovada antes de ser citado no relatório.

**Testes rápidos:**

- Os pontos exibidos devem variar por distrito/categoria/fonte/limiar de confiança; OSM não possui score de confiança e não é alterado por esse filtro.
- A camada setorial deve exibir círculos com popups de população e distância, independentemente da seleção de fonte dos estabelecimentos.
- A alteração de distrito deve centralizar o mapa; clique no polígono para filtrar quando GeoJSON for carregado.
- O mapa deve funcionar **sem GeoJSON** (com mensagem transparente de que não existem limites carregados).

## Integração com a equipe

A interface consome por enquanto um contrato de leitura em `src/data/adapter.js`. Em vez de fazer consultas SQL no navegador, proponha uma API Python (FastAPI) em `src/citizentech/app/` com respostas JSON.

**Renan (Dados):** endpoints para distritos, pontos e geometrias. Exemplo a combinar:

```text
GET /api/districts
GET /api/districts/{district_code}/indicators?category=pharmacy
GET /api/establishments?district_code=355030837&category=pharmacy
GET /api/districts/{district_code}/geometry
```

**JV (ML):** exemplo de contrato desejado:

```text
GET /api/opportunities?category=pharmacy&district_code=355030837
{
  "territory_id": "355030837",
  "business_category": "pharmacy",
  "opportunity_score": null,
  "opportunity_band": null,
  "explanation_factors": [],
  "data_quality": "not_ready",
  "limitations": ["Índice ainda não disponibilizado"]
}
```

Esses endpoints e JSON são **propostas de contrato**, não rotas existentes no ZIP. Quando a API existir, as funções de `adapter.js` devem fazer fetch para os serviços, com estados de carregamento, erro e ausência de informação.

**Kevin (Lupa):** propor `POST /api/lupa/chat` com `message`, `audience`, `context`, `source_indicators`, `warnings` e `status` no retorno. Não colocar chave do provedor de IA no frontend.

**Thiese (QA):** executar navegação e filtros, validar indicadores com CSV, conferir responsividade, privacidade e map attribution.

## Git

Trabalhe em branch própria, por exemplo:

```bash
git switch -c feat/frontend-react-talles
# copie/adicione apenas frontend/
git add frontend/
git commit -m "feat(frontend): adicionar interface inicial React do APOKET"
git push -u origin feat/frontend-react-talles
```

Abra Pull Request para revisão, sem alterar scripts do Renan. A pasta `frontend/node_modules` e `frontend/dist` já estão ignoradas em `frontend/.gitignore`.

## Etapa 3 — integração visual da Lupa (T06, preparação)

Esta etapa mantém os dados e o visual já aprovados. Funcionalidades:

- Botão **Fale com a Lupa** flutuante nas páginas (exceto na página dedicada, onde há um chat maior).
- Histórico compartilhado entre a janela flutuante e a página dedicada durante a sessão React.
- A Lupa recebe o **distrito** e a **categoria** selecionados no app; o painel mostra o contexto das próximas mensagens.
- Estados de investigação, resposta, aviso, erro de conexão, timeout (12 segundos), novo envio e limpeza da conversa.
- Modo **DEMO**, explicitamente rotulado, com respostas programadas (sem prometer IA ou recomendar negócios com dados insuficientes).
- Um cliente isolado em `src/services/lupa.js` para conectar o backend do Kevin posteriormente.

### Como executar no Windows

```powershell
cd frontend
npm.cmd install     # Apenas na primeira execução da nova pasta
npm.cmd run dev
```

O frontend continua funcionando **sem API**. Para testar as validações do adaptador:

```powershell
npm.cmd test
npm.cmd run build
```

### Integração futura com o Kevin (API ainda não implementada)

O cliente lê `VITE_LUPA_API_URL` da configuração do Vite. Por padrão, a variável está ausente e o sistema usa respostas programadas, sempre marcadas como DEMO. Quando o Kevin tiver um endpoint, crie `.env.local` em `frontend/` com a URL exata acordada, por exemplo:

```env
VITE_LUPA_API_URL=http://127.0.0.1:8000/api/lupa/chat
```

O endereço é **somente um exemplo de contrato**, não um serviço existente. Reinicie o Vite após mudar `.env.local`. Se o servidor usar outra rota, basta atualizar esta variável.

O frontend fará `POST` com JSON:

```json
{
  "message": "Fale sobre Itaquera",
  "audience": "empreendedor",
  "context": {
    "territory_id": "355030837",
    "territory_name": "Itaquera",
    "municipality": "São Paulo",
    "business_category": "pharmacy",
    "dataset_version": "v0",
    "is_sample": true
  },
  "source_indicators": {
    "population": 210960,
    "overture_count_confidence_075": 31,
    "overture_per_10000": 1.4694728858551382,
    "osm_count": 1
  },
  "warnings": ["...limitações das fontes..."]
}
```

Os valores acima **ilustram o contrato com campos reais da amostra**; no código são preenchidos a partir do distrito/categoria selecionados. `warnings` contém a lista de advertências sobre qualidade dos dados.

Formato mínimo esperado da resposta:

```json
{
  "status": "ok",
  "message": "Resposta fundamentada nos indicadores fornecidos.",
  "audience": "empreendedor",
  "context": {},
  "source_indicators": {},
  "warnings": ["Dados amostrais; não prevê faturamento."]
}
```

`status="error"` e `status="unavailable"` são tratados como falha e **nunca recebem uma resposta programada como se fosse resultado real da API**. Um erro de HTTP, JSON ou rede também aparece visivelmente na interface com botão de tentar novamente.

O backend deverá habilitar CORS para a origem `http://127.0.0.1:5173` (ou usar proxy no Vite, caso o grupo prefira). **Não usar chaves do provedor de IA no React nem em variáveis `VITE_*`**, pois elas ficam públicas no código entregue ao navegador. A autenticação com o provedor deve acontecer no backend.

### Checklist de validação

1. Em Visão geral, trocar distrito e categoria; abrir **Fale com a Lupa** e conferir contexto.
2. Perguntar "Fale sobre Itaquera" e verificar a explicação **programada** com número real da amostra.
3. Perguntar "Qual é a garantia de lucro?" e conferir que não há promessa de retorno.
4. Abrir a página completa e confirmar que o histórico é mantido.
5. Trocar distrito, fazer outra pergunta e conferir novo contexto.
6. Testar **Limpar conversa**; navegar entre páginas; testar fechar com Escape.
7. Quando houver API, conferir resposta válida, status indisponível, timeout e botão **Tentar novamente**.

**Limitações:** ainda não existe backend da Lupa, IA generativa ou classificação de recomendações do JV. O avatar "L" é provisório e pode ser substituído pela arte final do Kevin. A conversa fica em memória no navegador e não é persistida. Mensagens enviadas ao endpoint configurado serão transmitidas ao backend; não inclua dados pessoais sensíveis em testes.


## Etapa 4 — participação cidadã (T05)

Em **Espaço do morador** selecione distrito, categoria e importância; comentário é opcional até 300 caracteres. Clique **Registrar necessidade**.

**Sem API (padrão):** apenas `district_id`, `business_category` e `importance` são armazenados no `localStorage` do navegador atual (máximo 200 registros de teste). Comentário é validado, mas **não é salvo** no modo demonstração. Recarregue a página para ver se as contagens persistem, altere o distrito e marque **Ver todos os distritos**; use **Limpar registros de teste** para apagar. Não há envio ao PostgreSQL nem compartilhamento entre usuários. Nunca apresentar esses registros como pesquisa representativa ou feedback real da comunidade.

**Com API (integração futura a combinar com Renan/Thiese):** configure `VITE_FEEDBACK_API_URL=http://127.0.0.1:8000` em `frontend/.env.local`, reinicie o Vite e implemente os endpoints abaixo com CORS restrito ao frontend no ambiente de desenvolvimento:

```http
POST /api/feedback
Content-Type: application/json

{ "district_id": "355030837", "business_category": "pharmacy", "importance": "alta", "comment": "" }
```

Resposta esperada: HTTP `201 Created` ou outro código 2xx após persistir no banco.

```http
GET /api/feedback/summary
Content-Type: application/json

{ "items": [{ "district_id": "355030837", "business_category": "pharmacy", "total": 3, "alta": 2, "media": 1, "baixa": 0 }] }
```

Se a API for configurada mas estiver indisponível, o frontend **informa o erro**, sem gravar silenciosamente um registro local e sem confirmar sucesso. A API deve validar entrada, aplicar limite de requisições, sanitizar comentários, proteger contra abuso, definir retenção, evitar dados pessoais e agregar dados antes de publicação. Não exiba comentários pessoais no dashboard público.

Testes de código: `npm.cmd test` em `frontend/`; compilação `npm.cmd run build`.
