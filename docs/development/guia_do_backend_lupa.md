# APOKET - Guia de Execução do Backend (API & Lupa Agent)

Este guia cobre os passos necessários para configurar, iniciar e testar exclusivamente o **backend** do APOKET (`api.py` e `lupa_agent.py`), focado na API FastAPI e no agente conversacional inteligente Lupa.

---

## 📁 Estrutura Esperada na Pasta `backend/`
Certifique-se de que os seguintes arquivos estão dentro da sua pasta `backend/`:
* `api.py` — Servidor FastAPI que expõe a rota `/chat` para comunicação com o front-end.
* `lupa_agent.py` — Agente LangGraph (Lupa) que conecta ao banco PostGIS, executa queries SQL seguras e formata respostas entre fatos e estimativas de ML.
* `.env` — Arquivo contendo as chaves de API e URL do banco de dados.
* `requirements.txt` — Lista de dependências do Python.

---

## ⚙️ Pré-requisitos
1. **Python 3.11+** instalado.
2. **Docker Desktop** instalado e aberto (para rodar o banco de dados PostgreSQL/PostGIS).

---

## 🚀 Passo a Passo para Executar

### 1. Entrar na pasta do backend
Abra o seu terminal (PowerShell) e navegue até a pasta do backend:
```powershell
cd backend
```

### 2. Criar e ativar o ambiente virtual
Se ainda não tiver um ambiente virtual criado dentro da pasta do backend, crie um:
```powershell
python -m venv .venv
```
Ative o ambiente virtual:
```powershell
.\.venv\Scripts\Activate
```

### 3. Instalar as dependências
Instale os pacotes necessários utilizando o arquivo `requirements.txt`:
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```
*(Caso prefira instalar manualmente os pacotes principais do agente e da API: `python -m pip install fastapi uvicorn langgraph langchain-core langchain-groq pydantic psycopg python-dotenv`)*

### 4. Configurar o arquivo `.env`
Abra ou crie o arquivo `.env` dentro da pasta `backend/` e configure as credenciais de acesso ao banco de dados e a chave da LLM (exemplo usando a **Groq**, que é gratuita):

```env
# Conexão com o banco PostgreSQL/PostGIS via Docker
DATABASE_URL=postgresql://apoket:apoket@localhost:5432/apoket

# Provedor de IA (groq, gemini ou ollama)
LUPA_PROVIDER=groq
GROQ_API_KEY=gsk_sua_chave_aqui_criada_na_groq
```

### 5. Iniciar o Banco de Dados (Docker)
Garanta que o container do banco PostgreSQL/PostGIS está rodando na sua máquina. Se o seu `docker-compose.yml` estiver na pasta raiz ou em `infra/`, suba-o pelo terminal na raiz do projeto ou via Docker Desktop.

### 6. Iniciar o Servidor da API
Com o ambiente virtual ativo e na pasta `backend/`, inicie a aplicação com o Uvicorn:
```powershell
uvicorn api:app --reload --port 8000
```

---

## 🧪 Como Testar a API

* **Documentação Interativa (Swagger UI):**
  Abra o seu navegador e acesse: [http://localhost:8000/docs](http://localhost:8000/docs)
  Lá você poderá testar diretamente a rota `POST /chat` preenchendo o corpo da requisição com uma mensagem de teste.

* **Exemplo de Corpo da Requisição (JSON) para `/chat`:**
  ```json
  {
    "mensagem": "Quais dados estão disponíveis no banco?",
    "session_id": "sessao-teste-1"
  }
  ```