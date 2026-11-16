# APOKET | Agente Inteligente Lupa

**Projeto:** FIAP Global Solution 2026.2 | CitizenTech  
**Área:** Inteligência Artificial, Agentes Conversacionais e Integração Territorial  
**Versão Operacional:** 2.0.0 (LangGraph + FastAPI + PostGIS + ML v2)

---

## 1. Visão Geral

A **Lupa** é o agente conversacional de inteligência territorial da plataforma APOKET. Seu propósito fundamental é democratizar o acesso e a interpretação de indicadores socioeconômicos, demográficos e comerciais do município de São Paulo para pequenos e médios empreendedores, associações de bairro e pesquisadores locais.

Ao contrário de assistentes genéricos, a Lupa opera sob o princípio de **auditoria e fundamentação em evidências territoriais**:

- **O que ela faz:** Consulta dados estruturados diretamente no banco relacional PostgreSQL/PostGIS, inspeciona diagnósticos analíticos de Machine Learning (agrupamento distrital e lacunas de oferta), calcula distâncias geodésicas de concorrentes e contextualiza limitações metodológicas.
- **O que ela NÃO faz:** Não inventa números, não garante faturamento ou retorno comercial, não extrapola demanda de consumo a partir de densidade e nunca converte a ausência de dados (`NULL`) em zero.

---

## 2. Objetivos e Capacidades Implementadas

A Lupa foi construída para atender a sete capacidades essenciais:

1. **Interpretação Demográfica e de Renda:** Apresenta dados censitários oficiais do IBGE (Censo 2022) e rendimento médio mensal dos responsáveis por domicílio (`V06004`).
2. **Avaliação de Vulnerabilidade Territorial:** Identifica a classificação dos 6 grupos do IPVS (Fundação Seade) e calcula a proporção de população residente em áreas de vulnerabilidade alta ou muito alta.
3. **Mapeamento de Oferta Comercial e Concorrência:** Consulta pontos consolidados do Overture Maps (`mart.pontos_overture_consolidados`), separando contagens de confiança alta ($\ge 0{,}7$) e oferta por 10 mil habitantes.
4. **Integração com Machine Learning v2:** Explica o perfil dos distritos segundo o modelo vencedor K-Means (experimento C do JV: 2 clusters) e executa triagens de lacunas de mercado via `apoket_ml_v2.recomendar()`.
5. **Comparação Territorial Distrito a Distrito:** Confronta indicadores estruturais de duas ou mais regiões administrativas sem estabelecer hierarquias simplistas ou juízos de valor subjetivos.
6. **Competitividade Espacial Local:** Analisa raios geodésicos acumulados de 500 m, 1 km e 2 km no PostGIS, reportando a distância ao concorrente mais próximo e a densidade local.
7. **Separação Epistêmica Explícita:** Isola categoricamente **Fatos Observados** (leituras do PostGIS) de **Estimativas de Modelos** (saídas estatísticas de clustering e priorização comercial).

---

## 3. Arquitetura do Agente (LangGraph StateGraph)

A Lupa implementa uma máquina de estados finita sobre o framework **LangGraph** (LangChain Core), operando sob padrão determinístico e auditável.

### 3.1. Topologia do Grafo Conversacional

```text
               +-------------------+
               |       START       |
               +-------------------+
                         │
                         ▼
               +-------------------+
               |    router_node    |
               +-------------------+
                         │
         ┌───────────────┴───────────────┐
   (needs_data=True)             (needs_data=False)
         │                               │
         ▼                               │
+-------------------+                    │
|  data_agent_node  |◄───┐               │
+-------------------+    │               │
         │               │               │
   (Tool Calls?)         │               │
     ├── Sim ──► +-------------+         │
     │           | ToolNode    |─────────┘
     │           | (Execution) |
     └── Não     +-------------+
         │
         ▼
+-------------------+
|   composer_node   |◄───────────────────┘
+-------------------+
         │
         ▼
+-------------------+
|        END        |
+-------------------+
```

### 3.2. Descrição dos Nós do Grafo

