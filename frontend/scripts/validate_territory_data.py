#!/usr/bin/env python3
"""Valida frontend/public/data/districts.geojson e districts.json.

Uso (na raiz do repositório):
    python3 frontend/scripts/validate_territory_data.py

Sai com código 1 se houver falha. Avisos não interrompem.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "frontend" / "public" / "data"
GEOJSON = DATA / "districts.geojson"
JSON_DATA = DATA / "districts.json"
MANIFEST = ROOT / "data" / "exports" / "etl_v1" / "manifesto.json"

CODE_RE = re.compile(r"^\d{7,12}$")
# Caixa aproximada do município de São Paulo.
LON_RANGE = (-46.95, -46.30)
LAT_RANGE = (-24.10, -23.30)

failures: list[str] = []
warnings: list[str] = []


def check(condition: bool, message: str) -> None:
    if not condition:
        failures.append(message)


def warn(condition: bool, message: str) -> None:
    if not condition:
        warnings.append(message)


def reject_constant(name: str):
    raise ValueError(f"constante JSON inválida: {name}")


def load(path: Path):
    if not path.exists():
        failures.append(f"arquivo não encontrado: {path.relative_to(ROOT)}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)
    except ValueError as error:
        failures.append(f"{path.name}: JSON inválido ({error})")
        return None


def points(coordinates):
    if coordinates and isinstance(coordinates[0], (int, float)):
        yield coordinates
        return
    for item in coordinates:
        yield from points(item)


def main() -> None:
    geo = load(GEOJSON)
    data = load(JSON_DATA)

    geo_codes: dict[str, str] = {}
    if geo is not None:
        features = geo.get("features", [])
        check(geo.get("type") == "FeatureCollection", "GeoJSON não é FeatureCollection")
        check(len(features) == 96, f"GeoJSON deveria ter 96 feições; tem {len(features)}")
        out_of_range = 0
        total_points = 0
        for feature in features:
            props = feature.get("properties") or {}
            code = props.get("cd_dist")
            check(isinstance(code, str) and bool(CODE_RE.match(code or "")), f"cd_dist inválido: {code!r}")
            check(isinstance(props.get("nm_dist"), str) and bool(props.get("nm_dist")), f"nm_dist ausente em {code}")
            geo_codes[str(code)] = props.get("nm_dist")
            geometry = feature.get("geometry") or {}
            check(geometry.get("type") in ("Polygon", "MultiPolygon"), f"geometria inesperada em {code}: {geometry.get('type')}")
            for lon, lat, *_ in points(geometry.get("coordinates", [])):
                total_points += 1
                if not (LON_RANGE[0] <= lon <= LON_RANGE[1] and LAT_RANGE[0] <= lat <= LAT_RANGE[1]):
                    out_of_range += 1
        check(len(geo_codes) == len(features), "há códigos duplicados no GeoJSON")
        check(out_of_range == 0, f"{out_of_range} coordenadas fora da caixa de São Paulo (confira o CRS)")
        print(f"GeoJSON: {len(features)} feições, {total_points:,} vértices, {GEOJSON.stat().st_size / 1024:,.0f} kB")

    if data is not None:
        districts = data.get("distritos", [])
        meta = data.get("meta", {})
        check(len(districts) == 96, f"JSON deveria ter 96 distritos; tem {len(districts)}")
        codes = [d.get("cd_dist") for d in districts]
        check(len(set(codes)) == len(codes), "há códigos duplicados no JSON")
        check(all(isinstance(c, str) and CODE_RE.match(c) for c in codes), "há cd_dist inválido no JSON")

        if geo_codes:
            only_geo = sorted(set(geo_codes) - set(codes))
            only_json = sorted(set(codes) - set(geo_codes))
            check(not only_geo, f"distritos só no GeoJSON: {only_geo[:5]}")
            check(not only_json, f"distritos só no JSON: {only_json[:5]}")
            for d in districts:
                if d["cd_dist"] in geo_codes:
                    warn(geo_codes[d["cd_dist"]] == d["nm_dist"], f"nome difere entre arquivos em {d['cd_dist']}")

        # campos essenciais e contagem de nulos
        required = {
            "populacao": lambda d: d["populacao"],
            "domicilios": lambda d: d["domicilios"],
            "renda_media_responsavel": lambda d: d["renda_media_responsavel"],
            "ipvs.pct_alta_muito_alta": lambda d: d["ipvs"]["pct_alta_muito_alta"],
            "comercial.pontos_mapeados": lambda d: d["comercial"]["pontos_mapeados"],
            "cluster.id": lambda d: d["cluster"]["id"],
        }
        print("Nulos por campo (de 96):")
        for name, getter in required.items():
            nulls = sum(1 for d in districts if getter(d) is None)
            print(f"  {name}: {nulls}")
            check(name not in ("populacao", "cluster.id") or nulls == 0, f"{name} não pode ter nulos")
            warn(nulls == 0, f"{name} tem {nulls} valor(es) nulo(s)")

        # oferta por categoria
        for categoria in meta.get("categorias_oferta", []):
            with_data = [d for d in districts if d["oferta"].get(categoria)]
            niveis = sorted({n for d in districts for n in d["oferta"].get(categoria, {})})
            print(f"Oferta {categoria}: {len(with_data)}/96 distritos, níveis {niveis}")
            check(len(with_data) == 96, f"oferta de {categoria} incompleta: {len(with_data)}/96")

        # população total x manifesto
        total = sum(d["populacao"] or 0 for d in districts)
        if MANIFEST.exists():
            expected = json.loads(MANIFEST.read_text(encoding="utf-8")).get("auditoria", {}).get("populacao")
            print(f"População: soma={total:,} manifesto={expected:,}" if expected else f"População: soma={total:,}")
            check(expected is None or total == expected, "a soma da população difere do manifesto")

        counts = Counter(d["cluster"]["id"] for d in districts)
        print(f"Clusters: {dict(sorted(counts.items(), key=lambda kv: str(kv[0])))}")
        warn(counts == {0: 45, 1: 51}, "distribuição de clusters difere de 45/51 (documentação do ML v2)")

        # conferência com uma resposta real da Lupa (informativa, não é teste fixo)
        by_code = {d["cd_dist"]: d for d in districts}
        print("Conferência com respostas reais da Lupa (informativa):")
        for code, label in (("355030830", "Grajaú"), ("355030825", "Cidade Tiradentes")):
            d = by_code.get(code)
            if not d:
                warnings.append(f"{label} ({code}) não encontrado")
                continue
            pharmacy = d["oferta"].get("pharmacy", {})
            resumo = {nivel: (v["pontos_mapeados"], v["por_10mil"]) for nivel, v in pharmacy.items()}
            print(f"  {label}: população={d['populacao']} | farmácias (pontos, por 10 mil) por nível={resumo}")

        sources = meta.get("arquivos_de_origem", {})
        print(f"Arquivos de origem registrados: {len(sources)} | JSON: {JSON_DATA.stat().st_size / 1024:,.0f} kB")

    print()
    for message in warnings:
        print(f"AVISO: {message}")
    for message in failures:
        print(f"FALHA: {message}")
    if failures:
        print(f"\n{len(failures)} falha(s).")
        sys.exit(1)
    print("Validação concluída sem falhas." + (f" ({len(warnings)} aviso(s))" if warnings else ""))


if __name__ == "__main__":
    main()
