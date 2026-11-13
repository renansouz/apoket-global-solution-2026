
"""
APOKET | TRATAMENTO DA RECEITA FEDERAL

Entrada:
    data/processed/receita_federal/*_sp.parquet

Saída:
    data/processed/receita_federal/tratados/

Relatório:
    data/exports/tratamento/receita_federal.csv

Não relê os arquivos nacionais .ESTABELE.
Não modifica os Parquets de entrada.
Não remove registros.
"""

import argparse
import csv
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]

ENTRADA = ROOT / "data/processed/receita_federal"
SAIDA = ENTRADA / "tratados"
RELATORIOS = ROOT / "data/exports/tratamento"

TAMANHO_LOTE = 50_000
TOTAL_ESPERADO = 2_760_370

OBRIGATORIAS = [
    "cnpj_basico",
    "cnpj_ordem",
    "cnpj_dv",
    "cnae_fiscal_principal",
    "situacao_cadastral",
    "data_inicio_atividade",
    "bairro",
    "cep",
    "uf",
    "municipio",
]


def preparar_lote(df):
    """Adiciona campos normalizados sem remover originais."""

    df = df.copy()

    for coluna in OBRIGATORIAS:
        if coluna not in df.columns:
            raise ValueError(
                f"Coluna obrigatória ausente: {coluna}"
            )

    def coluna_texto(nome):
        return (
            df[nome]
            .astype("string")
            .fillna("")
            .str.strip()
        )

    # 1. Construir CNPJ completo.
    df["cnpj"] = (
        coluna_texto("cnpj_basico")
        + coluna_texto("cnpj_ordem")
        + coluna_texto("cnpj_dv")
    ).str.upper()

    # Apenas validação do formato.
    # Não verifica os dígitos verificadores.
    cnpj_ok = df["cnpj"].str.fullmatch(
        r"[A-Z0-9]{12}[0-9]{2}",
        na=False
    ).fillna(False)

    df["cnpj_formato_valido"] = cnpj_ok.astype(bool)

    # 2. CNAE principal.
    cnae = coluna_texto("cnae_fiscal_principal")

    cnae_ok = cnae.str.fullmatch(
        r"[0-9]{7}",
        na=False
    ).fillna(False)

    df["cnae_valido"] = cnae_ok.astype(bool)

    df["cnae_principal"] = cnae.where(
        cnae_ok, pd.NA
    )

    # 3. CEP.
    cep = (
        coluna_texto("cep")
        .str.replace(r"\D", "", regex=True)
    )

    cep_ok = (
        cep.str.fullmatch(r"[0-9]{8}", na=False)
        & cep.ne("00000000")
    ).fillna(False)

    df["cep_valido"] = cep_ok.astype(bool)

    df["cep_normalizado"] = cep.where(
        cep_ok, pd.NA
    )

    # 4. Bairro.
    bairro = (
        coluna_texto("bairro")
        .str.normalize("NFKD")
        .str.encode("ascii", "ignore")
        .str.decode("ascii")
        .str.upper()
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    df["bairro_normalizado"] = bairro.mask(
        bairro.eq(""), pd.NA
    )

    # 5. Data de início da atividade.
    data_original = coluna_texto(
        "data_inicio_atividade"
    )

    datas = pd.to_datetime(
        data_original,
        format="%Y%m%d",
        errors="coerce"
    )

    df["inicio_iso"] = (
        datas.dt.strftime("%Y-%m-%d")
        .astype("string")
    )

    # 6. Conferir o filtro já realizado.
    filtro = (
        coluna_texto("uf").str.upper().eq("SP")
        & coluna_texto("municipio").eq("7107")
        & coluna_texto("situacao_cadastral").eq("02")
    )

    if not filtro.all():
        raise ValueError(
            "O lote contém estabelecimentos fora "
            "do recorte selecionado."
        )

    estatisticas = {
        "registros": len(df),
        "cnpj_formato_invalido": int((~cnpj_ok).sum()),
        "cnae_formato_invalido": int((~cnae_ok).sum()),
        "cep_invalido": int((~cep_ok).sum()),
        "bairro_ausente": int(
            df["bairro_normalizado"].isna().sum()
        ),
        "data_inicio_invalida": int(
            (data_original.ne("") & datas.isna()).sum()
        ),
    }

    return df, estatisticas


def processar_arquivo(caminho, retomar=False):
    destino = SAIDA / caminho.name
    temporario = SAIDA / (
        caminho.name + ".partial"
    )

    origem = pq.ParquetFile(caminho)
    quantidade_origem = origem.metadata.num_rows

    if destino.exists():
        if not retomar:
            raise FileExistsError(
                f"Saída já existe: {destino}"
            )

        existente = pq.ParquetFile(destino)

        if existente.metadata.num_rows != quantidade_origem:
            raise ValueError(
                f"Contagem divergente em {destino.name}"
            )

        if "cnpj" not in existente.schema_arrow.names:
            raise ValueError(
                f"Saída sem CNPJ: {destino.name}"
            )

        print(
            f"[REUTILIZADO] {destino.name}: "
            f"{quantidade_origem:,} registros"
        )

        return {
            "arquivo": caminho.name,
            "registros": quantidade_origem,
            "situacao": "REUTILIZADO",
        }

    if temporario.exists():
        raise FileExistsError(
            f"Execução anterior incompleta: {temporario}"
        )

    acumulado = {
        "registros": 0,
        "cnpj_formato_invalido": 0,
        "cnae_formato_invalido": 0,
        "cep_invalido": 0,
        "bairro_ausente": 0,
        "data_inicio_invalida": 0,
    }

    escritor = None

    try:
        for lote in origem.iter_batches(
            batch_size=TAMANHO_LOTE
        ):
            df = lote.to_pandas()

            tratado, estatisticas = preparar_lote(df)

            for chave, valor in estatisticas.items():
                acumulado[chave] += valor

            if escritor is None:
                tabela = pa.Table.from_pandas(
                    tratado,
                    preserve_index=False
                )

                escritor = pq.ParquetWriter(
                    str(temporario),
                    tabela.schema,
                    compression="zstd"
                )

            else:
                tabela = pa.Table.from_pandas(
                    tratado,
                    schema=escritor.schema,
                    preserve_index=False
                )

            escritor.write_table(tabela)

    finally:
        if escritor is not None:
            escritor.close()

    if acumulado["registros"] != quantidade_origem:
        raise ValueError(
            f"Quantidade divergente em {caminho.name}"
        )

    if acumulado["cnpj_formato_invalido"]:
        raise ValueError(
            f"{caminho.name}: existem CNPJs "
            "com formato inválido. "
            "Arquivo parcial preservado."
        )

    verificado = pq.ParquetFile(temporario)

    if verificado.metadata.num_rows != quantidade_origem:
        raise ValueError(
            "Contagem inválida no Parquet tratado."
        )

    temporario.rename(destino)

    return {
        "arquivo": caminho.name,
        "situacao": "OK",
        **acumulado,
    }


def executar():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--retomar",
        action="store_true"
    )

    args = parser.parse_args()

    arquivos = sorted(
        ENTRADA.glob("*_sp.parquet")
    )

    if len(arquivos) != 10:
        raise ValueError(
            f"Esperados 10 Parquets da Receita, "
            f"encontrados {len(arquivos)}"
        )

    total_origem = sum(
        pq.ParquetFile(p).metadata.num_rows
        for p in arquivos
    )

    if total_origem != TOTAL_ESPERADO:
        raise ValueError(
            f"Total de origem divergente: "
            f"{total_origem:,}"
        )

    SAIDA.mkdir(parents=True, exist_ok=True)
    RELATORIOS.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("APOKET - TRATAMENTO DA RECEITA FEDERAL")
    print("=" * 60)

    resultados = []

    for indice, arquivo in enumerate(
        arquivos, start=1
    ):
        print(
            f"\n[{indice}/10] {arquivo.name}",
            flush=True
        )

        resultado = processar_arquivo(
            arquivo,
            retomar=args.retomar
        )

        resultados.append(resultado)

        print(
            f"[{resultado['situacao']}] "
            f"{resultado['registros']:,} registros",
            flush=True
        )

    total_saida = sum(
        pq.ParquetFile(
            SAIDA / arquivo.name
        ).metadata.num_rows
        for arquivo in arquivos
    )

    if total_saida != TOTAL_ESPERADO:
        raise RuntimeError(
            "Total final divergente."
        )

    relatorio = (
        RELATORIOS / "receita_federal.csv"
    )

    colunas = [
        "arquivo",
        "situacao",
        "registros",
        "cnpj_formato_invalido",
        "cnae_formato_invalido",
        "cep_invalido",
        "bairro_ausente",
        "data_inicio_invalida",
    ]

    with relatorio.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as arquivo:
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=colunas,
            delimiter=";"
        )

        escritor.writeheader()
        escritor.writerows(resultados)

    print("\n" + "=" * 60)
    print("TRATAMENTO CONCLUÍDO")
    print("=" * 60)

    print(f"Arquivos: {len(arquivos)}")
    print(f"Registros tratados: {total_saida:,}")
    print(f"Relatório: {relatorio}")


if __name__ == "__main__":
    executar()
