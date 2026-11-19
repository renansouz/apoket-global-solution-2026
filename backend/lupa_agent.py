"""
Lupa v3 - recomendação de local para negócios em São Paulo (APOKET). Econômica em tokens.

Fluxo (LangGraph):   entender -> analisar -> redigir
  entender: lê a mensagem + contexto da conversa (categoria, região, investimento) SEM LLM
            (LLM só como último recurso para traduzir uma categoria desconhecida: ~100 tokens).
  analisar: calcula a recomendação em código, com a MESMA triagem do ML v2
            (lacuna de oferta 56,25% + população 43,75%) + necessidade territorial (IPVS/renda)
            + prioridade de descentralização. Lê só clusters_v2.parquet e oferta_categorias.parquet.
  redigir:  1 chamada curta ao LLM só para escrever o texto (se falhar/limite: texto pronto).
Saudações e perguntas de esclarecimento não usam LLM. Todo o JSON estruturado é montado em código.
"""
from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from pathlib import Path
from typing import Annotated, Any, Literal, Optional, TypedDict

import numpy as np
import pandas as pd
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).with_name(".env"))
    load_dotenv()
except ImportError:
    pass

for _v in ("GROQ_API_KEY", "GOOGLE_API_KEY"):
    if _v in os.environ and not os.environ[_v].strip():
        del os.environ[_v]


def _find_root() -> Path:
    if os.getenv("APOKET_ROOT"):
        return Path(os.environ["APOKET_ROOT"])
    for p in Path(__file__).resolve().parents:
        if (p / "models" / "apoket_v2").is_dir() or (p / "data").is_dir():
            return p
    return Path.cwd()


ROOT = _find_root()
POP_MIN = int(os.getenv("LUPA_POP_MIN", "30000"))            # mesmo corte do ML v2
W_LACUNA, W_POP = 0.5625, 0.4375                             # pesos renormalizados do ML v2
PESO_NECESSIDADE = float(os.getenv("LUPA_PESO_NECESSIDADE", "0.4"))
BONUS_PRIORIDADE = float(os.getenv("LUPA_BONUS_PRIORIDADE", "8"))


def _norm(s: Any) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().casefold()


def _dumps(o: Any) -> str:
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"), default=str)


# --------------------------------------------------------------------------- #
# LLM gratuito (groq | gemini | ollama)
# --------------------------------------------------------------------------- #
PROVIDER = os.getenv("LUPA_PROVIDER", "groq").lower()
DEFAULT_MODELS = {"groq": "openai/gpt-oss-120b", "gemini": "gemini-2.5-flash", "ollama": "qwen2.5:7b"}
MODEL_NAME = os.getenv("LUPA_MODEL", DEFAULT_MODELS.get(PROVIDER, ""))
GROQ_FALLBACKS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3-32b"]


def _require_key(var: str, url: str) -> str:
    key = os.getenv(var)
    if not key:
        raise RuntimeError(f"{var} não encontrada. Defina no .env (chave gratuita em {url}).")
    return key


def _resolve_groq_model() -> str:
    global MODEL_NAME
    try:
        from groq import Groq

        available = {m.id for m in Groq(api_key=os.environ["GROQ_API_KEY"]).models.list().data}
    except Exception:  # noqa: BLE001
        return MODEL_NAME
    if MODEL_NAME in available:
        return MODEL_NAME
    for cand in GROQ_FALLBACKS:
        if cand in available:
            print(f"[Lupa] Modelo '{MODEL_NAME}' indisponível. Usando '{cand}'.")
            MODEL_NAME = cand
            return cand
    raise RuntimeError(f"Defina LUPA_MODEL com um destes: {sorted(available)}")


def build_llm():
    if PROVIDER == "groq":
        from langchain_groq import ChatGroq

        _require_key("GROQ_API_KEY", "https://console.groq.com/keys")
        kw = dict(model=_resolve_groq_model(), temperature=0, timeout=45, max_retries=1,
                  max_tokens=int(os.getenv("LUPA_MAX_TOKENS", "700")))
        try:
            return ChatGroq(**kw, reasoning_effort="low")
        except Exception:  # noqa: BLE001  (versão antiga do langchain-groq)
            return ChatGroq(**kw)
    if PROVIDER == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        key = _require_key("GOOGLE_API_KEY", "https://aistudio.google.com/apikey")
        return ChatGoogleGenerativeAI(model=MODEL_NAME, google_api_key=key, max_retries=1)
    if PROVIDER == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(model=MODEL_NAME, temperature=0)
    raise RuntimeError("LUPA_PROVIDER inválido. Use: groq, gemini ou ollama.")


llm = build_llm()


def _text(msg) -> str:
    c = msg.content
    return c if isinstance(c, str) else "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in c)


def _is_rate_limit(e: Exception) -> bool:
    t = (type(e).__name__ + " " + str(e)).lower()
    return "ratelimit" in t or "429" in t or "rate limit" in t or "too many requests" in t