- **`router_node`:** Analisa a intenção da mensagem e o histórico de conversação. Se a solicitação demandar indicadores estatísticos, distâncias espaciais ou recortes territoriais, ativa `needs_data = True`. Perguntas conceituais ou saudações seguem direto para o `composer_node`.
- **`data_agent_node` (ReAct Loop):** Agente autônomo de raciocínio e ação. Avalia as evidências pendentes, invoca as ferramentas necessárias, interpreta o retorno das tabelas e repete o ciclo (até o limite de recursão) até acumular fundamentação suficiente.
- **`ToolNode`:** Executa a chamada física às ferramentas Python/SQL sob isolamento transacional estrito.
- **`composer_node`:** Sintetiza a resposta final estruturada (schema `LupaAnswer`), segregando fatos, estimativas, lacunas de dados e sugestões de acompanhamento em Markdown legível.
- **Checkpointer (`MemorySaver`):** Preserva o histórico conversacional indexado pelo `session_id`, permitindo investigações contínuas e perguntas de aprofundamento.

---

## 4. Provedores de Linguagem e Configuração

A Lupa foi desenhada para operar **100% com provedores gratuitos**, sem custos de inferência ou barreiras de licenciamento para a entrega acadêmica.

| Provedor           | Modelo Padrão                                      | Variável de Ambiente | Origem da Credencial                  |
| :----------------- | :------------------------------------------------- | :------------------- | :------------------------------------ |
| **Groq (Padrão)**  | `openai/gpt-oss-120b` ou `llama-3.3-70b-versatile` | `GROQ_API_KEY`       | console.groq.com/keys (Gratuito)      |
| **Google Gemini**  | `gemini-2.5-flash`                                 | `GOOGLE_API_KEY`     | aistudio.google.com/apikey (Gratuito) |
| **Ollama (Local)** | `qwen2.5:7b`                                       | Nenhuma (Localhost)  | ollama.com (Execução offline no PC)   |

### Parâmetros de Inferência

- **Temperature:** `0.0` (determinismo analítico; mitiga alucinações).
- **Max Tokens:** `4096`.
- **Statement Timeout (SQL):** `15.000 ms` (15 segundos de limite máximo por consulta ao banco).

---

## 5. Ferramentas Integradas (Tools)

O agente dispõe de três ferramentas especializadas:

### 5.1. `descrever_esquema`

- **Finalidade:** Permite ao LLM inspecionar tabelas, colunas, tipos e comentários antes de montar consultas SQL, evitando erros de sintaxe.
- **Entrada:** `tabela: Optional[str]` (ex.: `"mart.perfil_socioeconomico_distritos"`).
- **Esquemas Liberados:** `core`, `mart`, `meta`, `public`, `analytics`, `ml`.

### 5.2. `consultar_sql`

- **Finalidade:** Executa consultas somente-leitura (`SELECT` / `WITH`) diretamente no banco relacional PostgreSQL/PostGIS.
- **Entrada:** `query: str`, `finalidade: str`.
- **Saída:** JSON estruturado contendo linhas retornadas (máximo 200), flag de truncamento, metadados de execução e contagem de valores nulos por coluna.
- **Classificação:** Se as tabelas consultadas pertencerem a modelos analíticos, a consulta é registrada como `estimativa_modelo_ml`; caso contrário, é carimbada como `fato_consultado`.

### 5.3. `consultar_ml_territorial`

- **Finalidade:** Interface direta com o algoritmo de Machine Learning v2 do APOKET (`src/citizentech/ml/apoket_ml_v2.py`).
- **Entrada:** `categoria: str`, `nivel: str` (`"taxonomia"` ou `"basica"`), `distrito: Optional[str]`.
- **Processamento:** Executa `apoket_ml_v2.recomendar()`, calculando a lacuna relativa de oferta comercial (peso 56,25%) e a densidade populacional censitária (peso 43,75%).
- **Saída:** Score de prioridade de investigação (0 a 100), taxa local por 10 mil habitantes, média de referência municipal e ressalvas metodológicas do modelo.

---

## 6. API FastAPI e Contrato de Integração

O backend é disponibilizado através do servidor Uvicorn/FastAPI em `backend/api.py`.

### 6.1. Endpoints

| Método | Endpoint         | Finalidade                                             | Formato de Retorno                        |
| :----- | :--------------- | :----------------------------------------------------- | :---------------------------------------- |
| `GET`  | `/`              | Health check e diagnóstico dos esquemas ativos         | `{"status": "ok", "versao": "2.0.0"}`     |
| `POST` | `/chat`          | Rota direta para consultas conversacionais             | Objeto compatível com `parseLupaResponse` |
| `POST` | `/api/lupa/chat` | Rota oficial consumida pelo Frontend React (`lupa.js`) | Objeto compatível com `parseLupaResponse` |

