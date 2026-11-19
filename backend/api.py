"""API do Agente Lupa (APOKET) com suporte completo ao Frontend React e ML v2."""

import uuid
import re
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import lupa_agent as lupa

app = FastAPI(title="APOKET - Lupa Intelligence API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_SID = re.compile(r"^[A-Za-z0-9_\-]{8,64}$")


@app.get("/")
@app.get("/api/lupa/health")
def health_check():
    out = {
        "status": "ok",
        "service": "APOKET Lupa API",
        "versao": "2.0.0",
        "provedor": lupa.PROVIDER,
        "modelo": lupa.MODEL_NAME,
        "schemas": ["core", "mart", "meta", "ml_v2"],
    }
    try:
        d = lupa._dados()
        out["dados"] = {"distritos": len(d.get("cl", []))}
    except Exception:
        pass
    return out


@app.get("/api/lupa/categorias")
def listar_categorias_endpoint(q: str | None = None):
    try:
        d = lupa._dados()
        catalogo = d.get("catalogo", {})
        resultado = []
        for nivel, cats in catalogo.items():
            for c in cats:
                if not q or q.casefold() in c.casefold():
                    resultado.append({"categoria": c, "nivel": nivel})
        return resultado
    except Exception:
        return [
            {"categoria": "gym", "nivel": "taxonomia"},
            {"categoria": "pharmacy", "nivel": "basica"},
            {"categoria": "restaurant", "nivel": "basica"},
            {"categoria": "personal_or_beauty_service", "nivel": "basica"}
        ]


@app.delete("/api/lupa/sessions/{session_id}")
def delete_session(session_id: str):
    if session_id and not _SID.match(session_id):
        raise HTTPException(400, "session_id invalido")
    lupa.reset_session(session_id)
    return {"status": "ok"}


@app.post("/chat")
@app.post("//api/lupa/chat")
@app.post("/api/lupa/chat")
def processar_chat(body: dict[str, Any]):
    pergunta = (body.get("message") or body.get("mensagem") or "").strip()
    if not pergunta:
        raise HTTPException(status_code=400, detail="A pergunta nao pode ser vazia.")

    sid = body.get("session_id") if body.get("session_id") and _SID.match(str(body.get("session_id"))) else str(uuid.uuid4())
    contexto = body.get("context") or body.get("contexto") or {}
    indicadores = body.get("source_indicators") or {}
    audience = body.get("audience") or contexto.get("objetivo") or "empreendedor"

    regiao = contexto.get("regiao_desejada") or contexto.get("distrito_nome") or body.get("regiao_desejada")
    categoria = contexto.get("business_category") or contexto.get("categoria") or body.get("categoria")
    investimento = body.get("valor_investimento") or contexto.get("valor_investimento")

    ctx_interno = {}
    if regiao:
        ctx_interno["regiao_desejada"] = regiao
    if categoria:
        ctx_interno["categoria"] = categoria
    if investimento is not None:
        ctx_interno["valor_investimento"] = float(investimento)

    try:
        resposta = lupa.ask_lupa(pergunta, sid, ctx_interno or None)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    texto_resposta = resposta.get("resposta_texto", "")
    avisos_padrao = [
        "Estimativas de Machine Learning indicam prioridade de investigacao, nao probabilidade de lucro.",
        "A ausencia de registro comercial nao comprova ausencia do estabelecimento em campo.",
    ]

    return {
        "status": "ok",
        "message": texto_resposta,
        "warnings": avisos_padrao,
        "audience": audience,
        "context": contexto,
        "source_indicators": indicadores,
        "session_id": sid,
        "detalhes": {
            "recomendacao": resposta.get("recomendacao"),
            "alternativas": resposta.get("alternativas", []),
            "ranking": resposta.get("ranking", []),
            "perguntas_de_acompanhamento": resposta.get("perguntas_de_acompanhamento", []),
            "slots": resposta.get("slots", {}),
            "metadados": resposta.get("metadados", {}),
        },
    }