# --------------------------------------------------------------------------- #
# Zonas de SP e prioridade de descentralização
# --------------------------------------------------------------------------- #
ZONAS = {
    "Centro": ["Bela Vista", "Bom Retiro", "Cambuci", "Consolação", "Liberdade", "República", "Santa Cecília", "Sé"],
    "Oeste": ["Butantã", "Morumbi", "Raposo Tavares", "Rio Pequeno", "Vila Sônia", "Alto de Pinheiros", "Itaim Bibi",
              "Jardim Paulista", "Pinheiros", "Barra Funda", "Jaguara", "Jaguaré", "Lapa", "Perdizes", "Vila Leopoldina"],
    "Sul": ["Cursino", "Ipiranga", "Sacomã", "Moema", "Saúde", "Vila Mariana", "Jabaquara", "Campo Belo", "Campo Grande",
            "Santo Amaro", "Cidade Ademar", "Pedreira", "Campo Limpo", "Capão Redondo", "Vila Andrade", "Jardim Ângela",
            "Jardim São Luís", "Cidade Dutra", "Grajaú", "Socorro", "Marsilac", "Parelheiros"],
    "Norte": ["Santana", "Tucuruvi", "Mandaqui", "Casa Verde", "Cachoeirinha", "Limão", "Freguesia do Ó", "Brasilândia",
              "Pirituba", "São Domingos", "Jaraguá", "Perus", "Anhanguera", "Vila Maria", "Vila Guilherme",
              "Vila Medeiros", "Jaçanã", "Tremembé"],
    "Leste": ["Água Rasa", "Belém", "Brás", "Mooca", "Pari", "Tatuapé", "Artur Alvim", "Penha", "Cangaíba", "Vila Matilde",
              "Aricanduva", "Carrão", "Vila Formosa", "São Lucas", "Sapopemba", "Vila Prudente", "Ermelino Matarazzo",
              "Ponte Rasa", "Cidade Líder", "Itaquera", "José Bonifácio", "Parque do Carmo", "Iguatemi", "São Mateus",
              "São Rafael", "Guaianases", "Lajeado", "Cidade Tiradentes", "Jardim Helena", "São Miguel", "Vila Jacuí",
              "Itaim Paulista", "Vila Curuçá"],
}
# Recorte a priori do MVP (missão: descentralizar o comércio). Edite à vontade.
PRIORIDADE = {
    "Itaquera", "Sapopemba", "Cidade Tiradentes", "Guaianases", "Lajeado", "José Bonifácio", "Itaim Paulista",
    "Vila Curuçá", "São Miguel", "Jardim Helena", "Vila Jacuí", "São Mateus", "São Rafael", "Iguatemi", "Parque do Carmo",
    "Cidade Líder", "Ermelino Matarazzo", "Ponte Rasa", "Cangaíba", "Artur Alvim",
    "Grajaú", "Parelheiros", "Marsilac", "Jardim Ângela", "Jardim São Luís", "Capão Redondo", "Cidade Ademar", "Pedreira",
    "Cidade Dutra", "Brasilândia", "Cachoeirinha", "Perus", "Anhanguera", "Jaraguá", "Jaçanã", "Tremembé", "São Domingos",
    "Raposo Tavares", "Rio Pequeno",
}
DISTRITO_INFO = {_norm(d): (d, z) for z, ds in ZONAS.items() for d in ds}


def _resolver_regiao(txt: Optional[str]) -> dict:
    """'zona leste' -> zona; 'Itaquera' -> distrito; vazio/'sem preferência' -> sem_preferencia."""
    n = _norm(txt or "").strip()
    if not n or re.search(r"sem prefer|qualquer|tanto faz|indiferente|nenhuma", n):
        return {"tipo": "sem_preferencia"}
    for chave, (nome, zona) in DISTRITO_INFO.items():
        if n == chave or (len(chave) > 3 and re.search(rf"\b{re.escape(chave)}\b", n)):
            return {"tipo": "distrito", "distrito": nome, "zona": zona, "chave": chave}
    for z in ZONAS:
        if re.search(rf"\b{_norm(z)}\b", n):
            return {"tipo": "zona", "zona": z}
    return {"tipo": "sem_preferencia", "texto_original": txt}




_AMBIGUOS = {"se", "saude", "liberdade", "republica", "socorro", "limao", "pedreira"}  # palavras comuns


def _distritos_na_mensagem(n: str) -> list[str]:
    """Distritos citados em texto livre (n = texto normalizado). Devolve chaves normalizadas."""
    achados = []
    for chave in sorted(DISTRITO_INFO, key=len, reverse=True):
        if chave in _AMBIGUOS or len(chave) < 4:
            continue
        if re.search(rf"\b{re.escape(chave)}\b", n) and not any(chave in a for a in achados):
            achados.append(chave)
    return achados


def _regiao_da_mensagem(n: str) -> Optional[dict]:
    if re.search(r"sem prefer|qualquer (lugar|regiao|zona|parte)|tanto faz|cidade toda|toda (a )?cidade|em sp todo", n):
        return {"tipo": "sem_preferencia"}
    ds = _distritos_na_mensagem(n)
    if ds:
        nome, zona = DISTRITO_INFO[ds[0]]
        return {"tipo": "distrito", "distrito": nome, "zona": zona, "chave": ds[0]}
    m = re.search(r"\b(leste|oeste|norte|sul)\b", n) or re.search(
        r"\b(?:zona|regiao|lado)\s+(centro)\b|\bno (centro)\b|centro historico", n)
    if m:
        z = next(g for g in m.groups() if g)
        return {"tipo": "zona", "zona": z.capitalize()}
    return None


def _parse_num(txt: str) -> float:
    return float(txt.replace(".", "")) if re.fullmatch(r"\d{1,3}(\.\d{3})+", txt) else float(txt.replace(",", "."))


def _valor_da_mensagem(n: str) -> Optional[float]:
    mult = {"mil": 1e3, "k": 1e3, "milhao": 1e6, "milhoes": 1e6}
    m = re.search(r"(?:r\$|rs)?\s*(\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?)\s*(mil|k|milhao|milhoes|reais|conto|contos)\b", n)
    if not m:
        m = re.search(r"(?:r\$|rs)\s*(\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?)", n)
    if not m:
        m = re.search(r"(?:investir|investimento|orcamento|verba|capital|tenho|dispon\w+)\D{0,20}(\d{1,3}(?:\.\d{3})+|\d{4,})", n)
    if not m:
        return None
    try:
        unidade = m.group(2) if m.lastindex and m.lastindex >= 2 else None
        return _parse_num(m.group(1)) * mult.get(unidade or "", 1)
    except ValueError:
        return None


# --------------------------------------------------------------------------- #
# Dados: clusters_v2 + oferta_categorias (mesmas entradas do ML v2)
# --------------------------------------------------------------------------- #
_D: dict[str, Any] = {"sig": None}


