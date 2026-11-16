# APOKET | Infraestrutura, Segurança e Entrega

**Projeto:** FIAP Global Solution 2026.2 | CitizenTech  
**Área:** DevOps, Infraestrutura, Segurança da Informação e Garantia de Qualidade (QA)  
**Versão Operacional:** 2.0.0 Consolidada

---

## 1. Visão Geral da Infraestrutura

O ecossistema do **APOKET** é estruturado sobre componentes modulares, conteinerizados e reprodutíveis, permitindo que a solução rode com consistência tanto em ambientes de desenvolvimento local quanto em esteiras de homologação.

### 1.1. Topologia de Serviços

```text
                           +------------------------+
                           |  Navegador do Usuário  |
                           +------------------------+
                                       │
                     HTTP / 5173       │      HTTP / 8000
                     (Static/Vite)     │      (REST API / JSON)
                                       ▼
                   ┌───────────────────────────────────────┐
                   │    Frontend React 18 (Vite + Leaflet) │
                   └───────────────────┬───────────────────┘
                                       │
                                       │ POST /api/lupa/chat
                                       ▼
                   ┌───────────────────────────────────────┐
                   │  Backend FastAPI (Agente Lupa)        │
                   └───────────────────┬───────────────────┘
                                       │
                    TCP 5433/5432      │ libpq (psycopg 3 / SQL)
                    (Read-Only Safe)   ▼
                   ┌───────────────────────────────────────┐
                   │  Container Docker apoket-db           │
                   │  PostgreSQL 17 + PostGIS 3.7          │
                   │  Schemas: core | mart | meta          │
                   └───────────────────────────────────────┘
```

---

## 2. Banco de Dados e Serviços Conteinerizados

### 2.1. Configuração do Docker Compose

O banco de dados relacional e geoespacial opera isolado no container `apoket-db`:

- **Imagem Base:** `postgis/postgis:17-3.5` (otimizada para arquiteturas arm64 e x86_64).
- **Mapeamento de Portas:** `127.0.0.1:5433 -> 5432` (evita conflitos com instâncias locais do PostgreSQL na porta 5432).
- **Healthcheck Automatizado:** `pg_isready -U apoket -d apoket` com intervalo de 10s.

### 2.2. Schemas e Migrações SQL

O banco é governado por um pipeline determinístico de **10 migrações SQL** versionadas em `sql/migrations/`:

| Migração | Objeto / Finalidade                                                              | Schema                 |
| :------- | :------------------------------------------------------------------------------- | :--------------------- |
| `001`    | Habilitação da extensão PostGIS e criação dos schemas                            | `core`, `mart`, `meta` |
| `002`    | Tabelas de ingestão de distritos, setores censitários e IPVS                     | `core`                 |
| `003`    | Tabelas históricas do ObservaSampa (indicadores e variáveis)                     | `core`                 |
| `004`    | Carga de geometrias oficiais dos 96 distritos de SP (EPSG:4326 / 31983)          | `core`                 |
| `005`    | Geometrias e população dos 27.301 setores censitários do IBGE                    | `core`                 |
| `006`    | Pontos de interesse georreferenciados do Overture Maps (752.345 POIs)            | `core`                 |
| `007`    | Consolidação conservadora e cálculo de oferta comercial geral e por categoria    | `mart`                 |
| `008`    | Função geoespacial `mart.buscar_concorrentes(...)` por raio e confiança          | `mart`                 |
| `009`    | Tabela `core.renda_distritos_ibge` e view `mart.perfil_socioeconomico_distritos` | `core`, `mart`         |
| `010`    | Função de diagnóstico `mart.comparar_oferta_comercial(...)` vs média municipal   | `mart`                 |

---

## 3. Diretrizes de Segurança da Informação

O projeto implementa princípios de **Segurança por Padrão (Security by Default)** e conformidade com a LGPD:

