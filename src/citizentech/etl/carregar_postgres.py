
"""
APOKET | CARREGADOR POSTGRESQL PADRÃO

Uso:
  python carregar_postgres.py --alvo distritos --verificar
  python carregar_postgres.py --alvo distritos --carregar

Alvos:
  distritos, setores, ipvs, observasampa, receita

Segurança:
- Não modifica os Parquets.
- Não recria tabelas.
- Não apaga dados existentes.
- Recusa carregar tabelas não vazias.
- Usa uma transação por alvo.
- Faz rollback se ocorrer erro.
- Registra cargas concluídas em meta.cargas_etl.
"""

import argparse
import csv
import io
import re
import sqlite3
import struct
import subprocess
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "processed"

BATCH_SIZE = 10000

DOCKER = [
    "docker", "exec", "-i", "apoket-db",
    "psql",
    "-U", "apoket",
    "-d", "apoket",
    "-X",
    "-v", "ON_ERROR_STOP=1",
]

CONFIG = {
    "distritos": {
        "fonte": "ibge",
        "tabela": "core.distritos",
        "pasta": DATA / "ibge/tratados",
        "padrao": "distritos_sp_integrado.parquet",
        "arquivos": 1,
        "registros": 96,
        "colunas_origem": ["CD_DIST", "NM_DIST"],
        "colunas_destino": ["cd_dist", "nm_dist"],
    },
    "setores": {
        "fonte": "ibge",
        "tabela": "core.setores_ibge",
        "pasta": DATA / "ibge/tratados",
        "padrao": "setores_sp_integrado.parquet",
        "arquivos": 1,
        "registros": 27301,
        "colunas_origem": [
            "CD_SETOR", "CD_DIST", "AREA_KM2",
            "CD_SIT", "CD_TIPO",
        ],
        "colunas_destino": [
            "cd_setor", "cd_dist", "area_km2",
            "situacao_codigo", "tipo_setor_codigo",
        ],
    },
    "ipvs": {
        "fonte": "ipvs",
        "tabela": "core.ipvs_grupos",
        "pasta": DATA / "ipvs/tratados",
        "padrao": "ipvs_grupos_sp.parquet",
        "arquivos": 1,
        "registros": 576,
        "colunas_origem": [
            "cod_distr", "grupo_ipvs",
            "n_pessoas", "n_domicilios", "n_setor",
        ],
        "colunas_destino": [
            "cd_dist", "grupo_ipvs",
            "n_pessoas", "n_domicilios", "n_setor",
        ],
    },
    "observasampa": {
        "fonte": "observasampa",
        "tabela": "core.observasampa_observacoes",
        "pasta": DATA / "observasampa/tratados",
        "padrao": "observasampa_*_sp.parquet",
        "arquivos": 2,
        "registros": 295948,
        "colunas_origem": [
            "fonte", "registro_origem", "cd_dist",
            "regiao_original", "periodo",
            "codigo_indicador", "nome_indicador",
            "nome_variavel", "campo_valor_original",
            "valor_original", "resultado_indicador_bruto",
            "resultado_indicador_str_bruto",
            "registro_json",
        ],
        "colunas_destino": [
            "fonte", "registro_origem", "cd_dist",
            "regiao_original", "periodo",
            "codigo_indicador", "nome_indicador",
            "nome_variavel", "campo_valor_original",
            "valor_original", "resultado_indicador_bruto",
            "resultado_indicador_str_bruto",
            "registro_json",
        ],
    },
    "receita": {
        "fonte": "receita_federal",
        "tabela": "core.estabelecimentos_receita",
        "pasta": DATA / "receita_federal/tratados",
        "padrao": "*_sp.parquet",
        "arquivos": 10,
        "registros": 2760370,
        "colunas_origem": [
            "cnpj", "cnae_principal",
            "cnae_fiscal_secundaria",
            "situacao_cadastral", "inicio_iso",
            "tipo_logradouro", "logradouro",
            "numero", "complemento", "bairro",
            "bairro_normalizado", "cep_normalizado",
            "uf", "municipio",
        ],
        "colunas_destino": [
            "cnpj", "cnae_principal", "cnae_secundaria",
            "situacao_cadastral", "data_inicio",
            "tipo_logradouro", "logradouro",
            "numero", "complemento", "bairro",
            "bairro_normalizado", "cep",
            "uf", "municipio_receita",
        ],
    },
}


# --------------------------------------------------
# NORMALIZAÇÃO DOS VALORES
# --------------------------------------------------

def texto(valor):
    if valor is None:
        return None

    resultado = str(valor).strip()
    return resultado if resultado else None


def obrigatorio(valor, campo):
    resultado = texto(valor)

    if resultado is None:
        raise ValueError(
            f"Campo obrigatório vazio: {campo}"
        )

    return resultado


def area_decimal(valor):
    valor = texto(valor)

    if valor is None or valor.upper() in (
        "X", "-", "..."
    ):
        return None

    try:
        numero = Decimal(
            valor.replace(",", ".")
        )
    except InvalidOperation as erro:
        raise ValueError(
            f"Área inválida: {valor!r}"
        ) from erro

    if not numero.is_finite() or numero < 0:
        raise ValueError(
            f"Área inválida: {valor!r}"
        )

    return str(numero)


def inteiro_nao_negativo(valor, campo):
    valor = obrigatorio(valor, campo)

    if not re.fullmatch(r"[0-9]+", valor):
        raise ValueError(
            f"Contagem inválida em {campo}: {valor}"
        )

    return valor


# --------------------------------------------------
# MAPEAMENTO POR FONTE
# --------------------------------------------------

def preparar_registro(alvo, r):

    if alvo == "distritos":
        return [
            obrigatorio(r["CD_DIST"], "CD_DIST"),
            obrigatorio(r["NM_DIST"], "NM_DIST"),
        ]

    if alvo == "setores":
        return [
            obrigatorio(r["CD_SETOR"], "CD_SETOR"),
            obrigatorio(r["CD_DIST"], "CD_DIST"),
            area_decimal(r["AREA_KM2"]),
            texto(r["CD_SIT"]),
            texto(r["CD_TIPO"]),
        ]

    if alvo == "ipvs":
        return [
            obrigatorio(r["cod_distr"], "cod_distr"),
            obrigatorio(r["grupo_ipvs"], "grupo_ipvs"),
            inteiro_nao_negativo(r["n_pessoas"], "n_pessoas"),
            inteiro_nao_negativo(
                r["n_domicilios"], "n_domicilios"
            ),
            inteiro_nao_negativo(r["n_setor"], "n_setor"),
        ]

    if alvo == "observasampa":
        return [
            obrigatorio(r["fonte"], "fonte"),
            r["registro_origem"],
            obrigatorio(r["cd_dist"], "cd_dist"),
            texto(r["regiao_original"]),
            texto(r["periodo"]),
            texto(r["codigo_indicador"]),
            texto(r["nome_indicador"]),
            texto(r["nome_variavel"]),
            texto(r["campo_valor_original"]),
            texto(r["valor_original"]),
            texto(r["resultado_indicador_bruto"]),
            texto(r["resultado_indicador_str_bruto"]),
            obrigatorio(r["registro_json"], "registro_json"),
        ]

    if alvo == "receita":
        cnpj = obrigatorio(r["cnpj"], "cnpj")

        if not re.fullmatch(
            r"[A-Z0-9]{12}[0-9]{2}", cnpj
        ):
            raise ValueError(f"CNPJ inválido: {cnpj}")

        if (
            r["uf"] != "SP"
            or r["municipio"] != "7107"
            or r["situacao_cadastral"] != "02"
        ):
            raise ValueError(
                f"Estabelecimento fora do recorte: {cnpj}"
            )

        return [
            cnpj,
            texto(r["cnae_principal"]),
            texto(r["cnae_fiscal_secundaria"]),
            texto(r["situacao_cadastral"]),
            texto(r["inicio_iso"]),
            texto(r["tipo_logradouro"]),
            texto(r["logradouro"]),
            texto(r["numero"]),
            texto(r["complemento"]),
            texto(r["bairro"]),
            texto(r["bairro_normalizado"]),
            texto(r["cep_normalizado"]),
            texto(r["uf"]),
            texto(r["municipio"]),
        ]

    raise ValueError(f"Alvo não suportado: {alvo}")


# --------------------------------------------------
# INSPECIONAR ARQUIVOS DE ENTRADA
# --------------------------------------------------

def inspecionar_arquivos(alvo):
    cfg = CONFIG[alvo]

    arquivos = sorted(
        cfg["pasta"].glob(cfg["padrao"])
    )

    if len(arquivos) != cfg["arquivos"]:
        raise ValueError(
            f"{alvo}: encontrados {len(arquivos)} "
            f"arquivos, esperados {cfg['arquivos']}."
        )

    total = 0

    for caminho in arquivos:
        parquet = pq.ParquetFile(caminho)

        colunas = set(
            parquet.schema_arrow.names
        )

        faltantes = (
            set(cfg["colunas_origem"]) - colunas
        )

        if faltantes:
            raise ValueError(
                f"{caminho.name}: "
                f"colunas ausentes {sorted(faltantes)}"
            )

        quantidade = parquet.metadata.num_rows
        total += quantidade

        print(
            f"[ARQUIVO] {caminho.name} | "
            f"{quantidade:,} registros"
        )

    if total != cfg["registros"]:
        raise ValueError(
            f"Total divergente: {total:,}. "
            f"Esperados: {cfg['registros']:,}."
        )

    print(f"[OK] Origem: {total:,} registros")

    return arquivos


# --------------------------------------------------
# CONSULTAR O POSTGRESQL
# --------------------------------------------------