def _achar_arquivos() -> tuple[Path, Path]:
    cp = Path(os.getenv("LUPA_CLUSTERS", ROOT / "models" / "apoket_v2" / "clusters_v2.parquet"))
    if os.getenv("LUPA_OFERTA"):
        return cp, Path(os.environ["LUPA_OFERTA"])
    op = ROOT / "data" / "exports" / "etl_v1" / "oferta_categorias.parquet"
    if not op.exists() and (ROOT / "data").is_dir():
        achados = sorted((ROOT / "data").rglob("oferta_categorias*.parquet"))
        op = achados[0] if achados else op
    return cp, op


def _dados() -> dict:
    cp, op = _achar_arquivos()
    for p in (cp, op):
        if not p.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {p}. Rode o ETL/ML ou defina LUPA_CLUSTERS / LUPA_OFERTA no .env.")
    sig = (cp.stat().st_mtime_ns, op.stat().st_mtime_ns)
    if _D["sig"] == sig:
        return _D
    cl = pd.read_parquet(cp).reset_index(drop=True)
    cl["cd_dist"] = cl["cd_dist"].astype(str)
    cl["chave"] = cl["nm_dist"].map(_norm)
    for c in ("populacao_censo_2022", "renda_media_responsavel_2022", "ipvs_alto_pct", "oferta_10mil"):
        cl[c] = pd.to_numeric(cl[c], errors="coerce")
    info = cl.chave.map(lambda k: DISTRITO_INFO.get(k))
    cl["nome"] = [i[0] if i else n for i, n in zip(info, cl.nm_dist)]
    cl["zona"] = [i[1] if i else None for i in info]
    cl["prior"] = [bool(i and i[0] in PRIORIDADE) for i in info]
    ipvs_r = cl.ipvs_alto_pct.rank(pct=True)
    renda_r = cl.renda_media_responsavel_2022.rank(pct=True)
    cl["necessidade"] = np.where(renda_r.notna(), 0.6 * ipvs_r + 0.4 * (1 - renda_r), ipvs_r)  # NaN se faltar IPVS
    cl["pop_rel"] = cl.populacao_censo_2022.rank(pct=True)

    of = pd.read_parquet(op, columns=["nivel_categoria", "categoria", "cd_dist", "pontos_mapeados", "pontos_confianca_alta"])
    of["cd_dist"] = of["cd_dist"].astype(str)
    for c in ("pontos_mapeados", "pontos_confianca_alta"):
        of[c] = pd.to_numeric(of[c], errors="coerce")
    of["_pos"], of["_nulo"] = of.pontos_mapeados.gt(0), of.pontos_mapeados.isna()
    g = of.groupby(["nivel_categoria", "categoria"]).agg(
        n=("cd_dist", "nunique"), total=("pontos_mapeados", "sum"), pos=("_pos", "sum"), nulos=("_nulo", "sum")).reset_index()
    # mesmas regras de cobertura do ML v2: 96 distritos, sem nulos, >=50 pontos, >=5 distritos com oferta
    ok = g[(g.n == len(cl)) & (g.nulos == 0) & (g.total >= 50) & (g.pos >= 5)]
    catalogo = {niv: x.set_index("categoria")["total"].sort_values(ascending=False) for niv, x in ok.groupby("nivel_categoria")}
    of = of.drop(columns=["_pos", "_nulo"]).set_index(["nivel_categoria", "categoria"]).sort_index()

    perfis, medianas = {}, cl.groupby("cluster").agg(
        distritos=("cd_dist", "count"), renda=("renda_media_responsavel_2022", "median"),
        ipvs=("ipvs_alto_pct", "median"), pop=("populacao_censo_2022", "median"), oferta=("oferta_10mil", "median"))
    ordem = medianas.renda.sort_values().index.tolist()
    for i, k in enumerate(ordem):
        rotulo = ("menor renda e mais vulnerabilidade social" if i == 0 else
                  "maior renda e comércio mais consolidado" if i == len(ordem) - 1 else "perfil intermediário")
        m = medianas.loc[k]
        perfis[int(k)] = {"distritos": int(m.distritos), "perfil": rotulo,
                          "renda_mediana": _f(m.renda, 0), "ipvs_mediano_pct": _f(m.ipvs, 1), "oferta_mediana_10mil": _f(m.oferta, 1)}
    _D.update(sig=sig, cl=cl, of=of, catalogo=catalogo, perfis=perfis, arquivos=(cp, op))
    return _D


def _f(x: Any, nd: int = 2) -> Optional[float]:
    """Número arredondado; ausente vira None (NUNCA zero)."""
    return None if x is None or pd.isna(x) else round(float(x), nd)


