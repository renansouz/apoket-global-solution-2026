
"""
APOKET | LIMPEZA E FILTRAGEM INTEGRAL

Processa uma fonte por execução.

Ordem por lote:
1. Ler arquivo original.
2. Aplicar limpeza.
3. Filtrar município de São Paulo.
4. Gravar os registros selecionados.
5. Conferir contagens com a auditoria.

Não altera data/raw.
Não cria data/interim.
Não altera o PostgreSQL.
Não exclui registros duplicados nesta etapa.
"""

import argparse
import csv
from pathlib import Path

import ijson
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import simplejson
from auditoria_completa import COLUNAS_RECEITA, FONTES, RAW, ROOT, codificacao
from limpar_bases import limpar_lote_csv, limpar_registro_json

PROCESSED = ROOT / "data" / "processed"
RELATORIOS = ROOT / "data" / "exports" / "limpeza"

TAMANHO_LOTE = 50_000

CODIGO_MUNICIPIO_IBGE = "3550308"
CODIGO_MUNICIPIO_RECEITA = "7107"


# ====================================================
# 1. CONFERÊNCIA COM A AUDITORIA
# ====================================================

def ler_relatorio(nome):
    caminho = (
        ROOT / "data" / "exports" /
        "auditoria" / nome
    )

    if not caminho.is_file():
        raise FileNotFoundError(
            f"Relatório de auditoria ausente: {caminho}"
        )

    with caminho.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as arquivo:
        return list(csv.DictReader(
            arquivo,
            delimiter=";"
        ))


def carregar_referencias():
    inventario = ler_relatorio(
        "inventario_arquivos.csv"
    )

    territorial = ler_relatorio(
        "diagnostico_territorial.csv"
    )

    referencias = {}

    for item in inventario:
        chave = (
            item["fonte"],
            item["arquivo"]
        )

        referencias[chave] = {
            "total": int(item["registros"]),
            "situacao": item["situacao"],
        }

    for item in territorial:
        chave = (
            item["fonte"],
            item["arquivo"]
        )

        if chave not in referencias:
            raise ValueError(
                f"Arquivo sem inventário: {chave}"
            )

        campo = (
            "receita_sp_ativos"
            if item["fonte"] == "receita_federal"
            else "registros_sp"
        )

        referencias[chave]["selecionados"] = (
            int(item[campo])
        )

    return referencias


# ====================================================
# 2. FILTROS TERRITORIAIS
# ====================================================


def filtrar_lote(df, fonte):
    """
    Filtra São Paulo depois da limpeza.

    Reconhece colunas territoriais mesmo
    quando possuem maiúsculas/minúsculas
    diferentes.
    """

    if fonte == "ibge":

        # Mapeia os nomes das colunas ignorando
        # diferenças entre maiúsculas/minúsculas.
        nomes = {
            str(coluna).strip().upper(): coluna
            for coluna in df.columns
        }

        candidatos = [
            "CD_MUN",
            "CD_DIST",
            "CD_SETOR",
            "SETOR",
        ]

        coluna = None

        for candidato in candidatos:
            if candidato in nomes:
                coluna = nomes[candidato]
                break

        if coluna is None:
            raise ValueError(
                "Coluna territorial IBGE ausente. "
                f"Colunas disponíveis: {list(df.columns)}"
            )

        mascara = (
            df[coluna]
            .astype("string")
            .str.strip()
            .str.startswith(
                CODIGO_MUNICIPIO_IBGE,
                na=False
            )
        )

    elif fonte == "ipvs":

        if "cod_distr" not in df.columns:
            raise ValueError(
                "IPVS sem coluna cod_distr."
            )

        mascara = (
            df["cod_distr"]
            .str.fullmatch(
                r"3550308[0-9]{2}",
                na=False
            )
        )

    elif fonte == "receita_federal":

        necessarias = {
            "uf",
            "municipio",
            "situacao_cadastral"
        }

        if not necessarias.issubset(df.columns):
            raise ValueError(
                "Receita sem colunas obrigatórias."
            )

        mascara = (
            df["uf"].str.upper().eq("SP")
            & df["municipio"].eq(
                CODIGO_MUNICIPIO_RECEITA
            )
            & df["situacao_cadastral"].eq("02")
        )

    else:
        raise ValueError(
            f"Fonte não suportada: {fonte}"
        )

    return df.loc[
        mascara.fillna(False)
    ].copy()


# ====================================================
# 3. PROCESSAMENTO CSV / .ESTABELE
# ====================================================