def consultar(sql):
    comando = DOCKER + ["-At", "-c", sql]

    resultado = subprocess.run(
        comando,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    if resultado.returncode != 0:
        raise RuntimeError(
            resultado.stderr or resultado.stdout
        )

    return resultado.stdout.strip()


def verificar(alvo):
    cfg = CONFIG[alvo]

    print("\n" + "=" * 60)
    print(f"APOKET - VERIFICAÇÃO: {alvo.upper()}")
    print("=" * 60)

    arquivos = inspecionar_arquivos(alvo)

    tabela = cfg["tabela"]

    contagem = int(consultar(
        f"SELECT COUNT(*) FROM {tabela};"
    ))

    print(f"\n[TABELA] {tabela}")
    print(f"[BANCO] {contagem:,} registros")
    print(
        f"[ESPERADOS] {cfg['registros']:,} registros"
    )

    if alvo != "distritos":
        distritos = int(consultar(
            "SELECT COUNT(*) FROM core.distritos;"
        ))

        print(
            f"[DEPENDÊNCIA] core.distritos: "
            f"{distritos:,}/96"
        )

        if distritos != 96:
            raise ValueError(
                "Carregue primeiro os 96 distritos."
            )

    if contagem == 0:
        print("[OK] Tabela vazia, disponível para carga.")

    elif contagem == cfg["registros"]:
        print(
            "[INFO] A tabela já contém a quantidade "
            "esperada. Não será sobrescrita."
        )

    else:
        print(
            "[ALERTA] Tabela não vazia com "
            "quantidade diferente da esperada."
        )

    return arquivos, contagem


# --------------------------------------------------
# EXECUÇÃO TRANSACIONAL COM COPY
# --------------------------------------------------

def carregar(alvo):
    arquivos, existentes = verificar(alvo)

    if existentes != 0:
        raise RuntimeError(
            "Carga bloqueada: a tabela não está vazia. "
            "Verifique os registros antes de repetir."
        )

    cfg = CONFIG[alvo]

    tabela = cfg["tabela"]
    colunas = ", ".join(cfg["colunas_destino"])
    esperado = cfg["registros"]

    fonte = cfg["fonte"]
    nomes_arquivos = ", ".join(
        caminho.name for caminho in arquivos
    )

    # Nomes definidos internamente na configuração.
    # Não interpolamos parâmetros livres do usuário.
    sql_inicial = f"""
BEGIN;

LOCK TABLE {tabela} IN EXCLUSIVE MODE;

DO $pre$
BEGIN
    IF EXISTS (SELECT 1 FROM {tabela} LIMIT 1) THEN
        RAISE EXCEPTION 'Tabela não vazia: {tabela}';
    END IF;
END;
$pre$;

COPY {tabela} ({colunas})
FROM STDIN WITH (FORMAT CSV, NULL '');
"""

    sql_final = f"""
DO $pos$
BEGIN
    IF (SELECT COUNT(*) FROM {tabela}) <> {esperado} THEN
        RAISE EXCEPTION
            'Contagem final divergente: {tabela}';
    END IF;
END;
$pos$;

INSERT INTO meta.cargas_etl (
    fonte,
    tabela_destino,
    arquivo_origem,
    registros_esperados,
    registros_carregados,
    status,
    concluida_em
)
VALUES (
    '{fonte}',
    '{tabela}',
    '{nomes_arquivos}',
    {esperado},
    {esperado},
    'concluida',
    CURRENT_TIMESTAMP
);

COMMIT;

SELECT COUNT(*) FROM {tabela};
"""

    print("\n" + "=" * 60)
    print(f"INICIANDO CARGA: {tabela}")
    print("=" * 60)

    total_enviado = 0
    processo = None

    # Saída do psql em arquivo temporário:
    # evita bloquear o processo ao carregar
    # milhões de registros.
    with tempfile.TemporaryFile(
        mode="w+t",
        encoding="utf-8"
    ) as log:

        try:
            processo = subprocess.Popen(
                DOCKER,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                bufsize=1,
            )

            processo.stdin.write(sql_inicial)
            processo.stdin.flush()

            escritor = csv.writer(
                processo.stdin,
                lineterminator="\n",
            )

            for caminho in arquivos:
                print(
                    f"\n[CARREGANDO] {caminho.name}",
                    flush=True
                )

                parquet = pq.ParquetFile(caminho)

                for lote in parquet.iter_batches(
                    batch_size=BATCH_SIZE,
                    columns=cfg["colunas_origem"],
                ):
                    for registro in lote.to_pylist():
                        valores = preparar_registro(
                            alvo, registro
                        )

                        # Em COPY CSV, campos vazios não
                        # entre aspas representam NULL.
                        # Todos os opcionais vazios são
                        # convertidos para None.
                        escritor.writerow(valores)
                        total_enviado += 1

                    if total_enviado % 100000 < len(lote):
                        print(
                            f"  Enviados: "
                            f"{total_enviado:,}/{esperado:,}",
                            flush=True
                        )

            if total_enviado != esperado:
                raise ValueError(
                    "Quantidade enviada divergente."
                )

            processo.stdin.write("\\.\n")
            processo.stdin.write(sql_final)
            processo.stdin.close()

            retorno = processo.wait()

        except BaseException:
            if processo is not None:
                if (
                    processo.stdin is not None
                    and not processo.stdin.closed
                ):
                    processo.stdin.close()

                # Se houver uma falha durante o envio,
                # interrompe a conexão. A transação
                # não confirmada será revertida.
                if processo.poll() is None:
                    processo.terminate()

                processo.wait()

            log.seek(0)
            print(log.read())

            raise

        log.seek(0)
        saida = log.read()

    print("\n[POSTGRESQL]")
    print(saida)

    if retorno != 0:
        raise RuntimeError(
            "Carga falhou. "
            "Nenhum COMMIT válido foi confirmado."
        )

    quantidade_banco = int(consultar(
        f"SELECT COUNT(*) FROM {tabela};"
    ))

    if quantidade_banco != esperado:
        raise RuntimeError(
            "Contagem após a carga divergente. "
            "Verifique o banco."
        )

    print("\n" + "=" * 60)
    print("CARGA CONCLUÍDA")
    print("=" * 60)

    print(f"Tabela: {tabela}")
    print(f"Registros: {quantidade_banco:,}")
    print("Situação: OK")



# ============================================================
# GEOMETRIAS - DISTRITOS IBGE
# ============================================================

GPKG_DISTRITOS = (
    ROOT / "data/raw/ibge/SP_distritos_CD2022.gpkg"
)


def extrair_wkb_geopackage(blob):
    """
    Extrai o WKB de uma geometria GeoPackage.

    O GeoPackage contém cabeçalho próprio,
    que não deve ser enviado diretamente ao PostGIS.
    """

    if blob is None:
        raise ValueError("Geometria ausente.")

    dados = bytes(blob)

    if len(dados) < 13 or dados[:2] != b"GP":
        raise ValueError("GeoPackageBinary inválido.")

    if dados[2] != 0:
        raise ValueError("Versão GeoPackage não suportada.")

    flags = dados[3]

    # Somente geometria GeoPackageBinary padrão.
    if flags & 0b11100000:
        raise ValueError("Flags GeoPackage não suportadas.")

    if flags & 0x10:
        raise ValueError("Geometria vazia.")

    indicador = (flags >> 1) & 0b111

    tamanhos_envelope = {
        0: 0,
        1: 32,
        2: 48,
        3: 48,
        4: 64,
    }

    if indicador not in tamanhos_envelope:
        raise ValueError("Envelope GeoPackage inválido.")

    formato = "<i" if flags & 1 else ">i"

    srid = struct.unpack(
        formato, dados[4:8]
    )[0]

    if srid != 4674:
        raise ValueError(
            f"SRID inesperado: {srid}"
        )

    inicio = 8 + tamanhos_envelope[indicador]
    wkb = dados[inicio:]

    if len(wkb) < 5 or wkb[0] not in (0, 1):
        raise ValueError("WKB inválido.")

    return wkb.hex()


def ler_malha_distritos():
    if not GPKG_DISTRITOS.is_file():
        raise FileNotFoundError(GPKG_DISTRITOS)

    conexao = sqlite3.connect(
        f"file:{GPKG_DISTRITOS.resolve()}?mode=ro",
        uri=True
    )

    try:
        metadados = conexao.execute("""
            SELECT column_name, srs_id
            FROM gpkg_geometry_columns
            WHERE table_name = 'SP_distritos_CD2022'
        """).fetchall()

        if metadados != [("geom", 4674)]:
            raise ValueError(
                f"Metadados da malha inesperados: "
                f"{metadados}"
            )

        registros = conexao.execute("""
            SELECT CD_DIST, geom
            FROM "SP_distritos_CD2022"
            WHERE CAST(CD_MUN AS TEXT) = '3550308'
            ORDER BY CD_DIST
        """).fetchall()

        resultado = []

        for codigo, geometria in registros:
            codigo = str(codigo)

            if not re.fullmatch(
                r"3550308[0-9]{2}", codigo
            ):
                raise ValueError(
                    f"Código distrital inválido: {codigo}"
                )

            resultado.append((
                codigo,
                extrair_wkb_geopackage(geometria)
            ))

        return resultado

    finally:
        conexao.close()


def verificar_geometria_distritos():
    print("\n" + "=" * 60)
    print("APOKET - VERIFICAÇÃO DA MALHA DISTRITAL")
    print("=" * 60)

    feicoes = ler_malha_distritos()
    codigos_malha = [codigo for codigo, _ in feicoes]

    if (
        len(feicoes) != 96
        or len(set(codigos_malha)) != 96
    ):
        raise ValueError(
            "A malha não contém 96 distritos únicos."
        )

    codigos_banco = set(
        consultar(
            "SELECT cd_dist FROM core.distritos"
        ).splitlines()
    )

    if set(codigos_malha) != codigos_banco:
        raise ValueError(
            "Códigos da malha e do banco divergentes."
        )

    contagens = consultar("""
        SELECT
            COUNT(*)::text || '|' ||
            COUNT(geom)::text
        FROM core.distritos
    """)

    total, com_geometria = map(
        int, contagens.split("|")
    )

    if total != 96:
        raise ValueError(
            f"Esperados 96 distritos no banco: {total}"
        )

    if com_geometria not in (0, 96):
        raise ValueError(
            "Há geometrias parcialmente carregadas. "
            "Revisão necessária."
        )

    print(f"[OK] Feições na malha: {len(feicoes)}")
    print(f"[OK] Distritos no banco: {total}")
    print("[OK] Códigos correspondentes: 96/96")
    print("[OK] SRID: 4674")
    print(f"[BANCO] Geometrias existentes: {com_geometria}")

    return feicoes, com_geometria


def carregar_geometria_distritos():
    feicoes, existentes = verificar_geometria_distritos()

    if existentes != 0:
        raise RuntimeError(
            "As geometrias já estão carregadas. "
            "Não serão sobrescritas."
        )

    buffer = io.StringIO(newline="")

    escritor = csv.writer(
        buffer,
        lineterminator="\n"
    )

    for codigo, wkb_hex in feicoes:
        escritor.writerow([codigo, wkb_hex])

    sql = """
BEGIN;

LOCK TABLE core.distritos IN EXCLUSIVE MODE;

DO $pre$
BEGIN
    IF (SELECT COUNT(*) FROM core.distritos) <> 96
       OR EXISTS (
           SELECT 1 FROM core.distritos
           WHERE geom IS NOT NULL
       )
    THEN
        RAISE EXCEPTION
            'Estado dos distritos incompatível com a carga';
    END IF;
END;
$pre$;

CREATE TEMP TABLE temp_gpkg_hex (
    cd_dist VARCHAR(9) PRIMARY KEY,
    wkb_hex TEXT NOT NULL
) ON COMMIT DROP;

COPY temp_gpkg_hex (cd_dist, wkb_hex)
FROM STDIN WITH (FORMAT CSV);
"""

    sql += buffer.getvalue()
    sql += "\\.\n"

    sql += """
CREATE TEMP TABLE temp_geom (
    cd_dist VARCHAR(9) PRIMARY KEY,
    geom geometry(MultiPolygon, 4674) NOT NULL
) ON COMMIT DROP;

INSERT INTO temp_geom (cd_dist, geom)
SELECT
    cd_dist,
    ST_Multi(
        ST_GeomFromWKB(
            decode(wkb_hex, 'hex'),
            4674
        )
    )
FROM temp_gpkg_hex;

DO $validacao$
BEGIN
    IF (SELECT COUNT(*) FROM temp_geom) <> 96 THEN
        RAISE EXCEPTION 'Quantidade de geometrias divergente';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM temp_geom
        WHERE ST_IsEmpty(geom)
           OR NOT ST_IsValid(geom)
    ) THEN
        RAISE EXCEPTION 'Geometrias inválidas ou vazias';
    END IF;

    IF EXISTS (
        SELECT 1 FROM temp_geom t
        LEFT JOIN core.distritos d
            ON t.cd_dist = d.cd_dist
        WHERE d.cd_dist IS NULL
    ) THEN
        RAISE EXCEPTION 'Distritos desconhecidos na malha';
    END IF;
END;
$validacao$;

UPDATE core.distritos d
SET geom = t.geom
FROM temp_geom t
WHERE d.cd_dist = t.cd_dist;

DO $final$
BEGIN
    IF (SELECT COUNT(geom) FROM core.distritos) <> 96
       OR EXISTS (
           SELECT 1 FROM core.distritos
           WHERE geom IS NULL
              OR NOT ST_IsValid(geom)
              OR ST_IsEmpty(geom)
       )
    THEN
        RAISE EXCEPTION 'Validação espacial final falhou';
    END IF;
END;
$final$;

INSERT INTO meta.cargas_etl (
    fonte,
    tabela_destino,
    arquivo_origem,
    registros_esperados,
    registros_carregados,
    status,
    concluida_em,
    observacoes
)
VALUES (
    'ibge',
    'core.distritos',
    'SP_distritos_CD2022.gpkg',
    96,
    96,
    'concluida',
    CURRENT_TIMESTAMP,
    'Geometrias distritais SIRGAS 2000 EPSG:4674'
);

COMMIT;

SELECT
    COUNT(geom) AS geometrias_carregadas
FROM core.distritos;
"""

    print("\n[IMPORTANDO] 96 geometrias distritais")

    resultado = subprocess.run(
        DOCKER,
        input=sql,
        text=True,
        capture_output=True,
        encoding="utf-8"
    )

    if resultado.stdout:
        print(resultado.stdout)

    if resultado.stderr:
        print(resultado.stderr)

    if resultado.returncode != 0:
        raise RuntimeError(
            "Falha na carga espacial. "
            "A transação não foi confirmada."
        )

    print("[OK] Geometrias distritais carregadas.")



# ============================================================
# GEOMETRIAS - SETORES IBGE
# ============================================================

GPKG_SETORES = (
    ROOT / "data/raw/ibge/SP_setores_CD2022.gpkg"
)

TABELA_GPKG_SETORES = '"SP_setores_CD2022"'

TOTAL_SETORES = 27301


def abrir_malha_setores():
    if not GPKG_SETORES.is_file():
        raise FileNotFoundError(GPKG_SETORES)

    conexao = sqlite3.connect(
        f"file:{GPKG_SETORES.resolve()}?mode=ro",
        uri=True
    )

    try:
        metadados = conexao.execute("""
            SELECT column_name, srs_id
            FROM gpkg_geometry_columns
            WHERE table_name = 'SP_setores_CD2022'
        """).fetchall()

        if metadados != [("geom", 4674)]:
            raise ValueError(
                f"Metadados inesperados: {metadados}"
            )

        return conexao

    except BaseException:
        conexao.close()
        raise


def verificar_geometria_setores():
    print("\n" + "=" * 60)
    print("APOKET - VERIFICAÇÃO DA MALHA SETORIAL")
    print("=" * 60)

    conexao = abrir_malha_setores()

    try:
        registros = conexao.execute(f"""
            SELECT CD_SETOR, geom IS NOT NULL
            FROM {TABELA_GPKG_SETORES}
            WHERE CAST(CD_MUN AS TEXT) = ?
        """, ("3550308",)).fetchall()

    finally:
        conexao.close()

    codigos = [str(r[0]) for r in registros]

    if len(registros) != TOTAL_SETORES:
        raise ValueError(
            f"Malha com {len(registros):,} feições. "
            f"Esperadas {TOTAL_SETORES:,}."
        )

    if len(set(codigos)) != TOTAL_SETORES:
        raise ValueError(
            "Códigos de setores duplicados na malha."
        )

    if any(not possui for _, possui in registros):
        raise ValueError(
            "Existem geometrias ausentes na malha."
        )

    if any(
        re.fullmatch(r"3550308[0-9]{8}", c) is None
        for c in codigos
    ):
        raise ValueError(
            "Existem códigos setoriais inválidos."
        )

    codigos_banco_lista = consultar(
        "SELECT cd_setor FROM core.setores_ibge"
    ).splitlines()

    codigos_banco = set(codigos_banco_lista)

    if (
        len(codigos_banco_lista) != TOTAL_SETORES
        or len(codigos_banco) != TOTAL_SETORES
        or codigos_banco != set(codigos)
    ):
        raise ValueError(
            "Códigos da malha e do banco divergentes."
        )

    resultado = consultar("""
        SELECT
            COUNT(*)::text || '|' ||
            COUNT(geom)::text
        FROM core.setores_ibge;
    """)

    total, geometrias = map(
        int,
        resultado.split("|")
    )

    if total != TOTAL_SETORES:
        raise ValueError(
            "Quantidade de setores divergente no banco."
        )

    if geometrias not in (0, TOTAL_SETORES):
        raise ValueError(
            "Carga espacial parcial detectada. "
            "Não sobrescrever automaticamente."
        )

    print(f"[OK] Feições na malha: {len(registros):,}")
    print(f"[OK] Setores no banco: {total:,}")
    print("[OK] Códigos correspondentes")
    print("[OK] Geometrias de origem presentes")
    print("[OK] SRID: 4674")
    print(
        f"[BANCO] Geometrias existentes: "
        f"{geometrias:,}"
    )

    return geometrias



def carregar_geometria_setores():
    """
    Importa as geometrias dos 27.301 setores do IBGE.

    Reutiliza:
    - verificar_geometria_setores()
    - abrir_malha_setores()
    - extrair_wkb_geopackage()
    - consultar()
    - DOCKER

    Segurança:
    - Preserva o GeoPackage original.
    - Usa uma única transação PostgreSQL.
    - Detecta geometrias inválidas.
    - Corrige somente polígonos inválidos.
    - Bloqueia variação de área acima de 1%.
    - Valida todas as geometrias antes do COMMIT.
    - Impede uma segunda carga.
    """

    # ====================================================
    # 1. VERIFICAR O ESTADO ATUAL
    # ====================================================

    existentes = verificar_geometria_setores()

    if existentes != 0:
        raise RuntimeError(
            "As geometrias dos setores já estão "
            "carregadas. A operação não será repetida."
        )

    # ====================================================
    # 2. INICIAR TRANSAÇÃO E TABELA TEMPORÁRIA
    # ====================================================

    sql_inicio = """
BEGIN;

LOCK TABLE core.setores_ibge IN EXCLUSIVE MODE;

DO $pre$
BEGIN
    IF (
        SELECT COUNT(*)
        FROM core.setores_ibge
    ) <> 27301 THEN
        RAISE EXCEPTION
            'Quantidade de setores no banco divergente';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM core.setores_ibge
        WHERE geom IS NOT NULL
    ) THEN
        RAISE EXCEPTION
            'Existem geometrias previamente carregadas';
    END IF;
END;
$pre$;

CREATE TEMP TABLE apoket_setores_wkb (
    cd_setor VARCHAR(15) PRIMARY KEY,
    wkb_hex TEXT NOT NULL
) ON COMMIT DROP;

COPY apoket_setores_wkb (
    cd_setor,
    wkb_hex
)
FROM STDIN WITH (FORMAT CSV);
"""

    # ====================================================
    # 3. CONVERTER, DIAGNOSTICAR E CORRIGIR
    # ====================================================

    sql_final = """
-- ----------------------------------------------------
-- A. CONVERTER WKB PARA GEOMETRIA POSTGIS
-- ----------------------------------------------------

CREATE TEMP TABLE apoket_setores_geom (
    cd_setor VARCHAR(15) PRIMARY KEY,
    geom geometry(MultiPolygon, 4674) NOT NULL
) ON COMMIT DROP;

INSERT INTO apoket_setores_geom (
    cd_setor,
    geom
)
SELECT
    cd_setor,
    ST_Multi(
        ST_GeomFromWKB(
            decode(wkb_hex, 'hex'),
            4674
        )
    )
FROM apoket_setores_wkb;


-- ----------------------------------------------------
-- B. IDENTIFICAR GEOMETRIAS INVALIDAS
-- ----------------------------------------------------

CREATE TEMP TABLE apoket_setores_correcoes
ON COMMIT DROP AS

WITH invalidos AS (
    SELECT
        cd_setor,

        geom AS geom_original,

        ST_IsValidReason(geom) AS motivo,

        ST_Multi(
            ST_CollectionExtract(
                ST_MakeValid(geom),
                3
            )
        )::geometry(MultiPolygon, 4674)
            AS geom_corrigida

    FROM apoket_setores_geom

    WHERE NOT ST_IsValid(geom, 0)
)

SELECT
    cd_setor,
    motivo,
    geom_original,
    geom_corrigida,

    ST_Area(
        ST_Transform(
            geom_original,
            31983
        )
    ) AS area_antes_m2,

    ST_Area(
        ST_Transform(
            geom_corrigida,
            31983
        )
    ) AS area_depois_m2

FROM invalidos;


-- ----------------------------------------------------
-- C. RELATORIO DAS GEOMETRIAS PROBLEMATICAS
-- ----------------------------------------------------

SELECT
    COUNT(*) AS geometrias_invalidas_encontradas
FROM apoket_setores_correcoes;

SELECT
    cd_setor,
    motivo,

    ROUND(
        area_antes_m2::numeric,
        2
    ) AS area_antes_m2,

    ROUND(
        area_depois_m2::numeric,
        2
    ) AS area_depois_m2,

    ROUND(
        (
            100.0 *
            ABS(
                area_depois_m2 - area_antes_m2
            )
            / NULLIF(area_antes_m2, 0)
        )::numeric,
        4
    ) AS diferenca_percentual

FROM apoket_setores_correcoes
ORDER BY cd_setor;


-- ----------------------------------------------------
-- D. VALIDAR AS CORRECOES ANTES DE APLICAR
-- ----------------------------------------------------

DO $seguranca$
DECLARE
    quantidade_invalidas INTEGER;
    quantidade_reprovadas INTEGER;

BEGIN
    SELECT COUNT(*)
    INTO quantidade_invalidas
    FROM apoket_setores_correcoes;

    RAISE NOTICE
        'Setores com geometria invalida: %',
        quantidade_invalidas;

    SELECT COUNT(*)
    INTO quantidade_reprovadas
    FROM apoket_setores_correcoes

    WHERE
        geom_corrigida IS NULL

        OR ST_IsEmpty(geom_corrigida)

        OR NOT ST_IsValid(
            geom_corrigida,
            0
        )

        OR area_antes_m2 IS NULL

        OR area_depois_m2 IS NULL

        OR area_antes_m2 <= 0

        OR area_depois_m2 <= 0

        OR COALESCE(
            ABS(
                area_depois_m2 - area_antes_m2
            ) / NULLIF(area_antes_m2, 0),
            1.0
        ) > 0.01;

    IF quantidade_reprovadas > 0 THEN

        RAISE EXCEPTION
            'Existem % correcoes geometricas '
            'que exigem revisao manual',
            quantidade_reprovadas;

    END IF;

    RAISE NOTICE
        'Correcoes aprovadas: %',
        quantidade_invalidas;

END;
$seguranca$;


-- ----------------------------------------------------
-- E. CORRIGIR SOMENTE AS GEOMETRIAS INVALIDAS
-- ----------------------------------------------------

UPDATE apoket_setores_geom AS destino

SET geom = correcao.geom_corrigida

FROM apoket_setores_correcoes AS correcao

WHERE destino.cd_setor = correcao.cd_setor;


-- ----------------------------------------------------
-- F. VALIDAR TODOS OS 27.301 SETORES
-- ----------------------------------------------------

DO $validacao$
BEGIN

    IF (
        SELECT COUNT(*)
        FROM apoket_setores_geom
    ) <> 27301 THEN

        RAISE EXCEPTION
            'Quantidade de setores divergente';

    END IF;

    IF EXISTS (
        SELECT 1
        FROM apoket_setores_geom

        WHERE geom IS NULL
           OR ST_IsEmpty(geom)
           OR NOT ST_IsValid(geom, 0)
           OR ST_SRID(geom) <> 4674
    ) THEN

        RAISE EXCEPTION
            'Ainda existem geometrias invalidas';

    END IF;

    IF EXISTS (
        SELECT 1
        FROM apoket_setores_geom AS g

        LEFT JOIN core.setores_ibge AS s
            ON s.cd_setor = g.cd_setor

        WHERE s.cd_setor IS NULL
    ) THEN

        RAISE EXCEPTION
            'Existem setores desconhecidos na malha';

    END IF;

END;
$validacao$;


-- ----------------------------------------------------
-- G. ATUALIZAR A TABELA DEFINITIVA
-- ----------------------------------------------------

UPDATE core.setores_ibge AS s

SET geom = g.geom

FROM apoket_setores_geom AS g

WHERE s.cd_setor = g.cd_setor;


-- ----------------------------------------------------
-- H. VALIDACAO FINAL NO CORE
-- ----------------------------------------------------

DO $final$
BEGIN

    IF (
        SELECT COUNT(geom)
        FROM core.setores_ibge
    ) <> 27301 THEN

        RAISE EXCEPTION
            'Nem todos os setores receberam geometria';

    END IF;

    IF EXISTS (
        SELECT 1
        FROM core.setores_ibge

        WHERE geom IS NULL
           OR ST_IsEmpty(geom)
           OR NOT ST_IsValid(geom, 0)
           OR ST_SRID(geom) <> 4674
    ) THEN

        RAISE EXCEPTION
            'Falha na validacao espacial final';

    END IF;

END;
$final$;


-- ----------------------------------------------------
-- I. REGISTRAR A CARGA NO META
-- ----------------------------------------------------

INSERT INTO meta.cargas_etl (
    fonte,
    tabela_destino,
    arquivo_origem,
    registros_esperados,
    registros_carregados,
    status,
    concluida_em,
    observacoes
)

VALUES (
    'ibge',
    'core.setores_ibge',
    'SP_setores_CD2022.gpkg',
    27301,
    27301,
    'concluida',
    CURRENT_TIMESTAMP,
    'Geometrias setoriais EPSG:4674; '
    'correcoes topologicas validadas via '
    'ST_MakeValid com limite de 1% de area'
);


-- ----------------------------------------------------
-- J. CONFIRMAR TRANSACAO
-- ----------------------------------------------------

COMMIT;


-- ----------------------------------------------------
-- K. CONFERENCIA APOS O COMMIT
-- ----------------------------------------------------

SELECT
    COUNT(*) AS setores,

    COUNT(geom) AS com_geometria,

    COUNT(*) FILTER (
        WHERE ST_IsValid(geom, 0)
    ) AS geometrias_validas,

    COUNT(*) FILTER (
        WHERE ST_IsEmpty(geom)
    ) AS geometrias_vazias,

    MIN(ST_SRID(geom)) AS srid

FROM core.setores_ibge;
"""

    # ====================================================
    # 4. ENVIAR DADOS AO POSTGRESQL
    # ====================================================

    print(
        "\n[IMPORTANDO] 27.301 geometrias setoriais",
        flush=True
    )

    print(
        "[INFO] Geometrias inválidas serão "
        "diagnosticadas antes da atualização.",
        flush=True
    )

    enviados = 0
    processo = None
    conexao = None

    # Guarda o log fora da memória.
    # Também preserva a saída SQL em caso de erro.
    with tempfile.TemporaryFile(
        mode="w+t",
        encoding="utf-8"
    ) as log:

        try:

            conexao = abrir_malha_setores()

            processo = subprocess.Popen(
                DOCKER,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                bufsize=1
            )

            processo.stdin.write(sql_inicio)
            processo.stdin.flush()

            escritor = csv.writer(
                processo.stdin,
                lineterminator="\n"
            )

            # ----------------------------------------
            # STREAMING DO GEOPACKAGE
            # ----------------------------------------

            cursor = conexao.execute(f"""
                SELECT
                    CD_SETOR,
                    geom
                FROM {TABELA_GPKG_SETORES}

                WHERE CAST(CD_MUN AS TEXT) = ?

                ORDER BY CD_SETOR
            """, ("3550308",))

            for codigo, geometria in cursor:

                codigo = str(codigo)

                if re.fullmatch(
                    r"3550308[0-9]{8}",
                    codigo
                ) is None:

                    raise ValueError(
                        f"Código de setor inválido: {codigo}"
                    )

                wkb_hex = extrair_wkb_geopackage(
                    geometria
                )

                escritor.writerow([
                    codigo,
                    wkb_hex
                ])

                enviados += 1

                if enviados % 5000 == 0:
                    print(
                        f"  Enviados: "
                        f"{enviados:,}/27.301",
                        flush=True
                    )

            # ----------------------------------------
            # VALIDAR QUANTIDADE ENVIADA
            # ----------------------------------------

            if enviados != TOTAL_SETORES:
                raise ValueError(
                    f"Quantidade enviada divergente: "
                    f"{enviados:,}"
                )

            # Finaliza o COPY.
            processo.stdin.write("\\.\n")

            # Executa conversão, correção,
            # validação, atualização e COMMIT.
            processo.stdin.write(sql_final)

            processo.stdin.close()

            retorno = processo.wait()

        except BaseException:

            # Uma conexão encerrada antes do COMMIT
            # deixa a transação sem confirmação.
            if processo is not None:

                if (
                    processo.stdin is not None
                    and not processo.stdin.closed
                ):
                    try:
                        processo.stdin.close()
                    except OSError:
                        pass

                if processo.poll() is None:
                    processo.terminate()

                processo.wait()

            log.seek(0)
            print("\n[LOG DO POSTGRESQL]")
            print(log.read())

            raise

        finally:

            if conexao is not None:
                conexao.close()

        log.seek(0)
        saida = log.read()

    # ====================================================
    # 5. CONFERIR RESULTADO DO POSTGRESQL
    # ====================================================

    print("\n[POSTGRESQL]")
    print(saida)

    if retorno != 0:
        raise RuntimeError(
            "Carga espacial falhou. "
            "Consulte o diagnóstico do PostgreSQL."
        )

    resultado = consultar("""
        SELECT
            COUNT(geom)
        FROM core.setores_ibge;
    """)

    quantidade_banco = int(resultado)

    if quantidade_banco != TOTAL_SETORES:
        raise RuntimeError(
            "Contagem de geometrias divergente "
            "após a importação."
        )

    # ====================================================
    # 6. RESULTADO FINAL
    # ====================================================

    print("\n" + "=" * 60)
    print("APOKET - CARGA ESPACIAL CONCLUÍDA")
    print("=" * 60)

    print(
        f"Setores com geometria: "
        f"{quantidade_banco:,}"
    )

    print("SRID: 4674")
    print("Situação: OK")


# ============================================================
# OVERTURE - PONTOS COMERCIAIS
# ============================================================

OVERTURE_ARQUIVO = (
    ROOT / "data/raw/overture/places_sp_bbox.parquet"
)


def verificar_overture():
    import pyarrow.parquet as pq

    print("\n" + "=" * 60)
    print("APOKET - VERIFICAÇÃO OVERTURE")
    print("=" * 60)

    # 1. Verificar se o arquivo existe
    if not OVERTURE_ARQUIVO.is_file():
        raise FileNotFoundError(
            f"Arquivo Overture não encontrado: {OVERTURE_ARQUIVO}"
        )

    campos = {
        "id",
        "geometry",
        "names",
        "basic_category",
        "taxonomy",
        "confidence",
        "operating_status",
        "version",
        "brand",
        "addresses",
        "websites",
        "phones",
        "emails",
        "socials",
        "sources",
    }

    # 2. Ler e validar o Parquet
    parquet = pq.ParquetFile(OVERTURE_ARQUIVO)

    try:
        disponiveis = set(parquet.schema_arrow.names)
        faltantes = campos - disponiveis

        if faltantes:
            raise ValueError(
                f"Campos obrigatórios ausentes: {sorted(faltantes)}"
            )

        metadados = parquet.schema_arrow.metadata or {}

        if b"geo" not in metadados:
            raise ValueError(
                "Metadados GeoParquet ausentes."
            )

        # Quantidade real informada pelo arquivo
        total = parquet.metadata.num_rows

        # Não aceita arquivo sem registros
        if total <= 0:
            raise ValueError(
                "Arquivo Overture vazio."
            )

        if parquet.metadata.num_row_groups <= 0:
            raise ValueError(
                "Arquivo Overture sem grupos de registros."
            )

    finally:
        # Importante no Windows: libera o arquivo
        parquet.close()

    # 3. Verificar a situação do banco
    banco = int(consultar("""
        SELECT COUNT(*)
        FROM core.pontos_overture;
    """))

    distritos = int(consultar("""
        SELECT COUNT(geom)
        FROM core.distritos;
    """))

    # 4. Exibir os resultados
    print(f"[ARQUIVO] {OVERTURE_ARQUIVO.name}")
    print(f"[ORIGEM] {total:,} pontos")
    print(f"[BANCO] {banco:,} pontos")
    print(f"[DISTRITOS] {distritos}/96")

    # 5. Validar a geometria dos distritos
    if distritos != 96:
        raise ValueError(
            "Os 96 distritos precisam ter geometria."
        )

    # 6. Impedir uma carga duplicada
    if banco != 0:
        raise RuntimeError(
            "Tabela Overture não está vazia. "
            "Carga repetida bloqueada."
        )

    print("[OK] Estrutura e metadados validados.")
    print(f"[OK] Quantidade detectada: {total:,} registros.")
    print("[OK] Pronto para importar.")

    return total


def carregar_overture():
    import csv
    import json
    import math
    import struct
    import subprocess
    import tempfile

    import pyarrow.parquet as pq

    esperado = verificar_overture()

    print("\n" + "=" * 60)
    print("APOKET - CARGA OVERTURE")
    print("=" * 60)

    # ----------------------------------------------------
    # 1. INICIAR TRANSAÇÃO
    # ----------------------------------------------------

    sql_inicio = """
BEGIN;

LOCK TABLE core.pontos_overture IN EXCLUSIVE MODE;

DO $pre$
BEGIN
    IF EXISTS (
        SELECT 1 FROM core.pontos_overture
    ) THEN
        RAISE EXCEPTION
            'Tabela Overture ja possui registros';
    END IF;
END;
$pre$;

CREATE TEMP TABLE apoket_overture_raw (
    id TEXT PRIMARY KEY,
    wkb_hex TEXT NOT NULL,
    nome TEXT,
    categoria_basica TEXT,
    categoria_taxonomia TEXT,
    confianca DOUBLE PRECISION,
    situacao_operacional TEXT,
    versao INTEGER,
    nomes JSONB,
    taxonomia JSONB,
    marca JSONB,
    enderecos JSONB,
    contatos JSONB,
    fontes JSONB
) ON COMMIT DROP;

COPY apoket_overture_raw (
    id,
    wkb_hex,
    nome,
    categoria_basica,
    categoria_taxonomia,
    confianca,
    situacao_operacional,
    versao,
    nomes,
    taxonomia,
    marca,
    enderecos,
    contatos,
    fontes
)
FROM STDIN WITH (FORMAT CSV, NULL '');
"""

    # ----------------------------------------------------
    # 2. CONVERTER E LOCALIZAR OS PONTOS
    # ----------------------------------------------------

    sql_final = f"""
-- Converter WKB para geometria PostGIS.

CREATE TEMP TABLE apoket_overture_geom
ON COMMIT DROP AS
SELECT
    id,
    ST_GeomFromWKB(
        decode(wkb_hex, 'hex'),
        4326
    )::geometry(Point, 4326) AS geom
FROM apoket_overture_raw;

CREATE UNIQUE INDEX apoket_overture_geom_id_idx
ON apoket_overture_geom (id);

ANALYZE apoket_overture_geom;

-- Conferência dos dados de origem.

DO $validacao$
BEGIN
    IF (
        SELECT COUNT(*)
        FROM apoket_overture_geom
    ) <> {esperado} THEN
        RAISE EXCEPTION
            'Quantidade de pontos divergente';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM apoket_overture_geom
        WHERE geom IS NULL
           OR ST_IsEmpty(geom)
           OR NOT ST_IsValid(geom)
           OR NOT ST_X(geom) BETWEEN -180 AND 180
           OR NOT ST_Y(geom) BETWEEN -90 AND 90
    ) THEN
        RAISE EXCEPTION
            'Coordenadas ou geometrias invalidas';
    END IF;
END;
$validacao$;

-- Encontrar o distrito que cobre cada ponto.
-- ST_Covers inclui pontos sobre fronteiras.

CREATE TEMP TABLE apoket_overture_localizacao
ON COMMIT DROP AS
SELECT
    g.id,
    MIN(d.cd_dist) AS primeiro_distrito,
    COUNT(d.cd_dist)::integer AS qtd_distritos
FROM apoket_overture_geom g
LEFT JOIN core.distritos d
    ON ST_Covers(
        d.geom,
        ST_Transform(g.geom, 4674)
    )
GROUP BY g.id;

CREATE UNIQUE INDEX apoket_overture_loc_id_idx
ON apoket_overture_localizacao (id);

-- Mostrar quantos pontos pertencem ao município.

SELECT
    COUNT(*) AS pontos_bbox,
    COUNT(*) FILTER (
        WHERE qtd_distritos > 0
    ) AS pontos_no_municipio,
    COUNT(*) FILTER (
        WHERE qtd_distritos = 0
    ) AS pontos_fora_municipio,
    COUNT(*) FILTER (
        WHERE qtd_distritos > 1
    ) AS pontos_sobre_fronteiras
FROM apoket_overture_localizacao;

-- Impedir resultado vazio inesperado.

DO $recorte$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM apoket_overture_localizacao
        WHERE qtd_distritos > 0
    ) THEN
        RAISE EXCEPTION
            'Recorte geográfico retornou zero pontos';
    END IF;
END;
$recorte$;

-- Importar somente os pontos do município.

INSERT INTO core.pontos_overture (
    id,
    cd_dist,
    qtd_distritos,
    nome,
    categoria_basica,
    categoria_taxonomia,
    confianca,
    situacao_operacional,
    versao,
    nomes,
    taxonomia,
    marca,
    enderecos,
    contatos,
    fontes,
    geom
)
SELECT
    r.id,

    CASE
        WHEN l.qtd_distritos = 1
        THEN l.primeiro_distrito
        ELSE NULL
    END,

    l.qtd_distritos,
    r.nome,
    r.categoria_basica,
    r.categoria_taxonomia,
    r.confianca,
    r.situacao_operacional,
    r.versao,
    r.nomes,
    r.taxonomia,
    r.marca,
    r.enderecos,
    r.contatos,
    r.fontes,
    g.geom

FROM apoket_overture_raw r
JOIN apoket_overture_geom g
    ON g.id = r.id
JOIN apoket_overture_localizacao l
    ON l.id = r.id
WHERE l.qtd_distritos > 0;

-- Verificar a contagem e a atribuição.

DO $final$
BEGIN
    IF (
        SELECT COUNT(*)
        FROM core.pontos_overture
    ) <> (
        SELECT COUNT(*)
        FROM apoket_overture_localizacao
        WHERE qtd_distritos > 0
    ) THEN
        RAISE EXCEPTION
            'Quantidade de pontos carregados divergente';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM core.pontos_overture
        WHERE geom IS NULL
           OR ST_IsEmpty(geom)
           OR NOT ST_IsValid(geom)
           OR ST_SRID(geom) <> 4326
    ) THEN
        RAISE EXCEPTION
            'Validacao espacial Overture falhou';
    END IF;
END;
$final$;

-- Registrar a carga, distinguindo origem e recorte.

INSERT INTO meta.cargas_etl (
    fonte,
    tabela_destino,
    arquivo_origem,
    registros_esperados,
    registros_carregados,
    status,
    concluida_em,
    observacoes
)
VALUES (
    'overture',
    'core.pontos_overture',
    'places_sp_bbox.parquet',
    {esperado},
    (SELECT COUNT(*) FROM core.pontos_overture),
    'concluida',
    CURRENT_TIMESTAMP,
    'Recorte espacial por distritos oficiais; '
    'pontos de fronteira preservados sem '
    'atribuicao distrital arbitraria'
);

COMMIT;

-- Resultado após a confirmação.

SELECT
    COUNT(*) AS pontos_carregados,
    COUNT(*) FILTER (
        WHERE cd_dist IS NOT NULL
    ) AS pontos_com_distrito,
    COUNT(*) FILTER (
        WHERE qtd_distritos > 1
    ) AS pontos_fronteira,
    COUNT(*) FILTER (
        WHERE categoria_basica IS NULL
    ) AS sem_categoria
FROM core.pontos_overture;
"""

    # ----------------------------------------------------
    # 3. FUNÇÕES AUXILIARES
    # ----------------------------------------------------

    def para_json(valor):
        if valor is None:
            return None

        return json.dumps(
            valor,
            ensure_ascii=False,
            separators=(",", ":")
        )

    def extrair_ponto_wkb(valor):
        if valor is None or len(valor) != 21:
            raise ValueError(
                "Geometria Point WKB ausente ou inválida."
            )

        ordem = "<" if valor[0] == 1 else ">"

        if valor[0] not in (0, 1):
            raise ValueError("Ordem de bytes inválida.")

        tipo = struct.unpack_from(
            ordem + "I",
            valor,
            1
        )[0]

        if tipo != 1:
            raise ValueError(
                f"Tipo geométrico inesperado: {tipo}"
            )

        longitude, latitude = struct.unpack_from(
            ordem + "dd",
            valor,
            5
        )

        if not (
            math.isfinite(longitude)
            and math.isfinite(latitude)
            and -180 <= longitude <= 180
            and -90 <= latitude <= 90
        ):
            raise ValueError(
                "Coordenadas geográficas inválidas."
            )

        return valor.hex()

    # ----------------------------------------------------
    # 4. STREAMING DO GEOPARQUET
    # ----------------------------------------------------

    campos = [
        "id", "geometry", "names",
        "basic_category", "taxonomy",
        "confidence", "operating_status",
        "version", "brand", "addresses",
        "websites", "phones", "emails",
        "socials", "sources"
    ]

    enviados = 0
    processo = None

    with tempfile.TemporaryFile(
        mode="w+t",
        encoding="utf-8"
    ) as log:

        try:
            processo = subprocess.Popen(
                DOCKER,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                bufsize=1
            )

            processo.stdin.write(sql_inicio)
            processo.stdin.flush()

            escritor = csv.writer(
                processo.stdin,
                lineterminator="\n"
            )

            parquet = pq.ParquetFile(OVERTURE_ARQUIVO)

            for lote in parquet.iter_batches(
                batch_size=5000,
                columns=campos
            ):
                for registro in lote.to_pylist():

                    identificador = registro["id"]

                    if not identificador:
                        raise ValueError(
                            "ID Overture ausente."
                        )

                    nomes = registro["names"] or {}
                    taxonomia = registro["taxonomy"] or {}

                    contatos = {
                        "websites": registro["websites"],
                        "phones": registro["phones"],
                        "emails": registro["emails"],
                        "socials": registro["socials"]
                    }

                    contatos = {
                        chave: valor
                        for chave, valor in contatos.items()
                        if valor is not None
                    }

                    escritor.writerow([
                        identificador,
                        extrair_ponto_wkb(
                            registro["geometry"]
                        ),
                        nomes.get("primary"),
                        registro["basic_category"],
                        taxonomia.get("primary"),
                        registro["confidence"],
                        registro["operating_status"],
                        registro["version"],
                        para_json(registro["names"]),
                        para_json(registro["taxonomy"]),
                        para_json(registro["brand"]),
                        para_json(registro["addresses"]),
                        para_json(contatos) if contatos else None,
                        para_json(registro["sources"])
                    ])

                    enviados += 1

                    if enviados % 50000 == 0:
                        print(
                            f"[ENVIADOS] "
                            f"{enviados:,}/{esperado:,}",
                            flush=True
                        )

            if enviados != esperado:
                raise ValueError(
                    f"Quantidade enviada divergente: {enviados}"
                )

            processo.stdin.write("\\.\n")
            processo.stdin.write(sql_final)
            processo.stdin.close()

            retorno = processo.wait()

        except BaseException:
            if processo is not None:
                if (
                    processo.stdin is not None
                    and not processo.stdin.closed
                ):
                    try:
                        processo.stdin.close()
                    except OSError:
                        pass

                if processo.poll() is None:
                    processo.terminate()

                processo.wait()

            log.seek(0)
            print("\n[LOG POSTGRESQL]")
            print(log.read())
            raise

        log.seek(0)
        saida = log.read()

    print("\n[POSTGRESQL]")
    print(saida)

    if retorno != 0:
        raise RuntimeError(
            "Falha na importação Overture. "
            "A transação não foi confirmada."
        )

    total_banco = int(consultar("""
        SELECT COUNT(*)
        FROM core.pontos_overture;
    """))

    if total_banco <= 0 or total_banco > esperado:
        raise RuntimeError(
            "Contagem inesperada após a carga."
        )

    print("\n" + "=" * 60)
    print("APOKET - OVERTURE CARREGADO")
    print("=" * 60)

    print(f"Pontos na origem: {esperado:,}")
    print(f"Pontos no município: {total_banco:,}")
    print("SRID: 4326")
    print("Situação: OK")



# ============================================================
# DEMOGRAFIA IBGE - CENSO 2022
# ============================================================

DEMOGRAFIA_ARQUIVO = (
    ROOT / "data/processed/ibge/tratados/"
    "setores_sp_integrado.parquet"
)

DEMOGRAFIA_TOTAL = 27301
DEMOGRAFIA_POPULACAO = 11451999
DEMOGRAFIA_DOMICILIOS = 4996529


def verificar_demografia_setores():
    """
    Confere os dados demograficos tratados com o banco.

    Esta etapa nao modifica nenhum registro.
    """

    import re

    import pyarrow.parquet as pq

    print("\n" + "=" * 60)
    print("APOKET - VERIFICACAO DEMOGRAFICA")
    print("=" * 60)

    if not DEMOGRAFIA_ARQUIVO.is_file():
        raise FileNotFoundError(DEMOGRAFIA_ARQUIVO)

    campos = [
        "CD_SETOR",
        "CD_DIST",
        "v0001",
        "v0002",
    ]

    tabela = pq.read_table(
        DEMOGRAFIA_ARQUIVO,
        columns=campos
    )

    registros = tabela.to_pylist()

    if len(registros) != DEMOGRAFIA_TOTAL:
        raise ValueError(
            f"Esperados {DEMOGRAFIA_TOTAL:,} setores, "
            f"encontrados {len(registros):,}."
        )

    dados = []
    codigos = set()
    soma_populacao = 0
    soma_domicilios = 0

    for registro in registros:

        codigo = str(registro["CD_SETOR"])
        distrito = str(registro["CD_DIST"])

        if not re.fullmatch(r"[0-9]{15}", codigo):
            raise ValueError(
                f"Codigo de setor invalido: {codigo}"
            )

        if not re.fullmatch(r"[0-9]{9}", distrito):
            raise ValueError(
                f"Codigo de distrito invalido: {distrito}"
            )

        if codigo in codigos:
            raise ValueError(
                f"Setor duplicado: {codigo}"
            )

        codigos.add(codigo)

        valores = []

        for campo in ("v0001", "v0002"):
            valor = registro[campo]

            if valor is None:
                raise ValueError(
                    f"Campo {campo} ausente no setor {codigo}"
                )

            valor = str(valor).strip()

            if not re.fullmatch(r"[0-9]+", valor):
                raise ValueError(
                    f"Valor invalido no setor {codigo}: "
                    f"{campo}={valor!r}"
                )

            valores.append(int(valor))

        populacao, domicilios = valores

        dados.append((
            codigo,
            distrito,
            populacao,
            domicilios
        ))

        soma_populacao += populacao
        soma_domicilios += domicilios

    # Conferir os totais obtidos na auditoria anterior.
    if soma_populacao != DEMOGRAFIA_POPULACAO:
        raise ValueError(
            "Soma populacional diferente da auditoria."
        )

    if soma_domicilios != DEMOGRAFIA_DOMICILIOS:
        raise ValueError(
            "Soma de domicilios diferente da auditoria."
        )

    # Conferir o estado atual do banco.
    resposta = consultar("""
        SELECT
            COUNT(*)::text || '|' ||
            COUNT(populacao)::text || '|' ||
            COUNT(domicilios)::text
        FROM core.setores_ibge
    """)

    total_banco, com_populacao, com_domicilios = map(
        int,
        resposta.split("|")
    )

    if total_banco != DEMOGRAFIA_TOTAL:
        raise ValueError(
            "Quantidade de setores divergente no banco."
        )

    # Verificar cada codigo e seu distrito.
    pares_banco = {}

    linhas_banco = consultar("""
        SELECT cd_setor || '|' || cd_dist
        FROM core.setores_ibge
        ORDER BY cd_setor
    """).splitlines()

    for linha in linhas_banco:
        codigo, distrito = linha.strip().split("|", 1)
        pares_banco[codigo] = distrito

    if len(linhas_banco) != DEMOGRAFIA_TOTAL:
        raise ValueError(
            "Quantidade de chaves divergente no banco."
        )

    if len(pares_banco) != DEMOGRAFIA_TOTAL:
        raise ValueError(
            "Chaves duplicadas na consulta ao banco."
        )

    for codigo, distrito, _, _ in dados:
        if pares_banco.get(codigo) != distrito:
            raise ValueError(
                f"Distrito divergente para o setor {codigo}"
            )

    print(f"[ARQUIVO] {DEMOGRAFIA_ARQUIVO.name}")
    print(f"[OK] Setores na origem: {len(dados):,}")
    print(f"[OK] Setores no banco: {total_banco:,}")
    print("[OK] Codigos e distritos correspondentes")
    print(f"[POPULACAO] {soma_populacao:,}")
    print(f"[DOMICILIOS] {soma_domicilios:,}")
    print(f"[BANCO] Populacao preenchida: {com_populacao:,}")
    print(f"[BANCO] Domicilios preenchidos: {com_domicilios:,}")

    if com_populacao != 0 or com_domicilios != 0:
        raise RuntimeError(
            "Ja existem dados demograficos preenchidos. "
            "Atualizacao bloqueada para evitar sobrescrita."
        )

    print("[OK] Dados prontos para atualizacao.")

    return dados


def carregar_demografia_setores():
    """
    Atualiza somente populacao e domicilios.

    v0001 -> populacao
    v0002 -> domicilios

    Usa uma unica transacao e preserva geometrias,
    areas, codigos e demais campos existentes.
    """

    import csv
    import subprocess
    import tempfile

    dados = verificar_demografia_setores()

    sql_inicio = """
BEGIN;

LOCK TABLE core.setores_ibge IN EXCLUSIVE MODE;

DO $pre$
BEGIN
    IF (
        SELECT COUNT(*)
        FROM core.setores_ibge
    ) <> 27301 THEN
        RAISE EXCEPTION
            'Quantidade de setores incorreta';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM core.setores_ibge
        WHERE populacao IS NOT NULL
           OR domicilios IS NOT NULL
    ) THEN
        RAISE EXCEPTION
            'Campos demograficos ja preenchidos';
    END IF;
END;
$pre$;

CREATE TEMP TABLE apoket_demografia (
    cd_setor VARCHAR(15) PRIMARY KEY,
    cd_dist VARCHAR(9) NOT NULL,
    populacao BIGINT NOT NULL CHECK (populacao >= 0),
    domicilios BIGINT NOT NULL CHECK (domicilios >= 0)
) ON COMMIT DROP;

COPY apoket_demografia (
    cd_setor,
    cd_dist,
    populacao,
    domicilios
)
FROM STDIN WITH (FORMAT CSV);
"""

    sql_final = """
-- Validar quantidade, somas e correspondencia.

DO $validacao$
BEGIN
    IF (
        SELECT COUNT(*)
        FROM apoket_demografia
    ) <> 27301 THEN
        RAISE EXCEPTION
            'Quantidade na tabela temporaria divergente';
    END IF;

    IF (
        SELECT SUM(populacao)
        FROM apoket_demografia
    ) <> 11451999 THEN
        RAISE EXCEPTION
            'Soma da populacao divergente';
    END IF;

    IF (
        SELECT SUM(domicilios)
        FROM apoket_demografia
    ) <> 4996529 THEN
        RAISE EXCEPTION
            'Soma de domicilios divergente';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM apoket_demografia t
        LEFT JOIN core.setores_ibge s
            ON s.cd_setor = t.cd_setor
        WHERE s.cd_setor IS NULL
           OR s.cd_dist <> t.cd_dist
    ) THEN
        RAISE EXCEPTION
            'Setores ou distritos divergentes';
    END IF;
END;
$validacao$;

-- Atualizar somente as duas colunas demograficas.

UPDATE core.setores_ibge s
SET
    populacao = t.populacao,
    domicilios = t.domicilios
FROM apoket_demografia t
WHERE s.cd_setor = t.cd_setor;

-- Conferir o resultado antes do COMMIT.

DO $final$
BEGIN
    IF (
        SELECT COUNT(populacao)
        FROM core.setores_ibge
    ) <> 27301 THEN
        RAISE EXCEPTION
            'Existem setores sem populacao';
    END IF;

    IF (
        SELECT COUNT(domicilios)
        FROM core.setores_ibge
    ) <> 27301 THEN
        RAISE EXCEPTION
            'Existem setores sem domicilios';
    END IF;

    IF (
        SELECT SUM(populacao)
        FROM core.setores_ibge
    ) <> 11451999 THEN
        RAISE EXCEPTION
            'Total populacional incorreto';
    END IF;

    IF (
        SELECT SUM(domicilios)
        FROM core.setores_ibge
    ) <> 4996529 THEN
        RAISE EXCEPTION
            'Total de domicilios incorreto';
    END IF;

    IF (
        SELECT COUNT(geom)
        FROM core.setores_ibge
    ) <> 27301 THEN
        RAISE EXCEPTION
            'Geometrias ausentes apos atualizacao';
    END IF;
END;
$final$;

-- Registrar a atualizacao.

INSERT INTO meta.cargas_etl (
    fonte,
    tabela_destino,
    arquivo_origem,
    registros_esperados,
    registros_carregados,
    status,
    concluida_em,
    observacoes
)
VALUES (
    'ibge',
    'core.setores_ibge',
    'setores_sp_integrado.parquet',
    27301,
    27301,
    'concluida',
    CURRENT_TIMESTAMP,
    'Atualizacao demografica Censo 2022: '
    'populacao=v0001; domicilios=v0002'
);

COMMIT;

SELECT
    COUNT(*) AS setores,
    SUM(populacao) AS populacao,
    SUM(domicilios) AS domicilios,
    COUNT(geom) AS geometrias
FROM core.setores_ibge;
"""

    print("\n" + "=" * 60)
    print("APOKET - ATUALIZACAO DEMOGRAFICA")
    print("=" * 60)

    processo = None

    with tempfile.TemporaryFile(
        mode="w+t",
        encoding="utf-8"
    ) as log:

        try:
            processo = subprocess.Popen(
                DOCKER,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                bufsize=1
            )

            processo.stdin.write(sql_inicio)
            processo.stdin.flush()

            escritor = csv.writer(
                processo.stdin,
                lineterminator="\n"
            )

            for indice, registro in enumerate(dados, 1):
                escritor.writerow(registro)

                if indice % 5000 == 0:
                    print(
                        f"[ENVIADOS] {indice:,}/{len(dados):,}",
                        flush=True
                    )

            processo.stdin.write("\\.\n")
            processo.stdin.write(sql_final)
            processo.stdin.close()

            retorno = processo.wait()

        except BaseException:
            if processo is not None:
                if (
                    processo.stdin is not None
                    and not processo.stdin.closed
                ):
                    try:
                        processo.stdin.close()
                    except OSError:
                        pass

                if processo.poll() is None:
                    processo.terminate()

                processo.wait()

            log.seek(0)
            print(log.read())
            raise

        log.seek(0)
        saida = log.read()

    print("\n[POSTGRESQL]")
    print(saida)

    if retorno != 0:
        raise RuntimeError(
            "Atualizacao demografica falhou. "
            "A transacao nao foi confirmada."
        )

    verificacao_final = consultar("""
        SELECT
            COUNT(populacao)::text || '|' ||
            COUNT(domicilios)::text || '|' ||
            COALESCE(SUM(populacao), 0)::text || '|' ||
            COALESCE(SUM(domicilios), 0)::text
        FROM core.setores_ibge
    """)

    qtd_pop, qtd_dom, soma_pop, soma_dom = map(
        int,
        verificacao_final.split("|")
    )

    if (
        qtd_pop != DEMOGRAFIA_TOTAL
        or qtd_dom != DEMOGRAFIA_TOTAL
        or soma_pop != DEMOGRAFIA_POPULACAO
        or soma_dom != DEMOGRAFIA_DOMICILIOS
    ):
        raise RuntimeError(
            "Validacao apos o COMMIT apresentou divergencia."
        )

    print("\n" + "=" * 60)
    print("ATUALIZACAO DEMOGRAFICA CONCLUIDA")
    print("=" * 60)

    print(f"Setores atualizados: {qtd_pop:,}")
    print(f"Populacao: {soma_pop:,}")
    print(f"Domicilios: {soma_dom:,}")
    print("Geometrias preservadas.")
    print("Situacao: OK")



# ============================================================
# RENDA DISTRITAL - IBGE CENSO 2022
# ============================================================

RENDA_DISTRITOS_ARQUIVO = (
    ROOT / "data/processed/ibge/tratados/"
    "distritos_sp_integrado.parquet"
)


def verificar_renda_distritos():
    import re
    from decimal import Decimal, InvalidOperation

    import pyarrow.parquet as pq

    print("\n" + "=" * 60)
    print("APOKET - VERIFICACAO RENDA DISTRITAL")
    print("=" * 60)

    if not RENDA_DISTRITOS_ARQUIVO.is_file():
        raise FileNotFoundError(
            RENDA_DISTRITOS_ARQUIVO
        )

    tabela = pq.read_table(
        RENDA_DISTRITOS_ARQUIVO,
        columns=[
            "CD_DIST",
            "renda__V06004",
            "tem_renda",
        ],
    )

    registros = tabela.to_pylist()

    if len(registros) != 96:
        raise ValueError(
            f"Esperados 96 distritos: {len(registros)}"
        )

    distritos_banco = set(
        consultar(
            "SELECT cd_dist FROM core.distritos"
        ).splitlines()
    )

    dados = []
    codigos = set()
    disponiveis = 0
    ausentes = 0

    marcadores_ausentes = {
        "", "x", "...", "..",
        "-", "null", "none", "n/a"
    }

    for registro in registros:
        codigo = str(registro["CD_DIST"])

        if not re.fullmatch(r"[0-9]{9}", codigo):
            raise ValueError(
                f"Codigo de distrito invalido: {codigo}"
            )

        if codigo in codigos:
            raise ValueError(
                f"Distrito duplicado: {codigo}"
            )

        codigos.add(codigo)

        bruto = registro["renda__V06004"]

        if bruto is None:
            valor = None
        else:
            texto = str(bruto).strip()

            if texto.lower() in marcadores_ausentes:
                valor = None
            else:
                if "," in texto:
                    texto = (
                        texto.replace(".", "")
                        .replace(",", ".")
                    )

                try:
                    numero = Decimal(texto)
                except InvalidOperation:
                    raise ValueError(
                        f"Renda invalida: {codigo}={bruto!r}"
                    )

                if (
                    not numero.is_finite()
                    or numero < 0
                ):
                    raise ValueError(
                        f"Renda incorreta: {codigo}={bruto!r}"
                    )

                valor = format(numero, ".2f")

        if valor is None:
            ausentes += 1
        else:
            disponiveis += 1

        if registro["tem_renda"] is False:
            if valor is not None:
                raise ValueError(
                    f"Flag tem_renda divergente: {codigo}"
                )

        dados.append((codigo, valor))

    if codigos != distritos_banco:
        raise ValueError(
            "Codigos do Parquet e banco divergentes."
        )

    quantidade_banco = int(consultar("""
        SELECT COUNT(*)
        FROM core.renda_distritos_ibge
    """))

    print(f"[ORIGEM] {len(dados)} distritos")
    print(f"[RENDA DISPONIVEL] {disponiveis}")
    print(f"[RENDA AUSENTE] {ausentes}")
    print(f"[BANCO] {quantidade_banco} registros")
    print("[OK] Codigos correspondentes: 96/96")

    if quantidade_banco != 0:
        raise RuntimeError(
            "Tabela de renda ja possui registros. "
            "Carga repetida bloqueada."
        )

    if disponiveis == 0:
        raise ValueError(
            "Nenhum valor de renda disponivel."
        )

    print("[OK] Pronto para carregar.")

    return dados


def carregar_renda_distritos():
    import csv
    import io
    import subprocess

    dados = verificar_renda_distritos()

    buffer = io.StringIO(newline="")
    escritor = csv.writer(
        buffer,
        lineterminator="\n"
    )

    escritor.writerows(dados)

    sql = """
BEGIN;

LOCK TABLE core.renda_distritos_ibge
IN EXCLUSIVE MODE;

DO $pre$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM core.renda_distritos_ibge
    ) THEN
        RAISE EXCEPTION
            'Renda distrital ja carregada';
    END IF;
END;
$pre$;

CREATE TEMP TABLE apoket_renda_temp (
    cd_dist VARCHAR(9) PRIMARY KEY,
    renda NUMERIC(14,2)
        CHECK (renda IS NULL OR renda >= 0)
) ON COMMIT DROP;

COPY apoket_renda_temp (cd_dist, renda)
FROM STDIN WITH (FORMAT CSV, NULL '');
"""

    sql += buffer.getvalue()
    sql += "\\.\n"

    sql += """
DO $validacao$
BEGIN
    IF (
        SELECT COUNT(*)
        FROM apoket_renda_temp
    ) <> 96 THEN
        RAISE EXCEPTION
            'Quantidade de distritos divergente';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM core.distritos d
        LEFT JOIN apoket_renda_temp t
            ON t.cd_dist = d.cd_dist
        WHERE t.cd_dist IS NULL
    ) THEN
        RAISE EXCEPTION
            'Distritos ausentes no arquivo de renda';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM apoket_renda_temp t
        LEFT JOIN core.distritos d
            ON t.cd_dist = d.cd_dist
        WHERE d.cd_dist IS NULL
    ) THEN
        RAISE EXCEPTION
            'Distritos desconhecidos';
    END IF;
END;
$validacao$;

INSERT INTO core.renda_distritos_ibge (
    cd_dist,
    renda_media_responsavel,
    ano_referencia,
    variavel_origem
)
SELECT
    cd_dist,
    renda,
    2022,
    'V06004'
FROM apoket_renda_temp;

DO $final$
BEGIN
    IF (
        SELECT COUNT(*)
        FROM core.renda_distritos_ibge
    ) <> 96 THEN
        RAISE EXCEPTION
            'Carga de renda incompleta';
    END IF;
END;
$final$;

INSERT INTO meta.cargas_etl (
    fonte,
    tabela_destino,
    arquivo_origem,
    registros_esperados,
    registros_carregados,
    status,
    concluida_em,
    observacoes
)
VALUES (
    'ibge',
    'core.renda_distritos_ibge',
    'distritos_sp_integrado.parquet',
    96,
    96,
    'concluida',
    CURRENT_TIMESTAMP,
    'Censo 2022, V06004: rendimento nominal '
    'medio do responsavel com rendimento. '
    'Nao representa renda per capita.'
);

COMMIT;

SELECT
    COUNT(*) AS distritos,
    COUNT(renda_media_responsavel)
        AS com_renda
FROM core.renda_distritos_ibge;
"""

    resultado = subprocess.run(
        DOCKER,
        input=sql,
        capture_output=True,
        text=True,
        encoding="utf-8"
    )

    print("\n[POSTGRESQL]")
    print(resultado.stdout)

    if resultado.stderr:
        print(resultado.stderr)

    if resultado.returncode != 0:
        raise RuntimeError(
            "Carga de renda falhou. "
            "A transacao nao foi confirmada."
        )

    total = int(consultar("""
        SELECT COUNT(*)
        FROM core.renda_distritos_ibge
    """))

    if total != 96:
        raise RuntimeError(
            "Contagem apos a carga divergente."
        )

    print("\n[OK] Renda distrital carregada.")
    print(f"Distritos: {total}")
    print("Origem: V06004 - IBGE Censo 2022")


# --------------------------------------------------
# CLI
# --------------------------------------------------

def executar():
    parser = argparse.ArgumentParser(
        description=(
            "Carregador unificado de dados "
            "do Apoket para PostgreSQL"
        )
    )

    parser.add_argument(
        "--alvo",
        choices=[
            *CONFIG,
            "geometria_distritos",
            "geometria_setores",
            "overture",
            "demografia_setores",
            "renda_distritos"
        ],
        required=True,
        help="Base que será processada",
    )

    modo = parser.add_mutually_exclusive_group(
        required=True
    )

    modo.add_argument(
        "--verificar",
        action="store_true",
        help="Confere origem e banco sem inserir dados",
    )

    modo.add_argument(
        "--carregar",
        action="store_true",
        help="Carrega os dados no PostgreSQL",
    )

    args = parser.parse_args()

    if args.alvo == "geometria_distritos":
        if args.verificar:
            verificar_geometria_distritos()
        else:
            carregar_geometria_distritos()

    elif args.alvo == "geometria_setores":
        if args.verificar:
            verificar_geometria_setores()
        else:
            carregar_geometria_setores()

    elif args.alvo == "overture":
        if args.verificar:
            verificar_overture()
        else:
            carregar_overture()

    elif args.alvo == "demografia_setores":
        if args.verificar:
            verificar_demografia_setores()
        else:
            carregar_demografia_setores()

    elif args.alvo == "renda_distritos":
        if args.verificar:
            verificar_renda_distritos()
        else:
            carregar_renda_distritos()

    elif args.verificar:
        verificar(args.alvo)

    elif args.carregar:
        carregar(args.alvo)


if __name__ == "__main__":
    executar()