# --------------------------------------------------------------------------- #
# Categoria: pt-BR -> categoria do catálogo (Overture, em inglês)
# --------------------------------------------------------------------------- #
SINONIMOS = {
    "padaria": ["bakery"], "panificadora": ["bakery"], "confeitaria": ["bakery", "patisserie", "dessert"],
    "doceria": ["dessert", "candy", "bakery"], "salgaderia": ["snack", "bakery"], "salgados": ["snack", "bakery"],
    "academia": ["gym", "fitness"], "farmacia": ["pharmacy"], "drogaria": ["pharmacy"], "restaurante": ["restaurant"],
    "lanchonete": ["fast_food", "snack", "burger"], "hamburgueria": ["burger"], "pizzaria": ["pizza"],
    "cafeteria": ["coffee", "cafe"], "cafe": ["cafe", "coffee"], "bar": ["bar", "pub"], "boteco": ["bar", "pub"],
    "adega": ["liquor", "beer", "wine"], "churrascaria": ["steak", "bbq", "barbecue"], "sushi": ["sushi", "japanese"],
    "marmitaria": ["restaurant"], "sorveteria": ["ice_cream"], "acai": ["acai", "juice", "smoothie"],
    "mercado": ["grocery", "supermarket"], "mercadinho": ["grocery", "supermarket"], "supermercado": ["supermarket", "grocery"],
    "mercearia": ["grocery"], "hortifruti": ["fruit", "vegetable", "produce", "greengrocer"], "sacolao": ["fruit", "vegetable", "produce"],
    "acougue": ["butcher", "meat"], "conveniencia": ["convenience"],
    "salao de beleza": ["beauty_salon", "hair_salon", "beauty"], "salao": ["beauty_salon", "hair_salon"],
    "cabeleireiro": ["hair_salon", "hairdresser"], "barbearia": ["barber"], "manicure": ["nail"], "unha": ["nail"],
    "estetica": ["beauty", "spa", "aesthetic"], "tatuagem": ["tattoo"], "cosmeticos": ["cosmetic"],
    "pet shop": ["pet_store", "pet"], "petshop": ["pet_store", "pet"], "casa de racao": ["pet_store", "pet_food"],
    "veterinaria": ["veterinar"], "lavanderia": ["laundry", "dry_cleaning"], "papelaria": ["stationery", "office_supply"],
    "livraria": ["book"], "loja de roupa": ["clothing", "apparel"], "roupa": ["clothing", "apparel"],
    "calcado": ["shoe"], "sapato": ["shoe"], "otica": ["optic", "eyewear"], "joalheria": ["jewelry"],
    "dentista": ["dentist"], "clinica": ["clinic", "medical"], "consultorio": ["clinic", "doctor"],
    "escola": ["school"], "curso": ["education", "school"], "creche": ["daycare", "preschool", "childcare"],
    "oficina": ["auto_repair", "mechanic"], "mecanica": ["auto_repair", "mechanic"], "posto de gasolina": ["gas_station"],
    "autopecas": ["auto_parts"], "floricultura": ["florist"], "material de construcao": ["hardware", "building_supply"],
    "eletronicos": ["electronics"], "celular": ["mobile_phone", "phone"], "informatica": ["computer"],
    "banco": ["bank"], "pilates": ["pilates"], "yoga": ["yoga"], "danca": ["dance"], "brinquedo": ["toy"],
    "movel": ["furniture"], "moveis": ["furniture"], "coworking": ["coworking"], "hotel": ["hotel"],
    "pousada": ["hotel", "lodging", "guest_house"],
}
_PEDIDO = re.compile(r"\b(quero|queria|abrir|montar|onde|negocio|loja|fazer|instalar|colocar|comecar|investir|empreender|criar)\b")


def _casar_catalogo(termos: list[str]) -> Optional[dict]:
    cat = _dados()["catalogo"]
    for niv in ("taxonomia", "basica"):
        idx = cat.get(niv)
        if idx is None:
            continue
        for exato in (True, False):
            for t in termos:
                if exato:
                    cands = [t] if t in idx.index else []
                elif len(t) <= 4 or "_" in t:
                    cands = [c for c in idx.index if re.search(rf"(^|_){re.escape(t)}(_|$)", c)]
                else:
                    cands = [c for c in idx.index if re.search(rf"(^|_){re.escape(t)}", c)]
                if cands:
                    chave = max(cands, key=lambda c: idx[c])
                    return {"nivel": niv, "chave": chave, "total": int(idx[chave])}
    return None


def _resolver_categoria(txt: str) -> Optional[dict]:
    n = _norm(txt)
    termos, rotulo = [], None
    for pt in sorted(SINONIMOS, key=len, reverse=True):
        if re.search(rf"\b{re.escape(pt)}s?\b", n):
            termos, rotulo = SINONIMOS[pt], pt
            break
    if not termos:  # o usuário já digitou a chave (ex.: 'gym')
        cat = _dados()["catalogo"]
        termos = [w for w in re.findall(r"[a-z_]{3,}", n) if any(w in idx.index for idx in cat.values())]
    hit = _casar_catalogo(termos) if termos else None
    if hit:
        hit["rotulo"] = rotulo or hit["chave"].replace("_", " ")
    return hit


def _traduzir_categoria(txt: str, consumo: dict) -> Optional[dict]:
    """Último recurso (~100 tokens): pede ao LLM palavras-chave em inglês e casa com o catálogo."""
    try:
        r = llm.invoke([SystemMessage(content="Traduza o tipo de negócio para 1 a 3 palavras-chave em inglês, estilo categorias de mapa "
                                              "(ex.: bakery, gym, pet_store). Responda só as palavras separadas por vírgula; sem negócio: NENHUM."),
                        HumanMessage(content=txt[:200])])
    except Exception:  # noqa: BLE001
        return None
    _somar(consumo, r)
    termos = [t.strip().lower().replace(" ", "_") for t in _text(r).split(",") if t.strip() and "nenhum" not in t.lower()]
    hit = _casar_catalogo(termos) if termos else None
    if hit:
        hit["rotulo"] = termos[0].replace("_", " ")
    return hit


def listar_categorias(q: Optional[str] = None, limite: int = 60) -> list[dict]:
    cat, out = _dados()["catalogo"], []
    inv = {}
    for pt, ens in SINONIMOS.items():
        for e in ens:
            inv.setdefault(e, pt)
    for niv in ("taxonomia", "basica"):
        for chave, total in cat.get(niv, pd.Series(dtype=float)).items():
            rot = inv.get(chave, chave.replace("_", " "))
            if not q or _norm(q) in _norm(rot) or _norm(q) in chave:
                out.append({"chave": chave, "nivel": niv, "rotulo": rot, "total_pontos": int(total)})
    return sorted(out, key=lambda x: -x["total_pontos"])[:limite]


