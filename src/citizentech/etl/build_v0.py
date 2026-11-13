"""Gera a amostra v0 do APOKET a partir dos dados brutos em data/raw/.

Atalho consciente: o plano original passava pelo PostGIS. Para destravar o time,
a v0 sai direto dos arquivos. A carga no banco (R06) vem depois.

Contrato: docs/data-contract.md
Uso (na raiz do repositório):  python src/citizentech/etl/build_v0.py
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import shapely

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw"
INPUTS = {
    "ibge_malha_sp": RAW / "ibge" / "SP_setores_CD2022.gpkg",
    "ibge_agregados_basico": RAW / "ibge" / "Agregados_por_setores_basico_BR_20260520.zip",
    "osm_overpass": RAW / "osm" / "overpass_pharmacy_gym_sp.json",
    "overture_places": RAW / "overture" / "places_pharmacy_gym_sp_2026-10-21.0.parquet",
}

MUN = "3550308"  # município de São Paulo
DEMO_DISTRICTS = {"355030837", "355030853", "355030880"}  # Itaquera, Mooca, Tatuapé
CRS_GEO, CRS_SRC, CRS_M = 4326, 4674, 31983
CATEGORIES = ["pharmacy", "gym"]
OV_CUTS = {"ov50": 0.50, "ov75": 0.75, "ov90": 0.90}
VARIANTS = ["osm", *OV_CUTS]
NEAREST_VARIANTS = ["osm", "ov75"]
CONTRACT_VERSION = "v0"


def _require(cond: bool, msg: str) -> None:
    if not cond:
        raise ValueError(msg)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------- setores
def _polygonal(geom):
    """Mantém só as partes poligonais de uma geometria corrigida por make_valid."""
    parts = [p for p in shapely.get_parts(geom) if p.geom_type in ("Polygon", "MultiPolygon")]
    _require(bool(parts), "geometria sem parte poligonal após make_valid")
    return parts[0] if len(parts) == 1 else shapely.union_all(parts)


def fix_geometries(sec: gpd.GeoDataFrame):
    """Corrige geometrias inválidas e devolve a lista de correções (rastreabilidade)."""
    sec = sec.copy()
    invalid = ~sec.geometry.is_valid
    fixes = []
    for i in sec.index[invalid]:
        before = sec.at[i, "geometry"]
        after = _polygonal(shapely.make_valid(before))
        fixes.append({
            "sector_code": sec.at[i, "CD_SETOR"],
            "reason": shapely.is_valid_reason(before),
            "type_before": before.geom_type,
            "type_after": after.geom_type,
            "area_ratio_after_before": float(after.area / before.area) if before.area else None,
        })
        sec.at[i, "geometry"] = after
    _require(bool(sec.geometry.is_valid.all()), "ainda há geometrias inválidas")
    return sec, fixes


def load_sectors() -> gpd.GeoDataFrame:
    """Atributos vêm do CSV do IBGE (conferido contra o oficial); a malha dá só a geometria."""
    csv = pd.read_csv(
        INPUTS["ibge_agregados_basico"], sep=";", encoding="latin-1", dtype=str,
        keep_default_na=False,
        usecols=["CD_SETOR", "CD_SIT", "CD_TIPO", "AREA_KM2", "CD_MUN", "CD_DIST", "NM_DIST",
                 "v0001", "v0002"],
    )
    csv = csv[csv["CD_MUN"] == MUN].copy()
    csv["population"] = pd.to_numeric(csv["v0001"], errors="raise").astype("int64")
    csv["households"] = pd.to_numeric(csv["v0002"], errors="raise").astype("int64")
    csv["area_km2"] = pd.to_numeric(csv["AREA_KM2"].str.replace(",", ".", regex=False),
                                    errors="raise")
    geo = pyogrio.read_dataframe(INPUTS["ibge_malha_sp"], where=f"CD_MUN = '{MUN}'",
                                 columns=["CD_SETOR"])
    sec = geo.merge(csv.drop(columns=["v0001", "v0002", "AREA_KM2", "CD_MUN"]),
                    on="CD_SETOR", how="inner", validate="one_to_one")
    _require(len(sec) == len(csv) == len(geo), "setores do CSV e da malha não coincidem")
    return sec


# ------------------------------------------------------------- estabelecimentos
def load_osm():
    d = json.load(open(INPUTS["osm_overpass"], encoding="utf-8"))
    rows, both, skipped = [], 0, 0
    for e in d["elements"]:
        t = e.get("tags", {})
        ph, gy = t.get("amenity") == "pharmacy", t.get("leisure") == "fitness_centre"
        if not (ph or gy):
            skipped += 1
            continue
        both += int(ph and gy)  # elemento com as duas tags conta como farmácia
        if e["type"] == "node":
            lat, lon = e["lat"], e["lon"]
        else:
            center = e.get("center")
            _require(center is not None, f"{e['type']}/{e['id']} sem center")
            lat, lon = center["lat"], center["lon"]
        rows.append({"source": "osm", "source_id": f"{e['type']}/{e['id']}",
                     "category": "pharmacy" if ph else "gym", "name": t.get("name"),
                     "lon": lon, "lat": lat, "confidence": np.nan,
                     "provider": "OpenStreetMap", "license": "ODbL-1.0"})
    meta = {"osm_base": d["osm3s"]["timestamp_osm_base"], "elements": len(d["elements"]),
            "elements_with_both_tags": both, "elements_skipped": skipped}
    return pd.DataFrame(rows), meta


def _provider_license(sources):
    """Provedor de dados do registro: a entrada de `sources` SEM `property` (descreve o
    registro inteiro). A outra entrada ('/properties/confidence', dataset 'Overture')
    descreve só a confiança e não é um provedor de dados. Escolhe pelo conteúdo, não pela posição."""
    for s in sources:
        if not s.get("property"):
            return s.get("dataset"), s.get("license")
    return None, None


def load_overture():
    df = pd.read_parquet(INPUTS["overture_places"],
                         columns=["id", "name", "taxonomy_primary", "basic_category",
                                  "confidence", "lon", "lat", "sources"])
    pl = df["sources"].map(_provider_license)
    provider = pl.map(lambda x: x[0])
    licence = pl.map(lambda x: x[1])
    _require(bool(provider.notna().all() and licence.notna().all()),
             "registro do Overture sem entrada de provedor em sources")
    is_ph = df["basic_category"] == "pharmacy_and_drug_store"
    is_gy = df["taxonomy_primary"] == "gym"
    keep = is_ph | is_gy
    out = pd.DataFrame({
        "source": "overture", "source_id": df["id"],
        "provider": provider, "license": licence,
        "category": np.where(is_ph, "pharmacy", "gym"),
        "name": df["name"], "lon": df["lon"], "lat": df["lat"],
        "confidence": df["confidence"].astype("float64"),
    })[keep].reset_index(drop=True)
    return out, {"rows_in_file": len(df), "rows_kept": int(keep.sum()),
                 "providers": out["provider"].value_counts().to_dict()}


def assign_sectors(est: pd.DataFrame, sec: gpd.GeoDataFrame) -> pd.DataFrame:
    """Liga cada ponto ao setor onde cai. Fora do município => sector_code nulo."""
    pts = gpd.GeoDataFrame(est, geometry=gpd.points_from_xy(est["lon"], est["lat"]),
                           crs=CRS_GEO).to_crs(CRS_SRC)
    j = gpd.sjoin(pts, sec[["CD_SETOR", "CD_DIST", "geometry"]], how="left", predicate="within")
    _require(j.index.is_unique, "ponto caiu em mais de um setor")
    est = est.copy()
    est["sector_code"] = j["CD_SETOR"].astype("string")
    est["district_code"] = j["CD_DIST"].astype("string")
    est["in_municipality"] = est["sector_code"].notna()
    return est


def variant_mask(est: pd.DataFrame, variant: str) -> pd.Series:
    if variant == "osm":
        return est["source"] == "osm"
    return (est["source"] == "overture") & (est["confidence"] >= OV_CUTS[variant])


def nearest_m(rep_m: gpd.GeoSeries, est: pd.DataFrame, mask: pd.Series) -> pd.Series:
    """Distância em linha reta (m, EPSG:31983) do ponto do setor ao estabelecimento mais próximo."""
    pts = est[mask]
    if pts.empty:
        return pd.Series(np.nan, index=rep_m.index)
    right = gpd.GeoDataFrame(geometry=gpd.points_from_xy(pts["lon"], pts["lat"]),
                             crs=CRS_GEO).to_crs(CRS_M)
    left = gpd.GeoDataFrame(geometry=rep_m)
    j = gpd.sjoin_nearest(left, right, how="left", distance_col="d")
    return j.groupby(level=0)["d"].min().reindex(rep_m.index)


# ---------------------------------------------------------------------- tabelas
def build_tables(sec, est, source_label):
    sec_m = sec.to_crs(CRS_M)
    rep_m = sec_m.geometry.representative_point()  # garantidamente dentro do polígono
    rep_geo = rep_m.to_crs(CRS_GEO)

    setores = pd.DataFrame({
        "sector_code": sec["CD_SETOR"], "district_code": sec["CD_DIST"],
        "district_name": sec["NM_DIST"], "municipality_code": MUN,
        "area_km2": sec["area_km2"], "sector_type_code": sec["CD_TIPO"],
        "situation_code": sec["CD_SIT"], "population": sec["population"],
        "households": sec["households"], "rep_lon": rep_geo.x, "rep_lat": rep_geo.y,
    }, index=sec.index)

    count_cols = []
    for cat in CATEGORIES:
        for v in VARIANTS:
            m = est["in_municipality"] & (est["category"] == cat) & variant_mask(est, v)
            counts = est[m].groupby("sector_code").size()
            col = f"{cat}_count_{v}"
            setores[col] = setores["sector_code"].map(counts).fillna(0).astype("int64")
            count_cols.append(col)
        for v in NEAREST_VARIANTS:  # inclui pontos da margem, fora do município
            m = (est["category"] == cat) & variant_mask(est, v)
            setores[f"{cat}_nearest_m_{v}"] = nearest_m(rep_m, est, m)

    setores["is_demo_district"] = setores["district_code"].isin(DEMO_DISTRICTS)
    setores["is_simulated"] = False
    setores["data_source"] = source_label
    setores["reference_year"] = 2022
    setores = setores.reset_index(drop=True)

    distritos = setores.groupby(["district_code", "district_name"], as_index=False).agg(
        sectors=("sector_code", "count"), population=("population", "sum"),
        households=("households", "sum"), **{c: (c, "sum") for c in count_cols})
    pop = distritos["population"].where(distritos["population"] > 0)  # população 0 => NULL
    for cat in CATEGORIES:
        for v in VARIANTS:
            distritos[f"{cat}_per_10k_{v}"] = distritos[f"{cat}_count_{v}"] / pop * 10000
    distritos["is_demo_district"] = distritos["district_code"].isin(DEMO_DISTRICTS)

    estab = est[["source", "source_id", "provider", "license", "category", "name", "lon", "lat",
                 "confidence", "sector_code", "district_code", "in_municipality"]].copy()
    return setores, distritos, estab, count_cols


def check_invariants(setores, est):
    """Falha em voz alta se as contagens por setor não fecharem com os pontos."""
    _require(bool(setores["sector_code"].is_unique), "sector_code duplicado")
    _require(bool((setores["population"] >= 0).all()), "população negativa")
    _require(bool(est["in_municipality"].eq(est["sector_code"].notna()).all()),
             "in_municipality inconsistente")
    for cat in CATEGORIES:
        for v in VARIANTS:
            esperado = int((est["in_municipality"] & (est["category"] == cat)
                            & variant_mask(est, v)).sum())
            obtido = int(setores[f"{cat}_count_{v}"].sum())
            _require(esperado == obtido, f"{cat}/{v}: pontos={esperado} != soma dos setores={obtido}")


def write_tables(tables: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_parquet(out_dir / f"{name}.parquet", index=False)
        df.to_csv(out_dir / f"{name}.csv", index=False)


def main() -> None:
    sec, fixes = fix_geometries(load_sectors())
    osm, osm_meta = load_osm()
    ov, ov_meta = load_overture()
    est = assign_sectors(pd.concat([osm, ov], ignore_index=True), sec)

    label = (f"IBGE Censo 2022 agregados 20260520 + malha 2024; "
             f"OSM osm_base {osm_meta['osm_base']}; Overture 2026-10-21.0")
    setores, distritos, estab, _ = build_tables(sec, est, label)
    check_invariants(setores, est)

    full = {"setores_v0": setores, "distritos_v0": distritos, "estabelecimentos_v0": estab}
    # Amostra versionada: setores e estabelecimentos dos 3 distritos; distritos: todos (96 linhas)
    sample = {
        "setores_v0": setores[setores["is_demo_district"]],
        "distritos_v0": distritos,
        "estabelecimentos_v0": estab[estab["district_code"].isin(DEMO_DISTRICTS)],
    }
    write_tables(full, ROOT / "data" / "exports")
    write_tables(sample, ROOT / "data" / "sample")

    meta = {
        "contract_version": CONTRACT_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "municipality_code": MUN,
        "demo_district_codes": sorted(DEMO_DISTRICTS),
        "confidence_cuts_overture": OV_CUTS,
        "inputs": {k: {"file": str(p.relative_to(ROOT)), "sha256": sha256(p)}
                   for k, p in INPUTS.items()},
        "osm": osm_meta,
        "overture": {"release": "2026-10-21.0", "schema": "v2.0.0", **ov_meta},
        "geometry_fixes": fixes,
        "rows": {"setores_full": len(setores), "setores_sample": len(sample["setores_v0"]),
                 "distritos": len(distritos), "estabelecimentos_full": len(estab),
                 "estabelecimentos_sample": len(sample["estabelecimentos_v0"])},
        "limitations": [
            "Estabelecimentos nao deduplicados",
            "Overture sem operating_status; 93% dos registros de uma unica origem (Meta)",
            "OSM com cobertura desigual (sub-registro provavel em Itaquera)",
            "Distancia em linha reta, nao de caminhada",
            "Prédios do OSM representados pelo centro da caixa envolvente",
            "Ponto exatamente sobre a fronteira entre setores: atribuido a um deles ou a nenhum, conforme arredondamento numerico (predicate within); nunca duplicado",
        ],
    }
    (ROOT / "data" / "sample" / "v0_metadata.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    (ROOT / "data" / "exports" / "v0_metadata.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    print("linhas:", meta["rows"])
    print("geometrias corrigidas:", [f["sector_code"] for f in fixes])
    print("soma das contagens no município:")
    print(setores[[c for c in setores.columns if "_count_" in c]].sum().to_string())
    print("OSM:", osm_meta, "| Overture:", ov_meta)


if __name__ == "__main__":
    main()
