"""
API da Lupa para o front (React/Vite).
Rodar:  uvicorn api:app --reload --port 8000     (docs: http://localhost:8000/docs)

POST   /api/lupa/chat              -> conversa (JSON estruturado)
GET    /api/lupa/health            -> status do agente/modelo
DELETE /api/lupa/sessions/{id}     -> limpa o histórico da sessão
"""
import os
import re
import threading
import uuid
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

import lupa_agent as lupa

app = FastAPI(title="APOKET - Lupa", version="2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

_TEXT = re.compile(r"^[\w\s\-/&,.()À-ÿ]{1,80}$")
_SID = re.compile(r"^[A-Za-z0-9_\-]{8,64}$")
_BUSY: set[str] = set()      # sessões em processamento (evita requisições duplicadas)
_BUSY_LOCK = threading.Lock()


class ContextoTerritorial(BaseModel):
    """Contexto enviado pelo front. Só campos conhecidos, validados (sanitização)."""
    model_config = {"extra": "ignore"}
    objetivo: Optional[str] = Field(None, pattern="^(empreender|morador)$")
    categoria: Optional[str] = None
    distrito_cd: Optional[str] = Field(None, pattern=r"^\d{1,12}$")
    distrito_nome: Optional[str] = None
    distrito_comparacao_cd: Optional[str] = Field(None, pattern=r"^\d{1,12}$")
    distrito_comparacao_nome: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-24.2, le=-23.2)    # recorte: município de SP
    longitude: Optional[float] = Field(None, ge=-47.0, le=-46.2)

    @field_validator("categoria", "distrito_nome", "distrito_comparacao_nome")
    @classmethod
    def _txt(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not _TEXT.match(v):
            raise ValueError("texto inválido")
        return v


class ChatIn(BaseModel):
    """Campos que o front envia a cada mensagem (todos opcionais, exceto `mensagem`)."""
    mensagem: str = Field(min_length=1, max_length=2000)
    categoria: Optional[str] = None             # tipo de negócio/imóvel: "academia", "farmácia"...
    regiao_desejada: Optional[str] = None       # "zona leste", "Itaquera" ou "sem preferência"
    valor_investimento: Optional[float] = Field(None, ge=0, le=1e9)   # em R$
    session_id: Optional[str] = None
    contexto: Optional[ContextoTerritorial] = None   # extras (clique no mapa etc.)

    @field_validator("categoria", "regiao_desejada")
    @classmethod
    def _txt(cls, v):
        if v is None or not v.strip():
            return None
        v = v.strip()
        if not _TEXT.match(v):
            raise ValueError("texto inválido")
        return v


@app.get("/api/lupa/health")
def health():
    out = {"status": "ok", "provedor": lupa.PROVIDER, "modelo": lupa.MODEL_NAME, "raiz_detectada": str(lupa.ROOT)}
    try:
        d = lupa._dados()
        cp, op = d["arquivos"]
        out["dados"] = {"clusters": str(cp), "oferta": str(op), "distritos": len(d["cl"]),
                        "categorias_validas": {k: len(v) for k, v in d["catalogo"].items()},
                        "distritos_sem_zona": d["cl"].loc[d["cl"].zona.isna(), "nm_dist"].tolist()}
    except Exception as e:  # noqa: BLE001
        out["status"] = "sem_dados"
        out["dados"] = {"erro": str(e)}
    return out


@app.get("/api/lupa/categorias")
def categorias(q: Optional[str] = None):
    """Lista categorias válidas (para autocomplete no front). Ex.: /api/lupa/categorias?q=pad"""
    try:
        return lupa.listar_categorias(q)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(503, f"Dados indisponíveis: {e}")


@app.post("/api/lupa/chat")
def chat(body: ChatIn):
    sid = body.session_id if body.session_id and _SID.match(body.session_id) else uuid.uuid4().hex
    ctx = body.contexto.model_dump(exclude_none=True) if body.contexto else {}
    for k in ("categoria", "regiao_desejada", "valor_investimento"):   # só o que foi enviado
        if getattr(body, k) is not None:
            ctx[k] = getattr(body, k)
    with _BUSY_LOCK:
        if sid in _BUSY:
            raise HTTPException(429, "Ainda estou respondendo a sua mensagem anterior. Aguarde um instante.")
        _BUSY.add(sid)
    try:
        return lupa.ask_lupa(body.mensagem.strip(), sid, ctx or None)
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        if lupa._is_rate_limit(e):
            m = re.search(r"try again in ([\d.]+\s*(?:ms|s|m))", msg)
            espera = f" Tente de novo em ~{m.group(1)}." if m else " Tente de novo em ~1 minuto."
            raise HTTPException(429, "Limite do plano gratuito do modelo atingido." + espera)
        if "connection" in msg.lower() or "timeout" in msg.lower() or "timed out" in msg.lower():
            raise HTTPException(502, "Não foi possível falar com o modelo de linguagem.")
        raise HTTPException(500, f"Erro interno da Lupa: {msg[:300]}")
    finally:
        with _BUSY_LOCK:
            _BUSY.discard(sid)


@app.delete("/api/lupa/sessions/{session_id}")
def delete_session(session_id: str):
    if not _SID.match(session_id):
        raise HTTPException(400, "session_id inválido")
    lupa.reset_session(session_id)
    return {"status": "ok"}