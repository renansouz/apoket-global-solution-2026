"""Smoke test: GeoPandas <-> PostGIS com SQLAlchemy 2 + psycopg 3.

Usa um banco descartável (apoket_smoke_test), criado e removido pelo teste.
Requer o container apoket-db rodando.
"""
import os
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from dotenv import load_dotenv
from shapely.geometry import Point, Polygon
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

TEST_DB = "apoket_smoke_test"
SRID = 31983  # SIRGAS 2000 / UTM 23S (metros), referência para São Paulo


def _url(database: str) -> URL:
    return URL.create(
        "postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host="127.0.0.1",
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        database=database,
    )


@pytest.fixture(scope="module")
def engine():
    admin = create_engine(_url("postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB}"))
        conn.execute(text(f"CREATE DATABASE {TEST_DB}"))
    eng = create_engine(_url(TEST_DB))
    with eng.begin() as conn:
        conn.execute(text("CREATE EXTENSION postgis"))
    yield eng
    eng.dispose()
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB}"))
    admin.dispose()


@pytest.fixture(scope="module")
def loaded(engine):
    square = Polygon([(333000, 7394000), (333100, 7394000),
                      (333100, 7394100), (333000, 7394100)])
    gdf = gpd.GeoDataFrame(
        {
            "sector_code": ["355030801000001", "355030801000002"],
            "population": pd.array([100, None], dtype="Int64"),
        },
        geometry=[square, Point(333200, 7394050).buffer(10)],
        crs=f"EPSG:{SRID}",
    )
    gdf.to_postgis("setores", engine, if_exists="replace", index=False)
    return gdf


def test_roundtrip_preserva_texto_crs_e_nulo(engine, loaded):
    back = gpd.read_postgis("SELECT * FROM setores ORDER BY sector_code",
                            engine, geom_col="geometry")
    assert back.crs.to_epsg() == SRID
    assert back["sector_code"].tolist() == ["355030801000001", "355030801000002"]
    assert pd.isna(back.loc[1, "population"])  # NULL continua NULL, nunca 0
    assert back.loc[0, "population"] == 100
    assert back.geometry.iloc[0].equals(loaded.geometry.iloc[0])


def test_srid_registrado_no_banco(engine, loaded):
    with engine.connect() as conn:
        srid = conn.execute(
            text("SELECT Find_SRID('public', 'setores', 'geometry')")
        ).scalar()
    assert srid == SRID


def test_consulta_espacial_distancia_em_metros(engine, loaded):
    # Ponto a 100 m da borda leste do quadrado (x = 333100 -> 333200).
    with engine.connect() as conn:
        dist = conn.execute(
            text(
                "SELECT ST_Distance(geometry, "
                "ST_SetSRID(ST_MakePoint(333200, 7394050), :srid)) "
                "FROM setores WHERE sector_code = '355030801000001'"
            ),
            {"srid": SRID},
        ).scalar()
    assert dist == pytest.approx(100.0)