# --------------------------------------------------------------------------- #
# Motor de recomendação (determinístico; mesma triagem do ML v2)
# --------------------------------------------------------------------------- #
def _triagem(cat: dict) -> tuple[pd.DataFrame, float]:
    d = _dados()
    parte = d["of"].loc[(cat["nivel"], cat["chave"])][["cd_dist", "pontos_mapeados", "pontos_confianca_alta"]]
    df = d["cl"].merge(parte.rename(columns={"pontos_mapeados": "pontos", "pontos_confianca_alta": "alta"}),
                       on="cd_dist", how="left", validate="one_to_one")
    pop = df.populacao_censo_2022
    ref = float(df.pontos.sum() / pop.sum() * 10000)
    df["taxa"] = df.pontos / pop * 10000
    df["lacuna"] = np.clip(1 - df.taxa / ref, 0, 1)
    df["score"] = 100 * (W_LACUNA * df.lacuna + W_POP * df.pop_rel)             # idêntico ao ML v2
    nec = df.necessidade
    base = np.where(nec.notna(), (1 - PESO_NECESSIDADE) * df.score + PESO_NECESSIDADE * 100 * nec, df.score)
    df["final"] = base + np.where(df.prior, BONUS_PRIORIDADE, 0.0)
    return df, ref


def _linha(r: pd.Series) -> dict:
    return {"nome": r.nome, "cd": r.cd_dist, "zona": r.zona, "prior": bool(r.prior), "cluster": int(r.cluster),
            "pop": int(r.populacao_censo_2022), "pontos": int(r.pontos), "alta": None if pd.isna(r.alta) else int(r.alta),
            "por10mil": _f(r.taxa, 2), "lacuna_pct": _f(100 * r.lacuna, 0), "renda": _f(r.renda_media_responsavel_2022, 0),
            "ipvs_pct": _f(r.ipvs_alto_pct, 1), "pop_pct": _f(100 * r.pop_rel, 0), "score": _f(r.score, 1), "final": _f(r.final, 1)}


def analisar(slots: dict) -> dict:
    cat, reg = slots["categoria"], slots.get("regiao") or {"tipo": "sem_preferencia"}
    df, ref = _triagem(cat)
    df = df.dropna(subset=["score", "populacao_censo_2022"])
    excl = {_norm(x) for x in slots.get("excluir", [])}
    comp = [c for c in slots.get("comparar", []) if c in set(df.chave)]
    pool, modo = df[~df.chave.isin(excl)], "recomendacao"
    if len(comp) >= 2:
        pool, modo = df[df.chave.isin(comp)].sort_values("final", ascending=False), "comparacao"
    elif reg["tipo"] == "distrito" and reg["chave"] in set(pool.chave):
        alvo = pool[pool.chave == reg["chave"]]
        resto = pool[(pool.zona == reg["zona"]) & (pool.chave != reg["chave"]) & (pool.populacao_censo_2022 >= POP_MIN)]
        pool, modo = pd.concat([alvo, resto.sort_values("final", ascending=False).head(2)]), "distrito"
    else:
        if reg["tipo"] == "zona":
            pool = pool[pool.zona == reg["zona"]]
        grande = pool[pool.populacao_censo_2022 >= POP_MIN]
        pool = (grande if len(grande) else pool).sort_values("final", ascending=False)
    if pool.empty:
        return {"vazio": True}
    linhas = [_linha(r) for _, r in pool.head(5).iterrows()]
    return {"modo": modo, "categoria": cat, "regiao": reg, "ref10mil": _f(ref, 2), "venc": linhas[0], "alts": linhas[1:3],
            "ranking": [{k: x[k] for k in ("nome", "cd", "zona", "score", "final", "pontos", "por10mil")} for x in linhas],
            "perfil_cluster": _dados()["perfis"].get(linhas[0]["cluster"])}


# --------------------------------------------------------------------------- #
# Formatação / textos prontos
# --------------------------------------------------------------------------- #
def _br(x: Any, nd: int = 0) -> str:
    return f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _destaques(b: dict) -> list[dict]:
    v, rot, ref = b["venc"], b["categoria"]["rotulo"], b["ref10mil"]
    out = []
    if v["pontos"] == 0:
        out.append({"titulo": "Praticamente sem concorrência", "detalhe": f"Nenhum ponto de {rot} mapeado no distrito; a média da cidade é {_br(ref, 1)} por 10 mil hab."})
    elif v["por10mil"] is not None and v["por10mil"] < ref:
        out.append({"titulo": "Baixa concorrência", "detalhe": f"{v['pontos']} pontos de {rot} mapeados ({_br(v['por10mil'], 1)} por 10 mil hab.) contra {_br(ref, 1)} na média da cidade"})
    else:
        out.append({"titulo": "Mercado já ativo", "detalhe": f"{v['pontos']} pontos de {rot} mapeados ({_br(v['por10mil'], 1)} por 10 mil hab.): demanda já comprovada"})
    out.append({"titulo": "Muita gente por perto", "detalhe": f"{_br(v['pop'])} moradores (Censo 2022)" + (f", mais que {_br(v['pop_pct'])}% dos distritos" if v["pop_pct"] is not None else "")})
    perfil = []
    if v["ipvs_pct"] is not None:
        perfil.append(f"{_br(v['ipvs_pct'], 1)}% da população em vulnerabilidade alta/muito alta (IPVS)")
    if v["renda"] is not None:
        perfil.append(f"rendimento médio do responsável de R$ {_br(v['renda'])}")
    if perfil:
        out.append({"titulo": "Território que precisa de mais comércio" if v["prior"] else "Perfil do território", "detalhe": "; ".join(perfil)})
    return out[:3]


def _indicadores(b: dict) -> list[dict]:
    v, rot = b["venc"], b["categoria"]["rotulo"]
    L = [("Pontos mapeados de " + rot, v["pontos"], "pontos", "observado"), ("Oferta local", v["por10mil"], "pontos/10 mil hab.", "observado"),
         ("Referência municipal", b["ref10mil"], "pontos/10 mil hab.", "observado"), ("População", v["pop"], "habitantes", "observado"),
         ("Rendimento médio do responsável", v["renda"], "R$/mês", "observado"), ("IPVS alto/muito alto", v["ipvs_pct"], "% da população", "observado"),
         ("Score de triagem (ML v2)", v["score"], "0-100", "estimativa_modelo"), ("Cluster (ML v2)", v["cluster"], None, "estimativa_modelo")]
    return [{"nome": n, "valor": None if x is None else str(x), "unidade": u, "periodo": "2022" if n in ("População", "Rendimento médio do responsável") else None, "tipo": t}
            for n, x, u, t in L if x is not None]


