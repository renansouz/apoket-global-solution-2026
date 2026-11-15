"""Testes de integração das funções SQL do mart e da carga do Overture.

Usam o banco principal, SOMENTE LEITURA. Pulam sozinhos se o banco não responder ou se
core.pontos_overture estiver vazia (carga ainda não feita).
"""
import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import DBAPIError, OperationalError

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

MOOCA = (-46.5990, -23.5560)   # centro aproximado da Mooca (lon, lat)
FARMACIA = "pharmacy_and_drug_store"
PONTOS_DO_RECORTE = 483_495    # extração própria (release 2026-10-21.0) dentro do município, pela carga SQL
                               # (ST_Covers). Coincide com o relatório do JV (483.495), reproduzido de forma independente.


@pytest.fixture(scope="module")
def conn():
    url = URL.create(
        "postgresql+psycopg", username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"], host="127.0.0.1",
        port=int(os.environ.get("POSTGRES_PORT", "5432")), database=os.environ["POSTGRES_DB"])
    eng = create_engine(url)
    try:
        c = eng.connect()
    except OperationalError:
        pytest.skip("banco indisponível")
    if c.execute(text("SELECT count(*) FROM core.pontos_overture")).scalar() == 0:
        c.close()
        pytest.skip("core.pontos_overture está vazia (carga ainda não feita)")
    yield c
    c.close()
    eng.dispose()


def concorrentes(c, raio, conf, cat=FARMACIA, lon=MOOCA[0], lat=MOOCA[1]):
    q = text("SELECT * FROM mart.buscar_concorrentes("
             "CAST(:lon AS double precision), CAST(:lat AS double precision), "
             "CAST(:raio AS double precision), 'basica', :cat, CAST(:conf AS double precision))")
    return c.execute(q, {"lon": lon, "lat": lat, "raio": raio, "cat": cat, "conf": conf}).mappings().all()


def test_buscar_concorrentes_respeita_raio_categoria_e_confianca(conn):
    rows = concorrentes(conn, raio=3000, conf=0.7)
    assert len(rows) > 0
    assert all(r["distancia_m"] <= 3000 for r in rows)
    assert all(r["categoria_basica"] == FARMACIA for r in rows)
    assert all(r["confianca"] >= 0.7 for r in rows)


def test_buscar_concorrentes_mais_confianca_nunca_aumenta_o_resultado(conn):
    n = {c: len(concorrentes(conn, raio=3000, conf=c)) for c in (0.0, 0.5, 0.9)}
    assert n[0.9] <= n[0.5] <= n[0.0]


def test_buscar_concorrentes_raio_maior_nunca_diminui_o_resultado(conn):
    assert len(concorrentes(conn, 500, 0.5)) <= len(concorrentes(conn, 2000, 0.5))


def test_buscar_concorrentes_local_sem_pontos_devolve_vazio_sem_erro(conn):
    assert concorrentes(conn, raio=1000, conf=0.0, lon=-30.0, lat=0.0) == []  # meio do Atlântico


def test_comparar_oferta_respeita_o_limite(conn):
    rows = conn.execute(text(
        "SELECT * FROM mart.comparar_oferta_comercial('basica', :cat, 30000, false, 5)"),
        {"cat": FARMACIA}).mappings().all()
    assert 0 < len(rows) <= 5


def test_comparar_oferta_categoria_inexistente_levanta_erro_claro(conn):
    try:
        with pytest.raises(DBAPIError, match="Categoria nao encontrada"):
            conn.execute(text(
                "SELECT * FROM mart.comparar_oferta_comercial('basica', 'categoria_que_nao_existe')"))
    finally:
        conn.rollback()  # a transação abortada não pode contaminar os testes seguintes


def test_pontos_overture_invariantes_da_carga(conn):
    total, fora_do_padrao, sem_distrito, geom_ruim, distritos = conn.execute(text("""
        SELECT count(*),
               count(*) FILTER (WHERE qtd_distritos <> 1),
               count(*) FILTER (WHERE cd_dist IS NULL),
               count(*) FILTER (WHERE geom IS NULL OR NOT ST_IsValid(geom) OR ST_SRID(geom) <> 4326),
               count(DISTINCT cd_dist)
        FROM core.pontos_overture""")).one()
    assert fora_do_padrao == 0   # nenhum ponto cai em mais de um distrito
    assert sem_distrito == 0
    assert geom_ruim == 0
    assert distritos == 96
    assert total == PONTOS_DO_RECORTE