def processar_tabela(fonte, nome, referencia):
    origem = RAW / fonte / nome

    destino_pasta = PROCESSED / fonte
    destino_pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    destino = (
        destino_pasta /
        f"{Path(nome).stem}_sp.parquet"
    )

    temporario = Path(
        str(destino) + ".partial"
    )

    # Nunca sobrescrever uma execução anterior
    # sem uma revisão explícita.
    if destino.exists() or temporario.exists():
        raise FileExistsError(
            f"Saída existente: {destino} "
            "ou arquivo temporário. "
            "Verifique antes de repetir."
        )

    argumentos = {
        "sep": ";",
        "dtype": "string",
        "encoding": codificacao(origem, fonte),
        "keep_default_na": False,
        "chunksize": TAMANHO_LOTE,
        "on_bad_lines": "error",
    }

    # A Receita usa .ESTABELE sem cabeçalho.
    if fonte == "receita_federal":
        argumentos.update({
            "header": None,
            "names": COLUNAS_RECEITA,
        })

    lidos = 0
    selecionados = 0
    escritor = None

    try:
        for lote in pd.read_csv(
            origem,
            **argumentos
        ):
            lidos += len(lote)

            # A limpeza acontece antes do filtro.
            limpo = limpar_lote_csv(
                lote, fonte
            )

            filtrado = filtrar_lote(
                limpo, fonte
            )

            selecionados += len(filtrado)

            if not filtrado.empty:
                if escritor is None:
                    tabela = pa.Table.from_pandas(
                        filtrado,
                        preserve_index=False
                    )

                    escritor = pq.ParquetWriter(
                        str(temporario),
                        tabela.schema,
                        compression="zstd"
                    )

                else:
                    tabela = pa.Table.from_pandas(
                        filtrado,
                        schema=escritor.schema,
                        preserve_index=False
                    )

                escritor.write_table(tabela)

            if (
                fonte == "receita_federal"
                and lidos % 1_000_000 == 0
            ):
                print(
                    f"  Lidos: {lidos:,} | "
                    f"Selecionados: {selecionados:,}",
                    flush=True
                )

    finally:
        if escritor is not None:
            escritor.close()

    if escritor is None:
        raise ValueError(
            f"Nenhum registro selecionado: {nome}"
        )

    conferir_quantidades(
        fonte, nome, referencia,
        lidos, selecionados
    )

    temporario.rename(destino)

    return {
        "fonte": fonte,
        "arquivo": nome,
        "registros_lidos": lidos,
        "registros_selecionados": selecionados,
        "arquivo_saida": str(
            destino.relative_to(ROOT)
        ),
        "situacao": "OK",
    }


# ====================================================
# 4. PROCESSAMENTO JSON OBSERVASAMPA
# ====================================================

def processar_json(nome, referencia):
    fonte = "observasampa"

    origem = RAW / fonte / nome

    pasta = PROCESSED / fonte
    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    destino = (
        pasta /
        f"{Path(nome).stem}_distritos.jsonl"
    )

    temporario = Path(
        str(destino) + ".partial"
    )

    if destino.exists() or temporario.exists():
        raise FileExistsError(
            f"Saída existente: {destino} "
            "ou arquivo temporário."
        )

    lidos = 0
    selecionados = 0

    with origem.open("rb") as entrada:
        with temporario.open(
            "w",
            encoding="utf-8"
        ) as saida:

            for registro in ijson.items(
                entrada, "item"
            ):
                lidos += 1

                # Limpeza primeiro.
                limpo = limpar_registro_json(
                    registro
                )

                regiao = str(
                    limpo.get("Regiao") or ""
                ).strip()

                # Filtragem depois.
                if not regiao.casefold().endswith(
                    "(distrito)"
                ):
                    continue

                selecionados += 1

                # simplejson preserva Decimal
                # como número, sem transformá-lo
                # em texto ou float.
                linha = simplejson.dumps(
                    limpo,
                    ensure_ascii=False,
                    use_decimal=True
                )

                saida.write(linha + "\n")

    conferir_quantidades(
        fonte, nome, referencia,
        lidos, selecionados
    )

    temporario.rename(destino)

    return {
        "fonte": fonte,
        "arquivo": nome,
        "registros_lidos": lidos,
        "registros_selecionados": selecionados,
        "arquivo_saida": str(
            destino.relative_to(ROOT)
        ),
        "situacao": "OK",
    }


# ====================================================
# 5. VALIDAÇÃO DE QUANTIDADES
# ====================================================