### 6.2. Contrato de Entrada (Payload Enviado pelo Frontend)

```json
{
  "message": "Qual a oferta de academias em Cidade Tiradentes e qual a recomendacao do ML?",
  "session_id": "sessao-usr-1049",
  "audience": "empreendedor",
  "context": {
    "territory_id": "355030823",
    "territory_name": "Cidade Tiradentes",
    "municipality": "São Paulo",
    "business_category": "gym",
    "dataset_version": "v1",
    "is_sample": false
  },
  "source_indicators": {
    "population": 211513,
    "overture_count_confidence_075": 16,
    "overture_per_10000": 0.756
  }
}
```

### 6.3. Contrato de Saída (Payload Devolvido pela API)

```json
{
  "status": "ok",
  "message": "### O que os dados mostram (fatos consultados)\\nSegundo o Censo 2022 do IBGE, **Cidade Tiradentes** possui 211.513 habitantes...\\n\\n### O que o modelo estima (estimativas)\\nO modelo de Machine Learning v2 (K-Means) classifica o distrito no **Cluster 0**...\\n\\n### Limitações e lacunas\\nO mapeamento Overture pode não registrar estabelecimentos informais...",
  "warnings": [
    "Estimativas de Machine Learning indicam prioridade de investigação, não probabilidade de lucro.",
    "A ausência de registro comercial não comprova ausência do estabelecimento em campo."
  ],
  "audience": "empreendedor",
  "context": {
    "territory_id": "355030823",
    "territory_name": "Cidade Tiradentes"
  },
  "source_indicators": {
    "population": 211513
  },
  "session_id": "sessao-usr-1049",
  "detalhes": {
    "fatos_consultados": [
      {
        "indicador": "populacao_censo_2022",
        "valor": "211513",
        "unidade": "habitantes",
        "periodo": "2022",
        "fonte": "IBGE"
      }
    ],
    "estimativas_modelo": [
      {
        "modelo": "apoket_ml_v2_kmeans",
        "descricao": "Cluster 0: vulnerabilidade social elevada e menor saturação comercial mapeada",
        "valor": "Cluster 0",
        "ressalvas": "Classificação estatística exploratória."
      }
    ],
    "perguntas_de_acompanhamento": [
      "Qual o rendimento médio do responsável em Cidade Tiradentes?",
      "Quantas farmácias de alta confiança existem na região?"
    ],
    "consultou_banco": true
  }
}
```

---

## 7. Segurança, Confiabilidade e Governança

1. **Prevenção contra SQL Injection e Comandos Destrutivos:**
   - A função `_validate_sql()` sanitiza as queries com expressões regulares bloqueando comandos perigosos (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, `GRANT`, `COPY`, `PG_SLEEP`, etc.).
   - Múltiplas instruções separadas por ponto-e-vírgula (`;`) são ativamente rejeitadas.
   - Toda execução é executada sob transação `SET TRANSACTION READ ONLY`.
2. **Controle de Escopo e Timeout:**
   - As consultas são restritas estritamente aos esquemas analíticos (`core`, `mart`, `meta`).
   - `statement_timeout` forçado em nível de sessão (15 segundos), impedindo sobrecarga no banco.
3. **Isolamento de Credenciais:**
   - Nenhuma credencial de banco de dados ou chave de API reside no cliente web ou em código versionado. Ficam armazenadas exclusivamente no arquivo `.env` do backend.
4. **Isolamento de Sessão:**
   - Cada thread conversacional é isolada por UUID (`session_id`), garantindo que usuários distintos não compartilhem contextos de consulta.

---

## 8. Como Executar e Validar

### 8.1. Pré-requisitos

- PostgreSQL/PostGIS rodando via Docker (`docker-compose up -d apoket-db`).
- Arquivo `backend/.env` configurado com `DATABASE_URL` e `GROQ_API_KEY`.

### 8.2. Inicialização do Servidor

```bash
cd backend
uvicorn api:app --reload --port 8000
```

### 8.3. Verificação Interativa

- **Swagger UI:** Acessar `http://localhost:8000/docs` para inspecionar schemas e realizar requisições de teste interativas no endpoint `/api/lupa/chat`.
- **Healthcheck:** `curl http://localhost:8000/` deve retornar status `"ok"`.
