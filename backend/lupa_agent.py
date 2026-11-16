"""
Lupa - Agente de inteligência territorial do projeto APOKET (São Paulo)

Arquitetura (LangGraph):

    START -> router --(precisa de dados?)--> data_agent <-> tools (loop ReAct)
                |                                 |
                +--(não precisa)------------------+--> composer -> END

- router:      interpreta a intenção e decide se é preciso consultar o banco.
- data_agent:  agente ReAct (raciocina -> chama ferramenta SQL -> observa -> repete).
- tools:       consulta SQL somente-leitura no PostgreSQL/PostGIS + descoberta de esquema.
- composer:    gera a resposta final estruturada, separando FATOS de ESTIMATIVAS.

O histórico fica no checkpointer (thread_id = id da sessão), permitindo perguntas
de acompanhamento.
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal, Optional, TypedDict

import psycopg
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.types import Command

# --------------------------------------------------------------------------- #
# Configuração
# --------------------------------------------------------------------------- #
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/apoket")
MAX_ROWS = int(os.getenv("LUPA_MAX_ROWS", "200"))
STATEMENT_TIMEOUT_MS = int(os.getenv("LUPA_SQL_TIMEOUT_MS", "15000"))
# Tabelas/views geradas pelos modelos de ML começam com este prefixo (ajuste ao seu banco)
ML_TABLE_PREFIX = os.getenv("LUPA_ML_PREFIX", "ml_")
# Esquemas liberados para consulta
ALLOWED_SCHEMAS = tuple(os.getenv("LUPA_SCHEMAS", "core,mart,meta,public,analytics,ml").split(","))

# --- Provedor de LLM (100% gratuito) ---------------------------------------
# LUPA_PROVIDER = groq (padrão) | gemini | ollama
#   groq   -> GROQ_API_KEY    (grátis, sem cartão: console.groq.com/keys)
#   gemini -> GOOGLE_API_KEY  (grátis, sem cartão: aistudio.google.com/apikey)
#   ollama -> sem chave; roda local no seu PC (ollama.com)
try:
    from pathlib import Path

    from dotenv import load_dotenv

    load_dotenv(Path(__file__).with_name(".env"))
    load_dotenv()  # também procura .env no diretório atual
except ImportError:
    pass  # python-dotenv é opcional

# Variáveis definidas porém vazias causam erros estranhos de autenticação: descarta.
for _var in ("GROQ_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY"):
    if _var in os.environ and not os.environ[_var].strip():
        del os.environ[_var]

PROVIDER = os.getenv("LUPA_PROVIDER", "groq").lower()
# Os nomes de modelo gratuitos mudam com frequência: se der "model not found",
# defina LUPA_MODEL no .env com um modelo listado no painel do provedor.
DEFAULT_MODELS = {
    "groq": "openai/gpt-oss-120b",
    "gemini": "gemini-2.5-flash",
    "ollama": "qwen2.5:7b",
}
MODEL_NAME = os.getenv("LUPA_MODEL", DEFAULT_MODELS.get(PROVIDER, ""))


def _require_key(var: str, url: str) -> str:
    key = os.getenv(var)
    if not key:
        raise RuntimeError(
            f"{var} não encontrada. Crie um arquivo .env ao lado de lupa_agent.py com:\n"
            f"{var}=sua_chave\n(chave gratuita em {url})"
        )
    return key


def build_llm():
    if PROVIDER == "groq":
        from langchain_groq import ChatGroq

        _require_key("GROQ_API_KEY", "https://console.groq.com/keys")
        return ChatGroq(model=MODEL_NAME, temperature=0, max_tokens=4096)
    if PROVIDER == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        key = _require_key("GOOGLE_API_KEY", "https://aistudio.google.com/apikey")
        return ChatGoogleGenerativeAI(model=MODEL_NAME, google_api_key=key)
    if PROVIDER == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(model=MODEL_NAME, temperature=0)
    raise RuntimeError("LUPA_PROVIDER inválido. Use: groq, gemini ou ollama.")


llm = build_llm()


def _text(msg) -> str:
    """Extrai texto de uma mensagem (alguns provedores devolvem lista de blocos)."""
    c = msg.content
    if isinstance(c, str):
        return c
    return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in c)


# --------------------------------------------------------------------------- #
# Estado
# --------------------------------------------------------------------------- #
def _merge_queries(current: list[dict], new: Optional[list[dict]]) -> list[dict]:
    """Acumula metadados de consultas; `None` zera (início de cada turno)."""
    if new is None:
        return []
    return (current or []) + new


class LupaState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    needs_data: bool
    queries: Annotated[list[dict], _merge_queries]
    response: dict


# --------------------------------------------------------------------------- #
# Ferramentas (SQL somente-leitura)
# --------------------------------------------------------------------------- #
_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|copy|call|do|"
    r"vacuum|refresh|merge|set|pg_sleep|pg_read_file|lo_import|lo_export)\b",
    re.IGNORECASE,
)


def _validate_sql(sql: str) -> str:
    cleaned = sql.strip().rstrip(";").strip()
    if ";" in cleaned:
        raise ValueError("Apenas uma instrução SQL por chamada.")
    if not re.match(r"^(select|with)\b", cleaned, re.IGNORECASE):
        raise ValueError("Somente consultas SELECT/WITH são permitidas.")
    if _FORBIDDEN.search(cleaned):
        raise ValueError("A consulta contém comandos não permitidos (somente leitura).")
    return cleaned


def _json_default(o: Any):
    if isinstance(o, (Decimal,)):
        return float(o)
    if isinstance(o, (datetime, date)):
        return o.isoformat()
    if isinstance(o, (bytes, memoryview)):
        return "<binário>"
    return str(o)


def _tables_in(sql: str) -> list[str]:
    return sorted(set(re.findall(r"\b(?:from|join)\s+([a-zA-Z_][\w\.]*)", sql, re.IGNORECASE)))


def _connect():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, autocommit=False)


@tool
def descrever_esquema(
    tool_call_id: Annotated[str, InjectedToolCallId],
    tabela: Optional[str] = None,
) -> Command:
    """Lista tabelas/views disponíveis (com colunas e comentários) para você montar a SQL.
    Sem argumento: lista todas as tabelas. Com `tabela` (ex.: 'public.setores_censitarios'
    ou só 'setores_censitarios'): detalha as colunas, tipos e comentários dessa tabela.
    Use ANTES de escrever SQL se não conhece o esquema."""
    sql = """
        SELECT c.table_schema, c.table_name, c.column_name, c.data_type,
               col_description((quote_ident(c.table_schema)||'.'||quote_ident(c.table_name))::regclass,
                               c.ordinal_position) AS comentario
        FROM information_schema.columns c
        WHERE c.table_schema = ANY(%s)
          AND (%s::text IS NULL OR c.table_name = split_part(%s, '.', -1))
        ORDER BY c.table_schema, c.table_name, c.ordinal_position
    """
    try:
        with _connect() as conn, conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute(sql, (list(ALLOWED_SCHEMAS), tabela, tabela))
            rows = cur.fetchall()
        grouped: dict[str, list[dict]] = {}
        for r in rows:
            key = f"{r['table_schema']}.{r['table_name']}"
            grouped.setdefault(key, []).append(
                {"coluna": r["column_name"], "tipo": r["data_type"], "comentario": r["comentario"]}
            )
        content = json.dumps(grouped, ensure_ascii=False, default=_json_default)
    except Exception as e:  # noqa: BLE001
        content = json.dumps({"erro": str(e)}, ensure_ascii=False)
    return Command(update={"messages": [ToolMessage(content=content, tool_call_id=tool_call_id)]})


@tool
def consultar_sql(
    query: str,
    finalidade: str,
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Executa UMA consulta SQL somente-leitura (SELECT/WITH) no PostgreSQL/PostGIS.

    Args:
        query: SQL válida. Pode usar funções PostGIS (ST_Intersects, ST_DWithin, ST_Area...).
               Sempre filtre por área/período e use LIMIT. Selecione também as colunas
               de fonte/ano/unidade quando existirem.
        finalidade: frase curta explicando por que você faz esta consulta.

    Retorna linhas em JSON (máx. 200), com NULL preservado como null (ausência de dado
    NUNCA deve ser interpretada como zero) e um resumo de colunas com valores nulos."""
    started = time.perf_counter()
    meta: dict[str, Any] = {
        "finalidade": finalidade,
        "sql": query.strip(),
        "tabelas": [],
        "tipo": "fato_consultado",
        "linhas_retornadas": 0,
        "colunas_com_nulos": {},
        "truncado": False,
        "tempo_ms": 0,
        "status": "ok",
        "erro": None,
    }
    try:
        sql = _validate_sql(query)
        meta["tabelas"] = _tables_in(sql)
        if any(t.split(".")[-1].startswith(ML_TABLE_PREFIX) for t in meta["tabelas"]):
            meta["tipo"] = "estimativa_modelo_ml"

        with _connect() as conn, conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute(f"SET LOCAL statement_timeout = {STATEMENT_TIMEOUT_MS}")
            cur.execute(f"SELECT * FROM ({sql}) AS _q LIMIT {MAX_ROWS + 1}")
            rows = cur.fetchall()

        if len(rows) > MAX_ROWS:
            rows, meta["truncado"] = rows[:MAX_ROWS], True
        meta["linhas_retornadas"] = len(rows)

        nulls: dict[str, int] = {}
        for r in rows:
            for k, v in r.items():
                if v is None:
                    nulls[k] = nulls.get(k, 0) + 1
        meta["colunas_com_nulos"] = nulls

        payload = {
            "linhas": rows,
            "linhas_retornadas": len(rows),
            "truncado": meta["truncado"],
            "tipo_dado": meta["tipo"],
            "colunas_com_nulos": nulls,
            "aviso": "NULL = dado ausente (não é zero). Não converta ausência em 0.",
        }
        content = json.dumps(payload, ensure_ascii=False, default=_json_default)
    except Exception as e:  # noqa: BLE001
        meta["status"], meta["erro"] = "erro", str(e)
        content = json.dumps(
            {"erro": str(e), "dica": "Revise a SQL ou use descrever_esquema."}, ensure_ascii=False
        )
    meta["tempo_ms"] = int((time.perf_counter() - started) * 1000)

    return Command(
        update={
            "messages": [ToolMessage(content=content, tool_call_id=tool_call_id)],
            "queries": [meta],
        }
    )



