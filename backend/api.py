"""API do Agente Lupa (APOKET) com suporte completo ao Frontend React e ML v2."""

import uuid
from typing import Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from lupa_agent import ask_lupa

app = FastAPI(title="APOKET - Lupa Intelligence API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "APOKET Lupa API",
        "versao": "2.0.0",
        "schemas": ["core", "mart", "meta", "ml_v2"],
    }


@app.post("/chat")
@app.post("/api/lupa/chat")
def processar_chat(body: dict[str, Any]):
    pergunta = (body.get("message") or body.get("mensagem") or "").strip()
    if not pergunta:
        raise HTTPException(status_code=400, detail="A pergunta nao pode ser vazia.")

    sid = body.get("session_id") or str(uuid.uuid4())
    contexto = body.get("context") or {}
    indicadores = body.get("source_indicators") or {}
    audience = body.get("audience", "empreendedor")

    prompt_completo = pergunta
    if contexto:
        detalhes_ctx = []
        if contexto.get("territory_name"):
            detalhes_ctx.append(f"Distrito selecionado na tela: {contexto["territory_name"]}")
        if contexto.get("business_category"):
            detalhes_ctx.append(f"Categoria de negocio na tela: {contexto["business_category"]}")
        if detalhes_ctx:
            prompt_completo += f" [Contexto territorial: {", ".join(detalhes_ctx)}]"

    try:
        resposta = ask_lupa(prompt_completo, sid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    texto_resposta = resposta.get("resposta_texto", "")
    avisos_padrao = [
        "Estimativas de Machine Learning indicam prioridade de investigacao, nao probabilidade de lucro.",
        "A ausencia de registro comercial nao comprova ausencia do estabelecimento em campo.",
    ]
    lacunas = resposta.get("lacunas_de_dados") or []
    for lac in lacunas[:3]:
        avisos_padrao.append(f"Lacuna identificada: {lac}")

    return {
        "status": "ok",
        "message": texto_resposta,
        "warnings": avisos_padrao,
        "audience": audience,
        "context": contexto,
        "source_indicators": indicadores,
        "session_id": sid,
        "detalhes": {
            "fatos_consultados": resposta.get("fatos_consultados", []),
            "estimativas_modelo": resposta.get("estimativas_modelo", []),
            "perguntas_de_acompanhamento": resposta.get("perguntas_de_acompanhamento", []),
            "consultou_banco": resposta.get("consultou_banco", False),
        },
    }
