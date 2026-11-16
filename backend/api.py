"""API para o site chamar a Lupa.  Rode: uvicorn api:app --reload --port 8000"""

import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from lupa_agent import ask_lupa

app = FastAPI(title="APOKET - Lupa")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # em produção, restrinja ao domínio do seu site
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatIn(BaseModel):
    mensagem: str
    session_id: str | None = None  # o front guarda e reenvia para manter o histórico


@app.post("/chat")
def chat(body: ChatIn):
    sid = body.session_id or str(uuid.uuid4())
    try:
        return ask_lupa(body.mensagem, sid)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(e))