# --- Integracao com Machine Learning v2 (JV) ---
import sys
_ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT_DIR / "src/citizentech/ml"))
try:
    import apoket_ml_v2
except ImportError:
    apoket_ml_v2 = None

@tool
def consultar_ml_territorial(
    categoria: str,
    nivel: str = "taxonomia",
    distrito: Optional[str] = None,
    tool_call_id: Annotated[str, InjectedToolCallId] = None,
) -> Command:
    """Consulta o modelo de Machine Learning v2 do APOKET (experimento C do JV).
    Retorna o score de triagem distrital (0 a 100), a lacuna relativa de oferta comercial
    e a populacao relativa. Retorna ESTIMATIVA DE MODELO, nao garantia de lucro."""
    if apoket_ml_v2 is None:
        content = json.dumps({"erro": "Modulo de ML nao disponivel"})
        return Command(update={"messages": [ToolMessage(content=content, tool_call_id=tool_call_id)]})
    try:
        resultado = apoket_ml_v2.recomendar(nivel=nivel, categoria=categoria, distrito=distrito, salvar=False)
        content = json.dumps(resultado, ensure_ascii=False, default=_json_default)
    except Exception as e:
        content = json.dumps({"erro": str(e)}, ensure_ascii=False)
    meta = {
        "finalidade": f"Estimativa ML de prioridade para {categoria} em {distrito or SP}",
        "tabelas": ["mart.perfil_comercial_categorias", "models/apoket_v2/clusters_v2.parquet"],
        "tipo": "estimativa_modelo_ml",
        "linhas_retornadas": 1 if distrito else 10,
        "colunas_com_nulos": {},
        "truncado": False,
        "tempo_ms": 0,
        "status": "ok",
        "erro": None,
    }
    return Command(update={"messages": [ToolMessage(content=content, tool_call_id=tool_call_id)], "queries": [meta]})

