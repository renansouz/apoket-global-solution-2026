"""Extrai da release 2026-10-21.0 do Overture todos os lugares (places) da caixa de São Paulo.

Gera data/raw/overture/places_sp_bbox.parquet com o MESMO esquema da Overture (GeoParquet),
que é o que carregar_postgres.py (verificar_overture) espera, e um manifesto com release,
caixa, contagem e SHA-256. Substitui o arquivo ampliado que não temos.

A caixa é o município + 5 km de margem. O carregador só insere os pontos que caem dentro
de um distrito. O 'geo' dos metadados GeoParquet é copiado de um arquivo da própria release
(o bbox declarado nele é o do arquivo de origem, não o do nosso recorte).

Uso (na raiz do repositório):  python -u src/citizentech/etl/extrair_overture_sp.py
Memória: lê o recorte inteiro em memória (algumas centenas de MB a ~2 GB).
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pyarrow.parquet as pq
from pyarrow import fs

ROOT = Path(__file__).resolve().parents[3]
RELEASE = "2026-10-21.0"
S3_DIR = f"overturemaps-us-west-2/release/{RELEASE}/theme=places/type=place/"
BBOX = {"west": -46.8844, "south": -24.0582, "east": -46.3142, "north": -23.3075}
OUT = ROOT / "data" / "raw" / "overture" / "places_sp_bbox.parquet"
STEP1 = OUT.with_name("places_sp_bbox.duckdb.tmp.parquet")
STEP2 = OUT.with_name("places_sp_bbox.tmp.parquet")
MANIFEST = OUT.with_name("places_sp_bbox.manifest.json")
REQUIRED = {"id", "geometry", "names", "basic_category", "taxonomy", "confidence", "operating_status",
            "version", "brand", "addresses", "websites", "phones", "emails", "socials", "sources"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    for p in (OUT, STEP1, STEP2):
        if p.exists():
            raise SystemExit(f"{p} já existe; não vou sobrescrever (remova só se for sobra de tentativa anterior)")

    print("1/3 DuckDB: lendo do S3 e filtrando pela caixa (pode levar alguns minutos)...", flush=True)
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
    con.execute(f"""
        COPY (
          SELECT * FROM read_parquet('s3://{S3_DIR}*', hive_partitioning=false)
          WHERE bbox.xmin BETWEEN {BBOX['west']} AND {BBOX['east']}
            AND bbox.ymin BETWEEN {BBOX['south']} AND {BBOX['north']}
        ) TO '{STEP1}' (FORMAT parquet)
    """)

    print("2/3 pyarrow: reaplicando os metadados GeoParquet da release...", flush=True)
    s3 = fs.S3FileSystem(anonymous=True, region="us-west-2")
    first = next(i.path for i in s3.get_file_info(fs.FileSelector(S3_DIR)) if i.is_file)
    with s3.open_input_file(first) as f:
        geo = (pq.ParquetFile(f).schema_arrow.metadata or {}).get(b"geo")
    if geo is None:
        raise SystemExit("a release não trouxe metadados 'geo' no arquivo de referência")
    table = pq.read_table(STEP1)
    missing = REQUIRED - set(table.schema.names)
    if missing:
        raise SystemExit(f"colunas ausentes no recorte: {sorted(missing)}")
    table = table.replace_schema_metadata({**(table.schema.metadata or {}), b"geo": geo})
    pq.write_table(table, STEP2)

    print("3/3 verificando e gravando o manifesto...", flush=True)
    rows = pq.ParquetFile(STEP2).metadata.num_rows
    os.replace(STEP2, OUT)
    os.remove(STEP1)
    digest = sha256(OUT)
    MANIFEST.write_text(json.dumps({
        "release": RELEASE, "schema": "v2.0.0", "theme": "places", "type": "place", "bbox": BBOX,
        "rows": rows, "sha256": digest, "size_bytes": OUT.stat().st_size,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "geo_metadata_source": "copiado de um arquivo da propria release (bbox declarado e o do arquivo de origem)",
        "nota": "Gerado por extrair_overture_sp.py; substitui o arquivo ampliado que nao estava disponivel.",
    }, indent=2), encoding="utf-8")
    print(f"ok: {OUT.name} | {rows:,} linhas | {OUT.stat().st_size/1e6:.1f} MB | sha256 {digest[:16]}...")
    print("Atualize a constante esperada do carregador com:")
    print(f"  sed -i '' 's/^OVERTURE_ESPERADO = .*/OVERTURE_ESPERADO = {rows}/' src/citizentech/etl/carregar_postgres.py")


if __name__ == "__main__":
    main()