1. **Prevenção de Injeção SQL e Defesa em Profundidade:**
   - As consultas executadas pela IA são pré-validadas por analisador léxico (`re.compile`), rejeitando ativamente qualquer instrução diferente de `SELECT` ou `WITH`.
   - Palavras-chave destrutivas (`DROP`, `DELETE`, `ALTER`, `TRUNCATE`, `INSERT`, `COPY`, `PG_SLEEP`) disparam exceção imediata.
   - Toda sessão aberta pelo agente executa `SET TRANSACTION READ ONLY`.
   - Limite rígido de tempo de execução com `SET LOCAL statement_timeout = 15000` (15s).
2. **Gestão de Segredos e Chaves de API:**
   - Nenhuma credencial reside no código-fonte ou no frontend.
   - As chaves de LLM (`GROQ_API_KEY`, `GOOGLE_API_KEY`) e senhas do banco são carregadas exclusivamente no servidor via arquivo `backend/.env`.
   - O arquivo `.gitignore` bloqueia a submissão acidental de `.env`, `.env.local` e chaves privadas.
3. **Privacidade e Proteção de Dados Pessoais (LGPD):**
   - Os dados demográficos do IBGE e do IPVS são estritamente agregados por setores censitários ou distritos, impedindo qualquer reidentificação individual de cidadãos.
   - O formulário do **Espaço do Morador** não coleta CPF, e-mail obrigatório ou dados biométricos; os registros são armazenados localmente e agregados por território.
4. **Isolamento de Sessões Conversacionais:**
   - As conversas da Lupa utilizam identificadores pseudoaleatórios (`session_id`), impedindo vazamento de histórico entre diferentes abas ou usuários.

---

## 4. Garantia de Qualidade e Suíte de Testes Automatizados

O sistema conta com **54 testes automatizados** distribuídos entre testes de backend/dados/ML e testes de frontend, garantindo que nenhuma alteração quebre os contratos estabelecidos.

### 4.1. Testes de Backend e Machine Learning (Python / pytest)

- **Comando:** `pytest -v`
- **Total de Testes:** 47 (46 aprovados, 1 opcional com Docker)
- **Escopo Coberto:**
  - `test_build_v0.py`: Validação de atribuição espacial ponto-em-polígono, invariantes de contagem do Overture e reparo de geometrias inválidas.
  - `test_migrations.py`: Idempotência das migrações SQL 001-010 e integridade do PostGIS.
  - `test_mart_funcoes.py`: Comportamento das funções espaciais `mart.buscar_concorrentes` e `mart.comparar_oferta_comercial`.
  - `test_segmentar_distritos.py`: Estabilidade matemática do algoritmo K-Means e preservação de valores nulos sem imputação arbitrária.
  - `test_apoket_entrega_v2.py`: Integridade dos 96 distritos, inferência do recomendador de ML v2 e validação de nomes distritais.

### 4.2. Testes de Interface e Contratos (Node.js / node --test)

- **Comando:** `cd frontend && npm test`
- **Total de Testes:** 8 (8 aprovados, 0 falhas)
- **Escopo Coberto:**
  - `lupa.test.js`: Validação dos contratos de payload de envio e recepção da Lupa, rejeição de requisições malformadas e aderência às regras de cautela.
  - `feedback.test.js`: Validação de preenchimento, agregação distrital e persistência do Espaço do Morador.

---

## 5. Guia Rápido de Reprodução de Ponta a Ponta

Para inicializar a solução completa em uma máquina limpa:

### Passo 1: Subir o Banco PostGIS (Docker)

```bash
docker compose -f infra/docker-compose.yml up -d
```

### Passo 2: Inicializar o Backend e Agente Lupa

```bash
# Em um novo terminal:
cd backend
source ../.venv/bin/activate  # ou .venv\\Scripts\\activate no Windows
uvicorn api:app --reload --port 8000
```

### Passo 3: Inicializar a Aplicação Web Frontend

```bash
# Em outro terminal:
cd frontend
npm install
npm run dev
```

Acesse no navegador: **`http://localhost:5173`** para explorar os distritos, navegar no mapa territorial e conversar com a Lupa em tempo real.