TOOLS = [descrever_esquema, consultar_sql, consultar_ml_territorial]
llm_with_tools = llm.bind_tools(TOOLS)


# --------------------------------------------------------------------------- #
# Prompts
# --------------------------------------------------------------------------- #
LUPA_PERSONA = """Você é a **Lupa**, especialista em inteligência territorial de São Paulo do projeto APOKET.
Seu usuário avalia onde construir/implantar um empreendimento. Você usa dados do banco
PostgreSQL/PostGIS: indicadores do IBGE (Censo), IPVS (vulnerabilidade social), Overture Maps
(pontos de interesse/concorrentes) e resultados de Machine Learning (modelos de demanda,
concentração de concorrentes, potencial comercial e segmentação territorial).

REGRAS INEGOCIÁVEIS
1. Separe rigorosamente FATOS CONSULTADOS (valores lidos do banco) de ESTIMATIVAS DO MODELO
   (saídas de ML: scores, clusters, demanda prevista). Nunca apresente estimativa como fato.
2. Cite sempre o indicador, a fonte (IBGE, IPVS, Overture, modelo ML), a unidade e o período/ano.
3. É PROIBIDO converter ausência de dados em zero. NULL/sem linhas = "dado não disponível".
   Diga explicitamente onde há lacunas e como isso limita a conclusão.
4. Não invente números. Se não consultou, não afirme. Se o banco não responde, diga.
5. Tom consultivo, transparente e explicativo: explique o raciocínio, limitações e próximos passos.
6. Responda em português do Brasil."""

