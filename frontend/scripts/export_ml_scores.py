#!/usr/bin/env python3
"""Gera frontend/public/data/ml_scores.json com o score de triagem dos 96 distritos.

Chama apoket_ml_v2.recomendar(top=96, pop_min=0, salvar=False) por categoria.
O score NAO e recalculado aqui: o valor exportado e exatamente o devolvido pelo modulo de ML.
Valor ausente continua ausente. Qualquer inconsistencia interrompe o script sem gravar nada.

Uso (na raiz do repositorio):
    python3 frontend/scripts/export_ml_scores.py
    python3 frontend/scripts/export_ml_scores.py --categories pharmacy gym
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ML_DIR = ROOT / "src" / "citizentech" / "ml"
GEOJSON = ROOT / "frontend" / "public" / "data" / "districts.geojson"
TARGET = ROOT / "frontend" / "public" / "data" / "ml_scores.json"

DEFAULT_CATEGORIES = ["pharmacy", "gym"]
NIVEL = "taxonomia"
CODE_RE = re.compile(r"^\d{9}$")


def fail(message: str) -> None:
    print(f"ERRO: {message}", file=sys.stderr)
    raise SystemExit(1)


def official_codes() -> set:
    if not GEOJSON.exists():
        fail(f"arquivo nao encontrado: {GEOJSON}")
    data = json.loads(GEOJSON.read_text(encoding="utf-8"))
    try:
        codes = [str(f["properties"]["cd_dist"]) for f in data["features"]]
    except (KeyError, TypeError):
        fail("districts.geojson fora do formato esperado (features[].properties.cd_dist)")
    if len(codes) != 96 or len(set(codes)) != 96:
        fail(f"districts.geojson deveria ter 96 distritos unicos; tem {len(set(codes))}")
    return set(codes)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--categories", nargs="+", default=DEFAULT_CATEGORIES)
    args = parser.parse_args()

    if not (ML_DIR / "apoket_ml_v2.py").exists():
        fail(f"modulo nao encontrado: {ML_DIR / 'apoket_ml_v2.py'}")
    if not (ML_DIR / "apoket_ml.py").exists():
        fail(f"apoket_ml.py nao esta em {ML_DIR}; ajuste ML_DIR no script")
    sys.path.insert(0, str(ML_DIR))

    import apoket_ml_v2 as ml

    expected = official_codes()
    categories = {}
    summary = []

    for categoria in args.categories:
        result = ml.recomendar(NIVEL, categoria, top=96, pop_min=0, salvar=False)
        items = result.get("resultados", [])

        codes = [str(item["cd_dist"]) for item in items]
        bad = [c for c in codes if not CODE_RE.match(c)]
        if bad:
            fail(f"{categoria}: codigos invalidos: {bad[:5]}")
        if len(codes) != 96 or len(set(codes)) != 96:
            fail(f"{categoria}: esperado 96 distritos unicos; veio {len(set(codes))} ({len(codes)} linhas)")
        if set(codes) != expected:
            missing = sorted(expected - set(codes))[:5]
            extra = sorted(set(codes) - expected)[:5]
            fail(f"{categoria}: distritos diferem do geojson. Faltam {missing}; sobram {extra}")

        scores = {}
        for item in items:
            score = item.get("score_triagem_0_100")
            if not isinstance(score, (int, float)) or not 0 <= score <= 100:
                fail(f"{categoria}: score invalido em {item['cd_dist']}: {score!r}")
            scores[str(item["cd_dist"])] = {
                "score": score,
                "lacuna_relativa": item.get("lacuna_relativa"),
                "populacao_relativa": item.get("populacao_relativa"),
                "pontos_categoria": item.get("pontos_categoria"),
                "oferta_por_10mil": item.get("oferta_por_10mil"),
            }

        ordered = sorted(scores.items(), key=lambda kv: -kv[1]["score"])
        rank = 0
        previous = None
        for position, (code, entry) in enumerate(ordered, start=1):
            if entry["score"] != previous:
                rank = position
                previous = entry["score"]
            entry["posicao_score_decrescente"] = rank

        categories[categoria] = {
            "nivel": result.get("nivel"),
            "total_pontos_categoria": result.get("total_pontos_categoria"),
            "referencia_municipal_10mil": result.get("referencia_municipal_10mil"),
            "distritos_com_zero_pontos": sum(1 for e in scores.values() if e["pontos_categoria"] == 0),
            "scores": scores,
        }
        values = [e["score"] for e in scores.values()]
        summary.append((categoria, len(scores), min(values), max(values), categories[categoria]["distritos_com_zero_pontos"]))

    output = {
        "meta": {
            "versao": "apoket_recomendacao_v2",
            "tipo": "triagem_distrital",
            "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "nivel_categoria": NIVEL,
            "formula": "100 * (0,5625 * lacuna_relativa + 0,4375 * populacao_relativa)",
            "pesos_renormalizados": {"lacuna": 0.5625, "populacao": 0.4375},
            "competitividade_local_disponivel": False,
            "interpretacao": "Prioridade de investigacao territorial. Nao e probabilidade de lucro nem previsao de demanda.",
            "limitacoes": [
                "Concorrencia por raio nao entra no calculo.",
                "Distrito com zero pontos mapeados tem lacuna maxima; isso nao prova ausencia de oferta.",
                "Pontos mapeados nao equivalem a estabelecimentos em funcionamento.",
            ],
            "distritos": 96,
        },
        "categorias": categories,
    }

    TARGET.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"OK: {TARGET}")
    print(f"{'categoria':<12}{'distritos':>10}{'min':>10}{'max':>10}{'zero pts':>10}")
    for categoria, n, low, high, zero in summary:
        print(f"{categoria:<12}{n:>10}{low:>10.2f}{high:>10.2f}{zero:>10}")


if __name__ == "__main__":
    main()
