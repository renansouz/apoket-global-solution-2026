#!/usr/bin/env python3
"""Converte arquivos versionados do Renan em dados públicos de demonstração para React.
Executar na raiz do repositório: python frontend/scripts/generate_demo.py
"""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "data" / "sample"
DEST = ROOT / "frontend" / "src" / "data" / "demo.json"

def read_csv(name):
    with (SAMPLE / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))

def num(value, as_int=False):
    if value is None or value == "":
        return None
    return int(value) if as_int else float(value)

def main():
    metadata = json.loads((SAMPLE / "v0_metadata.json").read_text(encoding="utf-8"))
    wanted = set(metadata["demo_district_codes"])
    district_rows = [r for r in read_csv("distritos_v0.csv") if r["district_code"] in wanted]
    # código IBGE jamais é convertido para número
    districts=[]
    for r in district_rows:
        obj = {"district_code":r["district_code"], "district_name":r["district_name"], "population":num(r["population"], True), "households":num(r["households"], True)}
        for cat in ("pharmacy","gym"):
            for col in (f"{cat}_count_osm", f"{cat}_count_ov75"):
                obj[col]=num(r.get(col), True)
            for col in (f"{cat}_per_10k_osm", f"{cat}_per_10k_ov75"):
                obj[col]=num(r.get(col))
        districts.append(obj)
    points=[]
    for r in read_csv("estabelecimentos_v0.csv"):
        if r["district_code"] not in wanted or not r["lat"] or not r["lon"]:
            continue
        points.append({
            "id": f'{r["source"]}/{r["source_id"]}',
            "district_code": r["district_code"],
            "source": r["source"], "category": r["category"], "name":r["name"],
            "lat":num(r["lat"]), "lon":num(r["lon"]), "confidence":num(r["confidence"])
        })
    sectors=[]
    for r in read_csv("setores_v0.csv"):
        if r["district_code"] not in wanted or not r.get("rep_lat") or not r.get("rep_lon") or r.get("is_simulated", "False").lower() == "true":
            continue
        sectors.append({
            "sector_code":r["sector_code"], "district_code":r["district_code"],
            "lat":num(r["rep_lat"]), "lon":num(r["rep_lon"]),
            "population":num(r["population"], True),
            "pharmacy_nearest_m_ov75":num(r.get("pharmacy_nearest_m_ov75")),
            "gym_nearest_m_ov75":num(r.get("gym_nearest_m_ov75")),
        })
    result={"metadata":{"contract_version":metadata["contract_version"], "generated_at_utc":metadata["generated_at_utc"], "limitations":metadata["limitations"], "rows":metadata["rows"]},
        "districts":sorted(districts,key=lambda r:r["district_name"]), "points":points, "sectors":sectors}
    DEST.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")),encoding="utf-8")
    print(f"Generated {DEST.relative_to(ROOT)}: {len(districts)} districts, {len(points)} points, {len(sectors)} sectors")

if __name__ == "__main__": main()
