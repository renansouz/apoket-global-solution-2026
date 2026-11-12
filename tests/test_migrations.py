"""Testa as migrações SQL em um banco descartável (apoket_migration_test).

Requer o container apoket-db rodando.
"""
import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

TEST_DB = "apoket_migration_test"
MIGRATION = ROOT / "sql" / "migrations" / "001_postgis_e_schemas.sql"


def _url(database: str) -> URL:
    return URL.create(
        "postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host="127.0.0.1",
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        database=database,
    )


@pytest.fixture()
def engine():
    """Banco novo e vazio (sem PostGIS) a cada teste."""
    admin = create_engine(_url("postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB}"))
        conn.execute(text(f"CREATE DATABASE {TEST_DB}"))
    eng = create_engine(_url(TEST_DB))
    yield eng
    eng.dispose()
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB}"))
    admin.dispose()


def _apply(engine) -> None:
    sql = MIGRATION.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.exec_driver_sql(sql)  # executa o arquivo inteiro, sem interpretar ':'


def _state(engine) -> dict:
    with engine.connect() as conn:
        ext = conn.execute(
            text("SELECT extversion FROM pg_extension WHERE extname = 'postgis'")
        ).scalar()
        schemas = set(conn.execute(text(
            "SELECT nspname FROM pg_namespace "
            "WHERE nspname IN ('core', 'mart', 'meta')"
        )).scalars())
    return {"postgis": ext, "schemas": schemas}


def test_migracao_cria_postgis_e_schemas(engine):
    assert _state(engine) == {"postgis": None, "schemas": set()}  # ponto de partida vazio
    _apply(engine)
    estado = _state(engine)
    assert estado["postgis"] is not None
    assert estado["schemas"] == {"core", "mart", "meta"}


def test_migracao_e_idempotente(engine):
    _apply(engine)
    antes = _state(engine)
    _apply(engine)  # segunda execução não pode falhar nem alterar o estado
    assert _state(engine) == antes


def test_postgis_funciona_depois_da_migracao(engine):
    _apply(engine)
    with engine.connect() as conn:
        srid = conn.execute(text(
            "SELECT ST_SRID(ST_Transform(ST_SetSRID(ST_MakePoint(-46.6333, -23.5505), 4326), 31983))"
        )).scalar()
    assert srid == 31983