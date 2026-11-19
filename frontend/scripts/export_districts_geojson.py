#!/usr/bin/env python3
"""Gera frontend/public/data/districts.geojson com os 96 distritos do município de São Paulo (EPSG:4326).

Fonte geográfica: malha de distritos do IBGE (Censo 2022) em GeoPackage.
Fonte da lista oficial de distritos: data/exports/etl_v1/distritos_eda_ml.parquet.

Uso (na raiz do repositório):
    python3 frontend/scripts/export_districts_geojson.py
    python3 frontend/scripts/export_districts_geojson.py --source caminho.gpkg --tolerance 25

Requer geopandas (pip install geopandas pyogrio). Nenhum dado é inventado:
qualquer inconsistência (distrito ausente, duplicado, geometria vazia) interrompe o script.
"""
from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT / "data" / "raw" / "ibge" / "SP_distritos_CD2022.gpkg"
DISTRICTS_PARQUET = ROOT / "data" / "exports" / "etl_v1" / "distritos_eda_ml.parquet"
TARGET = ROOT / "frontend" / "public" / "data" / "districts.geojson"

CODE_CANDIDATES = ["CD_DIST", "cd_dist", "CD_DISTRITO", "district_code"]
NAME_CANDIDATES = ["NM_DIST", "nm_dist", "NM_DISTRITO", "district_name"]
AREA_CANDIDATES = ["AREA_KM2", "area_km2"]


def fail(message: str) -> None:
    print(f"ERRO: {message}", file=sys.stderr)
    raise SystemExit(1)


def normalize(text) -> str:
    decomposed = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold().strip()


def pick(columns, candidates):
    for candidate in candidates:
        if candidate in columns:
            return candidate
    return None


def round_coords(node, digits: int):
    if isinstance(node, (list, tuple)):
        if node and isinstance(node[0], (int, float)):
            return [round(float(x), digits) for x in node]
        return [round_coords(item, digits) for item in node]
    return node


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="GeoPackage dos distritos")
    parser.add_argument("--tolerance", type=float, default=20.0, help="simplificação em metros (padrão: 20)")
    parser.add_argument("--digits", type=int, default=5, help="casas decimais das coordenadas (padrão: 5)")
    args = parser.parse_args()

    if not args.source.exists():
        fail(f"arquivo não encontrado: {args.source}")
    if not DISTRICTS_PARQUET.exists():
        fail(f"arquivo não encontrado: {DISTRICTS_PARQUET}")

    try:
        import geopandas as gpd
    except ImportError:
        fail("geopandas não está instalado neste ambiente Python. Instale com: pip install geopandas pyogrio")

    official = pd.read_parquet(DISTRICTS_PARQUET, columns=["cd_dist", "nm_dist"])
    official["cd_dist"] = official["cd_dist"].astype(str).str.strip()
    if len(official) != 96 or official["cd_dist"].duplicated().any():
        fail(f"a lista oficial deveria ter 96 distritos únicos; tem {len(official)}")
    names = dict(zip(official["cd_dist"], official["nm_dist"]))
    wanted = set(names)

    geo = gpd.read_file(args.source)
    print(f"Fonte: {args.source.relative_to(ROOT)} ({len(geo)} feições)")
    print(f"Colunas: {', '.join(str(c) for c in geo.columns)}")
    try:
        import pyogrio

        print(f"Camadas no arquivo: {len(pyogrio.list_layers(args.source))}")
    except Exception:  # noqa: BLE001 - informação opcional
        pass

    if geo.crs is None:
        fail("o arquivo não informa o CRS; não é seguro reprojetar.")

    code_col = pick(geo.columns, CODE_CANDIDATES)
    if not code_col:
        fail(f"nenhuma coluna de código distrital encontrada (procurei {CODE_CANDIDATES}).")
    name_col = pick(geo.columns, NAME_CANDIDATES)
    area_col = pick(geo.columns, AREA_CANDIDATES)

    geo["cd_dist"] = geo[code_col].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    geo = geo[geo["cd_dist"].isin(wanted)].copy()

    missing = sorted(wanted - set(geo["cd_dist"]))
    if missing:
        fail(f"{len(missing)} distrito(s) da lista oficial não estão na malha: {missing[:10]}")
    if geo["cd_dist"].duplicated().any():
        fail("há códigos distritais duplicados na malha filtrada.")

    if name_col:
        mismatches = [
            (row["cd_dist"], row[name_col], names[row["cd_dist"]])
            for _, row in geo.iterrows()
            if normalize(row[name_col]) != normalize(names[row["cd_dist"]])
        ]
        if mismatches:
            print(f"Aviso: {len(mismatches)} nome(s) diferem entre a malha e o ETL (usando o nome do ETL):")
            for code, gpkg_name, etl_name in mismatches[:10]:
                print(f"  {code}: malha='{gpkg_name}' etl='{etl_name}'")

    if geo.geometry.isna().any() or geo.geometry.is_empty.any():
        fail("há geometrias nulas ou vazias entre os 96 distritos.")
    invalid = ~geo.geometry.is_valid
    if invalid.any():
        print(f"Aviso: {int(invalid.sum())} geometria(s) inválida(s); aplicando make_valid.")
        geo["geometry"] = geo.geometry.make_valid()

    geo["nm_dist"] = geo["cd_dist"].map(names)

    # Simplificação em metros (SIRGAS 2000 / UTM 23S), preservando a topologia.
    projected = geo.to_crs(epsg=31983)
    projected["geometry"] = projected.geometry.simplify(args.tolerance, preserve_topology=True)
    if projected.geometry.is_empty.any() or not projected.geometry.is_valid.all():
        fail("a simplificação gerou geometrias vazias ou inválidas; reduza --tolerance.")
    geo = projected.to_crs(epsg=4326)

    if (~geo.geometry.geom_type.isin(["Polygon", "MultiPolygon"])).any():
        fail("há geometrias que não são Polygon/MultiPolygon.")

    keep = ["cd_dist", "nm_dist"]
    if area_col:
        geo["area_km2"] = pd.to_numeric(geo[area_col], errors="coerce").round(3)
        keep.append("area_km2")
    geo = geo.sort_values("cd_dist")[keep + ["geometry"]]

    collection = json.loads(geo.to_json(drop_id=True, ensure_ascii=False))
    for feature in collection["features"]:
        feature["geometry"]["coordinates"] = round_coords(feature["geometry"]["coordinates"], args.digits)
    collection["name"] = "distritos_municipio_sao_paulo"

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(
        json.dumps(collection, ensure_ascii=False, separators=(",", ":"), allow_nan=False),
        encoding="utf-8",
    )

    size_kb = TARGET.stat().st_size / 1024
    minx, miny, maxx, maxy = geo.total_bounds
    print(f"Gerado: {TARGET.relative_to(ROOT)}")
    print(f"  distritos: {len(geo)} | EPSG:4326 | tolerância: {args.tolerance:g} m | tamanho: {size_kb:,.0f} kB")
    print(f"  limites: lon {minx:.4f} a {maxx:.4f} | lat {miny:.4f} a {maxy:.4f}")
    print(f"  área incluída: {'sim (' + area_col + ')' if area_col else 'não (coluna ausente na malha)'}")
    if size_kb > 1500:
        print("Aviso: arquivo acima de 1,5 MB; considere aumentar --tolerance.")
    print("Conferir nome, versão e licença da fonte geográfica (IBGE) antes da entrega.")


if __name__ == "__main__":
    main()