ROUTER_PROMPT = LUPA_PERSONA + """

TAREFA: decidir se é preciso consultar o banco para responder à ÚLTIMA mensagem do usuário.
- needs_data = true: pedido de números, comparações, rankings, localização, recomendação
  baseada em dados, ou dados novos que ainda não estão na conversa.
- needs_data = false: saudações, dúvidas conceituais/metodológicas, ou perguntas de
  acompanhamento que podem ser respondidas integralmente com dados JÁ consultados no histórico."""

DATA_AGENT_PROMPT = LUPA_PERSONA + f"""

TAREFA (ciclo ReAct): raciocine sobre o que falta, chame as ferramentas, observe os resultados e
repita até ter evidências suficientes. Depois responda com um breve resumo das evidências obtidas
(sem chamar mais ferramentas).

DICAS
- Se não conhece o esquema, use `descrever_esquema` primeiro.
- Tabelas com prefixo `{ML_TABLE_PREFIX}` contêm saídas de modelos (estimativas); as demais são dados observados.
- Prefira consultas agregadas e específicas; sempre use LIMIT e filtre por período/área.
- Traga colunas de fonte, ano/período e unidade quando existirem.
- Se a consulta falhar, corrija e tente novamente (máx. 3 tentativas por objetivo).
- Em perguntas de acompanhamento, reutilize o contexto (distritos, filtros) já discutido."""

COMPOSER_PROMPT = LUPA_PERSONA + """

TAREFA: escrever a resposta final ao usuário, com base APENAS no que aparece nos resultados
das ferramentas e no histórico.

Preencha:
- `resposta_texto`: resposta conversacional em Markdown, consultiva e explicativa, organizada
  em seções curtas: "O que os dados mostram (fatos consultados)", "O que o modelo estima
  (estimativas)", "Limitações e lacunas" e "Recomendação/próximos passos" (omita seções vazias).
- `fatos_consultados`: cada número observado, com indicador, valor, unidade, período e fonte.
- `estimativas_modelo`: cada saída de ML, com modelo, descrição, valor e ressalvas.
- `lacunas_de_dados`: o que faltou/NULL/sem linhas. Nunca trate como zero.
- `perguntas_de_acompanhamento`: até 3 sugestões úteis.
Se nada foi consultado (resposta conceitual), deixe as listas vazias e diga isso com clareza."""


# --------------------------------------------------------------------------- #
# Schemas de saída
# --------------------------------------------------------------------------- #
class RouteDecision(BaseModel):
    needs_data: bool = Field(description="True se precisa consultar o banco.")
    motivo: str = Field(description="Justificativa curta.")


class Fato(BaseModel):
    indicador: str
    valor: Optional[str] = Field(None, description="Valor como lido; null se ausente.")
    unidade: Optional[str] = None
    periodo: Optional[str] = Field(None, description="Ano/período de referência.")
    fonte: str = Field(description="IBGE, IPVS, Overture, etc.")
    recorte_territorial: Optional[str] = Field(None, description="Distrito, setor, subprefeitura...")


class Estimativa(BaseModel):
    modelo: str = Field(description="Ex.: modelo de demanda, segmentação territorial.")
    descricao: str
    valor: Optional[str] = None
    unidade: Optional[str] = None
    periodo: Optional[str] = None
    ressalvas: Optional[str] = Field(None, description="Incertezas, premissas e limites.")


