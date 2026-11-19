# APOKET | Contratos de API (Backend e Lupa)
**Versão:** 2.1.0 | **Data:** 17/11/2026

## 1. Endpoints Ativos (`backend/api.py`)
- `GET /` e `GET /api/lupa/health`: Healthcheck detalhado. Retorna status, provedor LLM, modelo e contagem de distritos.
- `GET /api/lupa/categorias`: Lista o catálogo de categorias comerciais válidas (aceita query param `?q=...`).
- `DELETE /api/lupa/sessions/{session_id}`: Reseta o histórico de conversação da sessão.
- `POST /api/lupa/chat` e `POST /chat`: Rota principal do agente Lupa.

## 2. Contrato de Entrada (POST /api/lupa/chat)
- Suporta polimorfismo (`mensagem`/`message`, `contexto`/`context`).
- `valor_investimento` só é preenchido se explicitamente informado pelo usuário (sem defaults inventados).
