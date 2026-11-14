"""Gera data/raw/ibge/SP_distritos_CD2022.gpkg dissolvendo os setores por distrito.

Alternativa ao GeoPackage oficial de distritos (não encontrado na pasta do IBGE).
Obedece ao contrato lido em carregar_postgres.py (ler_malha_distritos): camada
'SP_distritos_CD2022', coluna de geometria 'geom', SRS 4674, campos CD_DIST e CD_MUN.
Distritos são a união dos setores. NÃO foi comparado com a malha oficial de distritos.

Uso (na raiz do repositório):  python src/citizentech/etl/gerar_gpkg_distritos.py
"""
from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import pyogrio

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v0 as b  # reaproveita leitura dos setores e correção de geometrias  # noqa: E402

OUT = b.ROOT / "data" / "raw" / "ibge" / "SP_distritos_CD2022.gpkg"
TMP = OUT.with_name("SP_distritos_CD2022.tmp.gpkg")
LAYER = "SP_distritos_CD2022"
N_DISTRITOS = 96


def main() -> None:
    b._require(not OUT.exists(), f"{OUT} já existe; não vou sobrescrever")
    b._require(not TMP.exists(), f"{TMP} já existe (sobra de uma tentativa anterior); remova-o à mão")

    sec, fixes = b.fix_geometries(b.load_sectors())
    dist = sec.dissolve(by="CD_DIST", as_index=False, aggfunc={"NM_DIST": "first"})
    dist["CD_MUN"] = b.MUN
    dist = dist[["CD_DIST", "NM_DIST", "CD_MUN", "geometry"]]

    b._require(len(dist) == N_DISTRITOS, f"esperava {N_DISTRITOS} distritos, obtive {len(dist)}")
    b._require(bool(dist["CD_DIST"].is_unique), "CD_DIST duplicado")
    b._require(bool(dist.geometry.is_valid.all()), "distrito com geometria inválida")
    b._require(not dist.geometry.is_empty.any(), "distrito com geometria vazia")
    a_set = sec.to_crs(b.CRS_M).geometry.area.sum()
    a_dis = dist.to_crs(b.CRS_M).geometry.area.sum()
    b._require(abs(a_dis - a_set) / a_set < 1e-6, f"a dissolução alterou a área: {a_set} -> {a_dis}")

    pyogrio.write_dataframe(dist, TMP, layer=LAYER, driver="GPKG")

    # as mesmas conferências que o carregador faz antes de ler a malha
    con = sqlite3.connect(f"file:{TMP}?mode=ro", uri=True)
    try:
        meta = con.execute("SELECT column_name, srs_id FROM gpkg_geometry_columns WHERE table_name = ?",
                           (LAYER,)).fetchall()
        b._require(meta == [("geom", 4674)], f"metadados inesperados: {meta}")
        n = con.execute(f'SELECT count(*) FROM "{LAYER}" WHERE CAST(CD_MUN AS TEXT) = ?',
                        (b.MUN,)).fetchone()[0]
        b._require(n == N_DISTRITOS, f"o carregador leria {n} distritos, e não {N_DISTRITOS}")
    finally:
        con.close()

    os.replace(TMP, OUT)
    print(f"ok: {OUT} | {N_DISTRITOS} distritos | área {a_dis/1e6:.1f} km² | "
          f"geometrias de setor corrigidas antes de dissolver: {[f['sector_code'] for f in fixes]}")


if __name__ == "__main__":
    main()