class LupaAnswer(BaseModel):
    resposta_texto: str
    fatos_consultados: list[Fato] = Field(default_factory=list)
    estimativas_modelo: list[Estimativa] = Field(default_factory=list)
    lacunas_de_dados: list[str] = Field(default_factory=list)
    perguntas_de_acompanhamento: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Nós
# --------------------------------------------------------------------------- #
def router_node(state: LupaState) -> dict:
    decision: RouteDecision = llm.with_structured_output(RouteDecision).invoke(
        [SystemMessage(content=ROUTER_PROMPT), *state["messages"]]
    )
    # `queries: None` zera os metadados do turno anterior
    return {"needs_data": decision.needs_data, "queries": None}


def data_agent_node(state: LupaState) -> dict:
    ai = llm_with_tools.invoke([SystemMessage(content=DATA_AGENT_PROMPT), *state["messages"]])
    return {"messages": [ai]}


def after_agent(state: LupaState) -> Literal["tools", "composer"]:
    last = state["messages"][-1]
    return "tools" if getattr(last, "tool_calls", None) else "composer"


def after_router(state: LupaState) -> Literal["data_agent", "composer"]:
    return "data_agent" if state.get("needs_data") else "composer"


def composer_node(state: LupaState) -> dict:
    queries = state.get("queries") or []
    resumo = [
        {k: q[k] for k in ("finalidade", "tabelas", "tipo", "linhas_retornadas", "colunas_com_nulos", "status", "erro")}
        for q in queries
    ]
    contexto = SystemMessage(
        content=COMPOSER_PROMPT
        + "\n\nCONSULTAS REALIZADAS NESTE TURNO (metadados):\n"
        + json.dumps(resumo, ensure_ascii=False)
    )
    # Remove o último AIMessage "rascunho" do data_agent (sem tool_calls), se houver
    msgs = list(state["messages"])
    if msgs and isinstance(msgs[-1], AIMessage) and not msgs[-1].tool_calls and state.get("needs_data"):
        msgs = msgs[:-1] + [HumanMessage(content=f"(Notas do analista: {_text(msgs[-1])})")]

    answer: LupaAnswer = llm.with_structured_output(LupaAnswer).invoke(
        [contexto, *msgs]
    )

    response = {
        **answer.model_dump(),
        # metadados vêm do código (não do LLM) => auditáveis
        "metadados_consultas": queries,
        "consultou_banco": bool(queries),
    }
    return {
        "response": response,
        "messages": [AIMessage(content=answer.resposta_texto)],  # entra no histórico
    }


# --------------------------------------------------------------------------- #
# Grafo
# --------------------------------------------------------------------------- #
def build_graph(checkpointer=None):
    g = StateGraph(LupaState)
    g.add_node("router", router_node)
    g.add_node("data_agent", data_agent_node)
    g.add_node("tools", ToolNode(TOOLS))
    g.add_node("composer", composer_node)

    g.add_edge(START, "router")
    g.add_conditional_edges("router", after_router)
    g.add_conditional_edges("data_agent", after_agent)
    g.add_edge("tools", "data_agent")
    g.add_edge("composer", END)
    # Produção: use langgraph.checkpoint.postgres.PostgresSaver para persistir o histórico
    return g.compile(checkpointer=checkpointer or MemorySaver())


graph = build_graph()


def ask_lupa(pergunta: str, session_id: str = "default") -> dict:
    """Envia uma pergunta e retorna o JSON estruturado. Mesmo session_id = mesmo histórico."""
    result = graph.invoke(
        {"messages": [HumanMessage(content=pergunta)]},
        config={"configurable": {"thread_id": session_id}, "recursion_limit": 25},
    )
    return {"session_id": session_id, "pergunta": pergunta, **result["response"]}


if __name__ == "__main__":
    sid = "demo"
    print("Lupa (digite 'sair' para encerrar)")
    while (q := input("\nVocê: ").strip()) and q.lower() != "sair":
        out = ask_lupa(q, sid)
        print("\nLupa:", out["resposta_texto"])
        print("\n--- JSON ---")
        print(json.dumps(out, ensure_ascii=False, indent=2))