def _fontes(b: dict) -> list[dict]:
    c = b["categoria"]
    return [{"nome": "IBGE - Censo 2022", "referencia": "População e rendimento médio do responsável", "periodo": "2022"},
            {"nome": "IPVS", "referencia": "% da população em vulnerabilidade alta/muito alta", "periodo": None},
            {"nome": "Overture Maps", "referencia": f"Pontos mapeados da categoria '{c['chave']}' ({c['nivel']}) - oferta_categorias.parquet", "periodo": "snapshot do ETL"},
            {"nome": "APOKET ML v2", "referencia": "Triagem distrital e clusters - models/apoket_v2/clusters_v2.parquet", "periodo": None}]


def _fatos(b: dict, slots: dict) -> dict:
    v = b["venc"]
    f = {"modo": b["modo"], "categoria": b["categoria"]["rotulo"], "ref10mil_cidade": b["ref10mil"],
                       "regiao_pedida": (b["regiao"].get("zona") or b["regiao"].get("distrito") or "sem preferência"),
                       "vencedor": {k: v[k] for k in ("nome", "zona", "prior", "pop", "pontos", "por10mil", "lacuna_pct", "renda", "ipvs_pct", "pop_pct") if v[k] is not None},
                       "alternativas": [{k: a[k] for k in ("nome", "pontos", "por10mil") if a[k] is not None} for a in b["alts"]]}
    if b.get("perfil_cluster"):
        f["cluster_vencedor"] = b["perfil_cluster"]["perfil"]
    if slots.get("valor_investimento"):
        f["investimento_reais"] = slots["valor_investimento"]
    return f


def _texto_padrao(b: dict, slots: dict) -> str:
    v, rot, ref = b["venc"], b["categoria"]["rotulo"], b["ref10mil"]
    onde = f" na zona {b['regiao']['zona'].lower()}" if b["regiao"].get("tipo") == "zona" else ""
    oferta = ("nenhum ponto mapeado" if v["pontos"] == 0 else f"{v['pontos']} pontos mapeados ({_br(v['por10mil'], 1)} por 10 mil hab., contra {_br(ref, 1)} na média da cidade)")
    t = f"Para o seu negócio de {rot}{onde}, minha aposta é **{v['nome']}**! 🚀 Lá há {oferta} de {rot} e {_br(v['pop'])} moradores esperando por mais opções"
    t += (f", em um território onde levar comércio faz diferença de verdade ({_br(v['ipvs_pct'], 1)}% da população em vulnerabilidade alta/muito alta). " if v["prior"] and v["ipvs_pct"] is not None else ". ")
    if b["alts"]:
        t += f"Outra boa opção é {b['alts'][0]['nome']}. "
    if slots.get("valor_investimento"):
        t += f"Já considerei o seu investimento de R$ {_br(slots['valor_investimento'])} na sugestão. "
    return t + "O que pesa mais para você: movimento, pouca concorrência ou o valor do investimento?"


GREETING = ("Oi! 👋 Eu sou a Lupa, do APOKET: ajudo você a encontrar o melhor lugar de São Paulo para abrir seu negócio, de preferência "
            "onde a cidade mais precisa dele. Me conta: que tipo de negócio você quer abrir, em qual região (ou sem preferência) e, se quiser, quanto pretende investir?")
ASK_CATEGORY = ("Bora achar o lugar ideal! 😄 Qual tipo de negócio você quer abrir (por exemplo: padaria, academia, farmácia, pet shop...)? "
                "Se já tiver uma região em mente ou um valor para investir, me conta também!")
NOT_FOUND = ("Hmm, não consegui encontrar essa categoria na nossa base. 🤔 Pode me dizer de outro jeito? Algumas que eu conheço bem: "
             "padaria, academia, farmácia, restaurante, salão de beleza, pet shop, mercado.")
METODO = ("Triagem por distrito: 56% lacuna de oferta da categoria (quanto o distrito tem abaixo da média da cidade por 10 mil hab.) + 44% população. "
          "A Lupa dá mais peso a territórios com maior necessidade (IPVS alto e menor renda) e a periferias estratégicas, para descentralizar o comércio. "
          "Clusters (K-Means) agrupam distritos por população, renda, IPVS e emprego no comércio. A base não tem preço de aluguel; "
          "a concorrência exata por ponto/raio exige coordenadas.")
SYS_REDIGIR = ("Você é a Lupa, assistente do APOKET (projeto que quer descentralizar o comércio de São Paulo). Escreva a resposta ao empreendedor em "
               "português do Brasil, tom animado, caloroso e persuasivo, 3 a 5 frases curtas, no máximo 1 emoji, sem listas nem títulos. "
               "Use SOMENTE números dos FATOS (no máx. 3). Recomende o vencedor e argumente (concorrência da categoria, população, perfil do território); "
               "cite 1 alternativa em uma frase. Se modo=comparacao, compare os distritos citados e diga qual leva vantagem. "
               "Se houver investimento, diga que foi considerado (sem inventar preços; a base não tem aluguel). Sem fontes, avisos ou ressalvas. "
               "Termine com UMA pergunta que engaje (movimento, concorrência ou investimento?).")
SYS_EXPLICAR = ("Você é a Lupa, assistente do APOKET. Responda à pergunta em português do Brasil, animada, em 3 a 5 frases, usando SÓ o MÉTODO e os FATOS da "
                "última recomendação. Sem fontes, avisos ou ressalvas. Termine com uma pergunta curta.")


# --------------------------------------------------------------------------- #
# Estado e nós
# --------------------------------------------------------------------------- #
class LupaState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    contexto: dict
    slots: dict
    intent: str
    erro: str
    bundle: dict
    ultimo: dict
    consumo: dict
    response: dict


