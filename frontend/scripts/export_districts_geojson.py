#!/usr/bin/env python3
"""Converte malha distrital do Renan em GeoJSON WGS84 para T03 (React/Leaflet).

Uso na raiz do repositório:
    python frontend/scripts/export_districts_geojson.py data/raw/ibge/SP_distritos_CD2022.gpkg

Requer geopandas instalado no ambiente Python da engenharia de dados.
A origem deve ser conferida com o Renan. Gerar a partir de setores
não equivale a provar correspondência com limites administrativos oficiais.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "frontend" / "public" / "data" / "districts.geojson"
SAMPLE = ROOT / "data" / "sample" / "v0_metadata.json"
DISTRICTS = ROOT / "data" / "sample" / "distritos_v0.csv"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="GeoPackage, Shapefile ou GeoJSON com distritos")
    args = parser.parse_args()
    if not args.source.exists():
        parser.error(f"arquivo não encontrado: {args.source}")
    import csv
    import geopandas as gpd

    metadata = json.loads(SAMPLE.read_text(encoding="utf-8"))
    wanted = set(metadata["demo_district_codes"])
    with DISTRICTS.open(encoding="utf-8-sig", newline="") as fp:
        districts = {r["district_code"]:r["district_name"] for r in csv.DictReader(fp) if r["district_code"] in wanted}
    geo = gpd.read_file(args.source)
    if geo.crs is None:
        raise SystemExit("O arquivo não informa CRS; solicite ao Renan a projeção de origem.")
    code_col = next((c for c in ["CD_DIST", "district_code", "cd_dist"] if c in geo.columns), None)
    if not code_col:
        raise SystemExit("Malha sem coluna CD_DIST/district_code; não é possível associar ao IBGE.")
    geo["district_code"] = geo[code_col].astype(str).str.strip()
    geo = geo[geo["district_code"].isin(wanted)].copy()
    found = set(geo["district_code"])
    if found != wanted or len(geo) != len(wanted):
        raise SystemExit(f"Esperava exatamente os três distritos {sorted(wanted)}; recebi {sorted(found)} ({len(geo)} geometrias).")
    if geo.geometry.isna().any() or geo.geometry.is_empty.any() or not geo.geometry.is_valid.all():
        raise SystemExit("Há geometrias inválidas ou vazias; peça revisão da malha antes da exportação.")
    geo["district_name"] = geo["district_code"].map(districts)
    # Simplificação em metros para reduzir peso sem criar uma fronteira manual.
    geo = geo.to_crs(epsg=31983)
    geo["geometry"] = geo.geometry.simplify(tolerance=12, preserve_topology=True)
    geo = geo.to_crs(epsg=4326)
    geo = geo[["district_code", "district_name", "geometry"]]
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(geo.to_json(drop_id=True, ensure_ascii=False),encoding="utf-8")
    print(f"Gerado: {TARGET.relative_to(ROOT)} ({len(geo)} distritos, EPSG:4326)")
    print("Conferir o nome, versão e a licença da fonte geográfica antes da entrega.")

if __name__ == '__main__':
    main()