def conferir_quantidades(
    fonte, nome, referencias,
    lidos, selecionados
):
    chave = (fonte, nome)

    if chave not in referencias:
        raise ValueError(
            f"Arquivo não auditado: {nome}"
        )

    esperado = referencias[chave]

    if esperado["situacao"] != "OK":
        raise ValueError(
            f"Auditoria não aprovada: {nome}"
        )

    if lidos != esperado["total"]:
        raise ValueError(
            f"{nome}: total divergente. "
            f"Lidos={lidos:,}; "
            f"Auditoria={esperado['total']:,}"
        )

    if selecionados != esperado["selecionados"]:
        raise ValueError(
            f"{nome}: filtro divergente. "
            f"Selecionados={selecionados:,}; "
            f"Auditoria={esperado['selecionados']:,}"
        )


# ====================================================
# 6. RELATÓRIO DE PROCESSAMENTO
# ====================================================

def salvar_relatorio(fonte, resultados):
    RELATORIOS.mkdir(
        parents=True,
        exist_ok=True
    )

    destino = (
        RELATORIOS /
        f"resultado_{fonte}.csv"
    )

    colunas = [
        "fonte",
        "arquivo",
        "registros_lidos",
        "registros_selecionados",
        "arquivo_saida",
        "situacao",
    ]

    with destino.open(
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

    return destino


# ====================================================
# 7. EXECUÇÃO
# ====================================================

def executar():
    parser = argparse.ArgumentParser(
        description=(
            "APOKET - limpeza e filtragem "
            "por fonte de dados"
        )
    )

    parser.add_argument(
        "--fonte",
        choices=list(FONTES),
        required=True
    )

    parser.add_argument(
        "--retomar",
        action="store_true",
        help=(
            "Reutiliza Parquets já concluídos, "
            "após conferir a quantidade de registros."
        )
    )

    args = parser.parse_args()
    fonte = args.fonte

    referencias = carregar_referencias()

    print("=" * 64)
    print("APOKET - LIMPEZA E FILTRAGEM")
    print("=" * 64)

    print(f"Fonte: {fonte}")
    print(f"Arquivos: {len(FONTES[fonte])}")

    resultados = []

    for indice, nome in enumerate(
        FONTES[fonte], start=1
    ):
        print(
            f"\n[{indice}/{len(FONTES[fonte])}] "
            f"{nome}",
            flush=True
        )

        origem = RAW / fonte / nome

        if not origem.is_file():
            raise FileNotFoundError(origem)

        # ------------------------------------------
        # RETOMADA SEGURA DE ARQUIVOS CONCLUÍDOS
        # ------------------------------------------

        if args.retomar and fonte != "observasampa":

            destino = (
                PROCESSED / fonte /
                f"{Path(nome).stem}_sp.parquet"
            )

            if destino.is_file():

                chave = (fonte, nome)

                esperado = referencias[chave]

                parquet = pq.ParquetFile(destino)

                encontrados = (
                    parquet.metadata.num_rows
                )

                previstos = esperado["selecionados"]

                if encontrados != previstos:
                    raise ValueError(
                        f"Arquivo existente com quantidade "
                        f"divergente: {destino.name}. "
                        f"Encontrados={encontrados}; "
                        f"Esperados={previstos}"
                    )

                resultado = {
                    "fonte": fonte,
                    "arquivo": nome,
                    "registros_lidos": esperado["total"],
                    "registros_selecionados": encontrados,
                    "arquivo_saida": str(
                        destino.relative_to(ROOT)
                    ),
                    "situacao": "REUTILIZADO",
                }

                resultados.append(resultado)

                print(
                    f"[REUTILIZADO] {destino.name} "
                    f"| {encontrados:,} registros"
                )

                continue

        if fonte == "observasampa":
            resultado = processar_json(
                nome, referencias
            )
        else:
            resultado = processar_tabela(
                fonte, nome, referencias
            )

        resultados.append(resultado)

        print(
            f"[OK] {resultado['registros_lidos']:,} "
            f"lidos | "
            f"{resultado['registros_selecionados']:,} "
            "selecionados"
        )

    relatorio = salvar_relatorio(
        fonte, resultados
    )

    print("\n" + "=" * 64)
    print("PROCESSAMENTO CONCLUÍDO")
    print("=" * 64)

    print(f"Fonte: {fonte}")
    print(
        "Total lido:",
        f"{sum(r['registros_lidos'] for r in resultados):,}"
    )

    print(
        "Total selecionado:",
        f"{sum(r['registros_selecionados'] for r in resultados):,}"
    )

    print(f"Relatório: {relatorio}")


if __name__ == "__main__":
    executar()