def _somar(consumo: dict, r) -> None:
    u = getattr(r, "usage_metadata", None) or {}
    consumo["chamadas_llm"] += 1
    consumo["tokens_entrada"] += int(u.get("input_tokens", 0))
    consumo["tokens_saida"] += int(u.get("output_tokens", 0))


_SAUDACAO = re.compile(r"^\s*(oi+|ola|opa|e ai|hey|bom dia|boa tarde|boa noite|obrigad[oa]|valeu|tudo bem)\b[\s!.,?]*$"
                       r"|\bo\s?q(ue)?\s+(voce|vc|a lupa)\s+faz|\bquem\s+(e|eh)\s+(voce|vc|a lupa)")
_EXPLICA = re.compile(r"\b(por ?que|porque|como (funciona|voce|vc|calcul|chegou)|o que (e|significa)|explica|explique|me conta mais|mais detalhes|detalha)\b")
_OUTRA = re.compile(r"\b(outr[ao]s?|diferente|segund[ao] (opcao|lugar|melhor)|alternativa|nao gostei|mais um)\b")


def _ultimo_humano(msgs: list) -> str:
    return next((_text(m) for m in reversed(msgs) if isinstance(m, HumanMessage)), "")


def entender_node(state: LupaState) -> dict:
    txt, ctx = _ultimo_humano(state["messages"]), state.get("contexto") or {}
    n, prev = _norm(txt), dict(state.get("slots") or {})
    consumo = {"chamadas_llm": 0, "tokens_entrada": 0, "tokens_saida": 0}
    slots, novo = dict(prev), False
    try:
        cat = _resolver_categoria(txt) or (_resolver_categoria(ctx["categoria"]) if ctx.get("categoria") else None)
        if not cat and not prev.get("categoria") and _PEDIDO.search(n):
            cat = _traduzir_categoria(txt, consumo)
        sem_cat = None if cat else ("nao_achou" if (_PEDIDO.search(n) or ctx.get("categoria")) and not prev.get("categoria") else None)
    except FileNotFoundError as e:
        return {"intent": "erro", "erro": str(e), "consumo": consumo, "slots": prev}
    reg = _regiao_da_mensagem(n) or (_resolver_regiao(ctx["regiao_desejada"]) if ctx.get("regiao_desejada") else None)
    valor = _valor_da_mensagem(n) or (float(ctx["valor_investimento"]) if ctx.get("valor_investimento") else None)
    ds = _distritos_na_mensagem(n)
    if cat and cat["chave"] != (prev.get("categoria") or {}).get("chave"):
        slots["categoria"], slots["excluir"], novo = cat, [], True
    if reg and len(ds) < 2 and reg != prev.get("regiao"):
        slots["regiao"], slots["excluir"], novo = reg, [], True
    if valor and valor != prev.get("valor_investimento"):
        slots["valor_investimento"], novo = valor, True
    slots["comparar"] = ds if len(ds) >= 2 else []
    novo = novo or bool(slots["comparar"])
    ultimo = state.get("ultimo") or {}
    if _OUTRA.search(n) and ultimo.get("vencedor"):
        slots["excluir"] = list(dict.fromkeys(slots.get("excluir", []) + [ultimo["vencedor"]["nome"]]))
        novo = True
    if _SAUDACAO.search(n) and not novo:
        intent = "saudacao"
    elif not slots.get("categoria"):
        intent = "nao_achou" if sem_cat else "perguntar"
    elif _EXPLICA.search(n) and ultimo and not novo:
        intent = "explicar"
    else:
        intent = "pesquisar"
    return {"intent": intent, "slots": slots, "consumo": consumo}


def analisar_node(state: LupaState) -> dict:
    try:
        b = analisar(state["slots"])
        return {"bundle": b} if not b.get("vazio") else {"intent": "vazio", "bundle": {}}
    except Exception as e:  # noqa: BLE001
        return {"intent": "erro", "erro": str(e)[:200], "bundle": {}}


def _hist(msgs: list, k: int = 4) -> str:
    linhas = []
    for m in msgs[:-1][-k:]:
        quem = "Usuário" if isinstance(m, HumanMessage) else "Lupa"
        linhas.append(f"{quem}: {_text(m)[:160]}")
    return "\n".join(linhas)


def _llm_texto(sistema: str, fatos: dict, state: LupaState, consumo: dict, extra: str = "") -> tuple[Optional[str], Optional[str]]:
    msgs = state["messages"]
    corpo = f"FATOS: {_dumps(fatos)}\n{extra}CONVERSA RECENTE:\n{_hist(msgs)}\nMENSAGEM ATUAL: {_ultimo_humano(msgs)[:300]}"
    try:
        r = llm.invoke([SystemMessage(content=sistema), HumanMessage(content=corpo)])
        _somar(consumo, r)
        t = _text(r).strip()
        return (t or None), None
    except Exception as e:  # noqa: BLE001
        return None, ("limite_do_plano_gratuito" if _is_rate_limit(e) else str(e)[:150])


def _perguntas(slots: dict) -> list[str]:
    q = []
    if not slots.get("valor_investimento"):
        q.append("Quanto você pretende investir?")
    if (slots.get("regiao") or {}).get("tipo", "sem_preferencia") == "sem_preferencia":
        q.append("Tem preferência por alguma zona (leste, sul, norte, oeste)?")
    q += ["Me mostra outra opção", "Por que esse distrito?"]
    return q[:3]


