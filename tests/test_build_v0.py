"""Testes do build_v0.

Parte 1: unitários com dados sintéticos (rodam em qualquer máquina, sem data/raw).
Parte 2: regressão com os dados reais (pulam sozinhos se data/raw não existir).
Não precisam do banco de dados.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely import affinity
from shapely.geometry import Point, Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "citizentech" / "etl"))
import build_v0 as b  # noqa: E402

X0, Y0 = 333000.0, 7394000.0  # origem sintética em EPSG:31983 (região de São Paulo)
# Polígono em "U": o centroide cai no vão, FORA do polígono (testa o ponto representativo)
U = Polygon([(0, 0), (300, 0), (300, 300), (200, 300), (200, 100), (100, 100), (100, 300), (0, 300)])


def make_sec(rows):
    """rows: (codigo, distrito, populacao, domicilios, geometria em EPSG:31983)."""
    gdf = gpd.GeoDataFrame(
        {"CD_SETOR": [r[0] for r in rows], "CD_DIST": [r[1] for r in rows],
         "NM_DIST": [f"Distrito {r[1]}" for r in rows], "CD_TIPO": "0", "CD_SIT": "1",
         "area_km2": 0.01, "population": [r[2] for r in rows],
         "households": [r[3] for r in rows]},
        geometry=[r[4] for r in rows], crs=b.CRS_M)
    return gdf.to_crs(b.CRS_SRC)


def make_est(items):
    """items: (fonte, categoria, confianca, x, y), com x e y em EPSG:31983."""
    g = gpd.GeoSeries([Point(i[3], i[4]) for i in items], crs=b.CRS_M).to_crs(b.CRS_GEO)
    return pd.DataFrame({
        "source": [i[0] for i in items],
        "source_id": [f"{i[0]}/{n}" for n, i in enumerate(items)],
        "provider": ["OpenStreetMap" if i[0] == "osm" else "meta" for i in items],
        "license": ["ODbL-1.0" if i[0] == "osm" else "CDLA-Permissive-2.0" for i in items],
        "category": [i[1] for i in items], "name": "x",
        "lon": g.x.to_numpy(), "lat": g.y.to_numpy(),
        "confidence": [np.nan if i[0] == "osm" else i[2] for i in items],
    })


@pytest.fixture()
def mini():
    sec = make_sec([
        ("S1", "D1", 600, 200, box(X0, Y0, X0 + 100, Y0 + 100)),
        ("S2", "D1", 400, 100, box(X0 + 100, Y0, X0 + 200, Y0 + 100)),
        ("S3", "D1", 0, 0, affinity.translate(U, X0 + 1000, Y0)),
        ("S4", "D2", 0, 0, box(X0 + 2000, Y0, X0 + 2100, Y0 + 100)),
    ])
    est = make_est([
        ("osm", "pharmacy", None, X0 + 50, Y0 + 50),          # dentro de S1
        ("overture", "pharmacy", 0.80, X0 + 20, Y0 + 20),     # dentro de S1
        ("overture", "pharmacy", 0.60, X0 + 150, Y0 + 50),    # dentro de S2
        ("overture", "pharmacy", 0.95, X0 + 500, Y0 + 50),    # FORA do município
        ("overture", "pharmacy", 0.90, X0 + 2300, Y0 + 50),   # FORA, a ~250 m de S4
    ])
    est = b.assign_sectors(est, sec)
    setores, distritos, estab, _ = b.build_tables(sec, est, "teste")
    return sec, est, setores, distritos, estab


# ============================================================ 1. UNITÁRIOS
def test_assign_sectors_dentro_fora_e_fronteira():
    sec = make_sec([("S1", "D1", 1, 1, box(X0, Y0, X0 + 100, Y0 + 100)),
                    ("S2", "D1", 1, 1, box(X0 + 100, Y0, X0 + 200, Y0 + 100))])
    est = b.assign_sectors(make_est([
        ("osm", "pharmacy", None, X0 + 50, Y0 + 50),    # dentro de S1
        ("osm", "pharmacy", None, X0 + 150, Y0 + 50),   # dentro de S2
        ("osm", "pharmacy", None, X0 + 900, Y0 + 50),   # fora de tudo
        ("osm", "pharmacy", None, X0 + 100, Y0 + 50),   # exatamente na fronteira
    ]), sec)
    assert est["sector_code"].tolist()[:2] == ["S1", "S2"]
    assert est["in_municipality"].tolist()[:3] == [True, True, False]
    assert pd.isna(est.loc[2, "sector_code"])  # fora do município => NULL, nunca string vazia
    # fronteira exata: o ruído numérico das reprojeções decide o lado; o que importa é nunca
    # duplicar (assign_sectors falharia) e manter in_municipality coerente com o sector_code
    v = est.loc[3, "sector_code"]
    assert pd.isna(v) or v in ("S1", "S2")
    assert bool(est.loc[3, "in_municipality"]) == (not pd.isna(v))


def test_assign_sectors_ponto_em_dois_setores_falha():
    sec = make_sec([("S1", "D1", 1, 1, box(X0, Y0, X0 + 100, Y0 + 100)),
                    ("S2", "D1", 1, 1, box(X0 + 50, Y0, X0 + 150, Y0 + 100))])  # setores sobrepostos
    with pytest.raises(ValueError, match="mais de um setor"):
        b.assign_sectors(make_est([("osm", "pharmacy", None, X0 + 75, Y0 + 50)]), sec)


def test_variant_mask_cortes_de_confianca_sao_inclusivos():
    est = pd.DataFrame({"source": ["osm", "overture", "overture", "overture", "overture"],
                        "confidence": [np.nan, 0.50, 0.75, 0.90, 0.40]})
    assert b.variant_mask(est, "osm").tolist() == [True, False, False, False, False]
    assert b.variant_mask(est, "ov50").tolist() == [False, True, True, True, False]
    assert b.variant_mask(est, "ov75").tolist() == [False, False, True, True, False]
    assert b.variant_mask(est, "ov90").tolist() == [False, False, False, True, False]


def test_nearest_m_distancia_conhecida_e_indice_preservado():
    rep = gpd.GeoSeries([Point(X0, Y0), Point(X0 + 1000, Y0)], crs=b.CRS_M, index=[10, 20])
    est = make_est([("osm", "pharmacy", None, X0 + 300, Y0), ("osm", "pharmacy", None, X0 + 1100, Y0)])
    d = b.nearest_m(rep, est, pd.Series(True, index=est.index))
    assert d.index.tolist() == [10, 20]
    assert d.loc[10] == pytest.approx(300.0, abs=0.5)   # ao primeiro ponto
    assert d.loc[20] == pytest.approx(100.0, abs=0.5)   # ao segundo ponto


def test_nearest_m_sem_estabelecimento_e_nulo_nao_zero():
    rep = gpd.GeoSeries([Point(X0, Y0)], crs=b.CRS_M)
    est = make_est([("osm", "pharmacy", None, X0 + 300, Y0)])
    d = b.nearest_m(rep, est, pd.Series(False, index=est.index))
    assert d.isna().all()


def test_fix_geometries_corrige_gravata_e_registra():
    bowtie = Polygon([(0, 0), (2, 2), (2, 0), (0, 2)])  # auto-interseção
    gdf = gpd.GeoDataFrame({"CD_SETOR": ["OK", "RUIM"]}, geometry=[box(0, 0, 1, 1), bowtie],
                           crs=b.CRS_SRC)
    fixed, fixes = b.fix_geometries(gdf)
    assert fixed.geometry.is_valid.all()
    assert [f["sector_code"] for f in fixes] == ["RUIM"]
    assert "Self-intersection" in fixes[0]["reason"]
    assert fixes[0]["type_after"] in ("Polygon", "MultiPolygon")
    assert fixed.geometry.iloc[0].equals(gdf.geometry.iloc[0])  # o válido não foi tocado


def test_provider_license_escolhe_pelo_conteudo_nao_pela_posicao():
    conf = {"property": "/properties/confidence", "dataset": "Overture", "license": "CDLA-Permissive-2.0"}
    prov = {"property": "", "dataset": "meta", "license": "CDLA-Permissive-2.0"}
    assert b._provider_license([conf, prov]) == ("meta", "CDLA-Permissive-2.0")
    assert b._provider_license([prov, conf]) == ("meta", "CDLA-Permissive-2.0")
    assert b._provider_license([conf]) == (None, None)


def test_load_osm_trata_node_way_relation_e_tags_duplas(tmp_path, monkeypatch):
    elementos = [
        {"type": "node", "id": 1, "lat": -23.5, "lon": -46.6, "tags": {"amenity": "pharmacy", "name": "A"}},
        {"type": "way", "id": 2, "center": {"lat": -23.6, "lon": -46.7}, "tags": {"leisure": "fitness_centre"}},
        {"type": "relation", "id": 3, "center": {"lat": -23.7, "lon": -46.8}, "tags": {"amenity": "pharmacy"}},
        {"type": "node", "id": 4, "lat": -23.5, "lon": -46.5, "tags": {"amenity": "pharmacy", "leisure": "fitness_centre"}},
        {"type": "node", "id": 5, "lat": -23.5, "lon": -46.5, "tags": {"shop": "x"}},
    ]
    f = tmp_path / "osm.json"
    f.write_text(json.dumps({"osm3s": {"timestamp_osm_base": "2026-01-01T00:00:00Z"}, "elements": elementos}))
    monkeypatch.setitem(b.INPUTS, "osm_overpass", f)
    df, meta = b.load_osm()
    assert df["source_id"].tolist() == ["node/1", "way/2", "relation/3", "node/4"]
    assert df["category"].tolist() == ["pharmacy", "gym", "pharmacy", "pharmacy"]  # tags duplas => farmácia
    assert meta["elements_with_both_tags"] == 1 and meta["elements_skipped"] == 1
    assert (df["provider"] == "OpenStreetMap").all() and (df["license"] == "ODbL-1.0").all()
    assert df["confidence"].isna().all()  # OSM não tem confiança


def test_load_osm_via_sem_centro_falha(tmp_path, monkeypatch):
    f = tmp_path / "osm.json"
    f.write_text(json.dumps({"osm3s": {"timestamp_osm_base": "x"},
                             "elements": [{"type": "way", "id": 9, "tags": {"amenity": "pharmacy"}}]}))
    monkeypatch.setitem(b.INPUTS, "osm_overpass", f)
    with pytest.raises(ValueError, match="sem center"):
        b.load_osm()


def test_load_overture_categorias_e_proveniencia(tmp_path, monkeypatch):
    conf = {"property": "/properties/confidence", "dataset": "Overture", "license": "CDLA-Permissive-2.0"}
    def src(ds, lic):
        return [conf, {"property": "", "dataset": ds, "license": lic}]
    df = pd.DataFrame({
        "id": ["a", "b", "c"], "name": ["F", "G", "Y"],
        "taxonomy_primary": [None, "gym", "yoga_studio"],  # farmácia sem taxonomy_primary continua valendo
        "basic_category": ["pharmacy_and_drug_store", "gym", "fitness_studio"],
        "confidence": [0.9, 0.8, 0.7], "lon": [-46.6, -46.7, -46.8], "lat": [-23.5, -23.6, -23.7],
        "sources": [src("meta", "CDLA-Permissive-2.0"), src("Foursquare", "Apache-2.0"), src("meta", "CDLA-Permissive-2.0")],
    })
    f = tmp_path / "ov.parquet"
    df.to_parquet(f, index=False)
    monkeypatch.setitem(b.INPUTS, "overture_places", f)
    out, meta = b.load_overture()
    assert out["source_id"].tolist() == ["a", "b"]           # yoga_studio ficou de fora
    assert out["category"].tolist() == ["pharmacy", "gym"]
    assert out["provider"].tolist() == ["meta", "Foursquare"]
    assert out["license"].tolist() == ["CDLA-Permissive-2.0", "Apache-2.0"]
    assert meta["rows_in_file"] == 3 and meta["rows_kept"] == 2


def test_contagens_por_variante_e_foras_do_municipio_nao_contam(mini):
    _, _, setores, _, _ = mini
    s = setores.set_index("sector_code")
    assert s["pharmacy_count_osm"].to_dict() == {"S1": 1, "S2": 0, "S3": 0, "S4": 0}
    assert s["pharmacy_count_ov50"].to_dict() == {"S1": 1, "S2": 1, "S3": 0, "S4": 0}
    assert s["pharmacy_count_ov75"].to_dict() == {"S1": 1, "S2": 0, "S3": 0, "S4": 0}
    assert (s["pharmacy_count_ov90"] == 0).all()   # os pontos de 0,90 e 0,95 estão FORA do município
    assert (s["gym_count_osm"] == 0).all()


def test_distancia_usa_pontos_da_margem_e_ausencia_e_nulo(mini):
    _, _, setores, _, _ = mini
    s = setores.set_index("sector_code")
    # S4 não tem nenhuma farmácia dentro (contagem 0), mas há uma a ~250 m, na margem
    assert s.loc["S4", "pharmacy_count_ov75"] == 0
    assert 200 <= s.loc["S4", "pharmacy_nearest_m_ov75"] <= 300
    # não existe nenhuma academia em lugar nenhum => distância NULL (e não 0)
    assert s["gym_nearest_m_osm"].isna().all() and s["gym_nearest_m_ov75"].isna().all()


def test_per_10k_e_null_quando_populacao_zero(mini):
    _, _, _, distritos, _ = mini
    d = distritos.set_index("district_code")
    assert d.loc["D1", "population"] == 1000
    assert d.loc["D1", "pharmacy_per_10k_ov50"] == pytest.approx(2 / 1000 * 10000)
    assert pd.isna(d.loc["D2", "pharmacy_per_10k_ov50"])  # população 0 => NULL, não 0 nem infinito
    assert not d["is_demo_district"].any()


def test_ponto_representativo_fica_dentro_mesmo_em_poligono_concavo(mini):
    sec, _, setores, _, _ = mini
    assert not U.contains(U.centroid)  # premissa: o centroide do "U" cai FORA do polígono
    pts = gpd.GeoSeries(gpd.points_from_xy(setores["rep_lon"], setores["rep_lat"]),
                        crs=b.CRS_GEO).to_crs(b.CRS_SRC)
    dist = sec.geometry.to_crs(b.CRS_M).reset_index(drop=True).distance(
        pts.to_crs(b.CRS_M), align=False)
    assert (dist < 0.01).all()  # < 1 cm => o ponto está dentro (ou na borda) do setor


def test_invariantes_passam_e_detectam_erro(mini):
    _, est, setores, _, _ = mini
    b.check_invariants(setores, est)  # não levanta
    errado = setores.copy()
    errado.loc[0, "pharmacy_count_osm"] += 1
    with pytest.raises(ValueError, match="pharmacy/osm"):
        b.check_invariants(errado, est)


def test_write_tables_preserva_codigo_do_setor_como_texto(tmp_path):
    df = pd.DataFrame({"sector_code": ["000000000000001", "355030801000001"], "x": [1, 2]})
    b.write_tables({"t": df}, tmp_path)
    csv = pd.read_csv(tmp_path / "t.csv", dtype={"sector_code": str})
    par = pd.read_parquet(tmp_path / "t.parquet")
    assert csv["sector_code"].tolist() == df["sector_code"].tolist()   # zeros à esquerda preservados
    assert par["sector_code"].tolist() == df["sector_code"].tolist()


# ================================================== 2. REGRESSÃO (dados reais)
RAW_OK = all(p.exists() for p in b.INPUTS.values())
needs_raw = pytest.mark.skipif(not RAW_OK, reason="dados brutos não estão em data/raw/")


@pytest.fixture(scope="module")
def real():
    sec, fixes = b.fix_geometries(b.load_sectors())
    osm, _ = b.load_osm()
    ov, ov_meta = b.load_overture()
    est = b.assign_sectors(pd.concat([osm, ov], ignore_index=True), sec)
    setores, distritos, estab, _ = b.build_tables(sec, est, "teste")
    b.check_invariants(setores, est)
    return {"sec": sec, "fixes": fixes, "setores": setores, "distritos": distritos,
            "est": est, "ov_meta": ov_meta}


@needs_raw
def test_real_totais_batem_com_o_ibge(real):
    s = real["setores"]
    assert len(s) == 27301
    assert int(s["population"].sum()) == 11_451_999   # conferido contra o agregado oficial 20260520
    assert int(s["households"].sum()) == 4_996_529


@needs_raw
def test_real_chave_do_setor_e_texto_unico_de_15_digitos(real):
    code = real["setores"]["sector_code"]
    assert code.is_unique and (code.str.len() == 15).all() and code.str.isdigit().all()


@needs_raw
def test_real_contagens_de_regressao(real):
    s = real["setores"]
    esperado = {
        "pharmacy_count_osm": 967, "pharmacy_count_ov50": 2864, "pharmacy_count_ov75": 2097,
        "pharmacy_count_ov90": 1389, "gym_count_osm": 340, "gym_count_ov50": 3043,
        "gym_count_ov75": 2356, "gym_count_ov90": 1729,
    }
    assert {c: int(s[c].sum()) for c in esperado} == esperado


@needs_raw
def test_real_geometrias_corrigidas_sao_as_tres_conhecidas(real):
    assert sorted(f["sector_code"] for f in real["fixes"]) == [
        "355030842000772", "355030857000168", "355030858000491"]


@needs_raw
def test_real_distancias_completas_e_ponto_dentro_do_setor(real):
    s, sec = real["setores"], real["sec"]
    cols = [c for c in s.columns if "nearest" in c]
    assert s[cols].notna().all().all()
    pts = gpd.GeoSeries(gpd.points_from_xy(s["rep_lon"], s["rep_lat"]), crs=b.CRS_GEO).to_crs(b.CRS_SRC)
    dist = sec.geometry.to_crs(b.CRS_M).reset_index(drop=True).distance(
        pts.to_crs(b.CRS_M), align=False)
    assert dist.max() < 0.01  # < 1 cm


@needs_raw
def test_real_distritos_de_demonstracao(real):
    d = real["distritos"].set_index("district_code")
    esperado = {  # (população, farm. OSM, farm. Overture>=0,75, farm. por 10 mil Overture>=0,75)
        "355030837": (210_960, 1, 31, 1.47),   # Itaquera
        "355030853": (80_880, 20, 26, 3.21),   # Mooca
        "355030880": (98_601, 27, 50, 5.07),   # Tatuapé
    }
    for code, (pop, osm, ov75, per10k) in esperado.items():
        assert d.loc[code, "population"] == pop
        assert d.loc[code, "pharmacy_count_osm"] == osm
        assert d.loc[code, "pharmacy_count_ov75"] == ov75
        assert d.loc[code, "pharmacy_per_10k_ov75"] == pytest.approx(per10k, abs=0.005)
    assert d.loc[list(esperado), "is_demo_district"].all()


@needs_raw
def test_real_proveniencia_do_overture(real):
    assert real["ov_meta"]["providers"] == {"meta": 10853, "Microsoft": 370,
                                            "Foursquare": 365, "AllThePlaces": 60}
    est = real["est"]
    assert est["provider"].notna().all() and est["license"].notna().all()