def redigir_node(state: LupaState) -> dict:
    intent, slots, consumo = state.get("intent", "perguntar"), state.get("slots") or {}, dict(state.get("consumo") or {"chamadas_llm": 0, "tokens_entrada": 0, "tokens_saida": 0})
    t0, texto, llm_erro, rec, alts, ranking, ultimo, fontes = time.perf_counter(), None, None, None, [], [], state.get("ultimo"), []
    if intent == "saudacao":
        texto = GREETING
    elif intent == "perguntar":
        texto = ASK_CATEGORY
    elif intent == "nao_achou":
        texto = NOT_FOUND
    elif intent == "vazio":
        texto = "Não encontrei candidatos com os filtros que você pediu. 🤔 Quer tentar outra região ou 'sem preferência'?"
    elif intent == "erro":
        texto = "Ops! Tive um probleminha para acessar os dados agora. 😅 Tente de novo em instantes."
    elif intent == "explicar":
        texto, llm_erro = _llm_texto(SYS_EXPLICAR, ultimo, state, consumo, f"MÉTODO: {METODO}\n")
        texto = texto or (f"Escolhi {ultimo['vencedor']['nome']} porque combina pouca concorrência de {ultimo['categoria']}, bastante população e um território que precisa de mais comércio. " + METODO)
    else:
        b = state["bundle"]
        fatos = _fatos(b, slots)
        texto, llm_erro = _llm_texto(SYS_REDIGIR, fatos, state, consumo)
        texto = texto or _texto_padrao(b, slots)
        v = b["venc"]
        reg = b["regiao"]
        confere = (v["zona"] == reg.get("zona")) if reg.get("tipo") == "zona" else (_norm(v["nome"]) == reg.get("chave")) if reg.get("tipo") == "distrito" else True
        rec = {"distrito_nome": v["nome"], "distrito_cd": v["cd"], "zona": v["zona"], "prioridade_descentralizacao": v["prior"], "zona_confere": confere,
               "categoria": {k: b["categoria"][k] for k in ("chave", "nivel", "rotulo")}, "cluster": v["cluster"], "latitude": None, "longitude": None,
               "destaques": _destaques(b), "indicadores": _indicadores(b)}
        alts = [{"distrito_nome": a["nome"], "distrito_cd": a["cd"], "zona": a["zona"],
                 "motivo": (f"{a['pontos']} pontos mapeados ({_br(a['por10mil'], 1)} por 10 mil hab.)" if a["pontos"] else "Nenhum ponto mapeado da categoria")} for a in b["alts"]]
        ranking, fontes, ultimo = b["ranking"], _fontes(b), fatos
    cat = slots.get("categoria") or {}
    resp = {"resposta_texto": texto, "recomendacao": rec, "alternativas": alts, "ranking": ranking, "perguntas_de_acompanhamento": _perguntas(slots) if rec else [],
            "fontes": fontes,
            "slots": {"categoria": cat.get("rotulo"), "regiao": (slots.get("regiao") or {}).get("distrito") or (slots.get("regiao") or {}).get("zona") or "sem preferência",
                      "valor_investimento": slots.get("valor_investimento")},
            "metadados": {"intencao": intent, "chamadas_llm": consumo["chamadas_llm"], "tokens_entrada": consumo["tokens_entrada"], "tokens_saida": consumo["tokens_saida"],
                          "tokens_total": consumo["tokens_entrada"] + consumo["tokens_saida"], "texto_gerado_por": "llm" if (consumo["chamadas_llm"] and not llm_erro) else "modelo_pronto",
                          "llm_erro": llm_erro, "erro": state.get("erro")}}
    return {"response": resp, "ultimo": ultimo, "consumo": consumo, "messages": [AIMessage(content=texto[:600], name="lupa_final")]}


def build_graph(checkpointer=None):
    g = StateGraph(LupaState)
    g.add_node("entender", entender_node)
    g.add_node("analisar", analisar_node)
    g.add_node("redigir", redigir_node)
    g.add_edge(START, "entender")
    g.add_conditional_edges("entender", lambda s: "analisar" if s["intent"] == "pesquisar" else "redigir")
    g.add_conditional_edges("analisar", lambda s: "redigir")
    g.add_edge("redigir", END)
    return g.compile(checkpointer=checkpointer or MemorySaver())  # produção: PostgresSaver


graph = build_graph()


def ask_lupa(pergunta: str, session_id: str = "default", contexto: Optional[dict] = None) -> dict:
    t0 = time.perf_counter()
    inp: dict[str, Any] = {"messages": [HumanMessage(content=pergunta)]}
    if contexto:
        inp["contexto"] = contexto
    res = graph.invoke(inp, config={"configurable": {"thread_id": session_id}})["response"]
    res["metadados"]["tempo_ms"] = int((time.perf_counter() - t0) * 1000)
    res["metadados"]["modelo"] = f"{PROVIDER}/{MODEL_NAME}"
    return {"session_id": session_id, "pergunta": pergunta, **res}


def reset_session(session_id: str) -> None:
    cp = graph.checkpointer
    if hasattr(cp, "delete_thread"):
        cp.delete_thread(session_id)


if __name__ == "__main__":
    sid = "cli-demo"
    print("Lupa (digite 'sair' para encerrar)")
    while (q := input("\nVocê: ").strip()) and q.lower() != "sair":
        out = ask_lupa(q, sid)
        print("\nLupa:", out["resposta_texto"], "\n", json.dumps(out["metadados"], ensure_ascii=False))

def _sanitizar_resposta_texto(texto: str) -> tuple[str, bool]:
    if not texto:
        return "Não foi possível gerar a resposta analítica.", True
    import unicodedata
    def _limpar(s):
        return ''.join(c for c in unicodedata.normalize('NFKD', str(s)) if not unicodedata.combining(c)).casefold()
    t_clean = _limpar(texto)
    proibidos = [
        "demanda", "lucro", "lucrativ", "rentab", "oportunidade",
        "garante", "garantia", "potencial de crescimento", "concorrencia e leve",
        "concorrencia baixa", "concorrencia menor", "sem concorrencia",
        "boa escolha", "otima escolha", "vale a pena"
    ]
    for p in proibidos:
        if p in t_clean:
            return f"O distrito apresenta prioridade de investigação para esta categoria. A oferta mapeada é calculada segundo os critérios territoriais do APOKET. Esta é uma prioridade de investigação, não garantia de mercado.", True
    if texto.strip().endswith('?'):
        texto = texto.strip().rstrip('?') + '.'
    return texto, False
