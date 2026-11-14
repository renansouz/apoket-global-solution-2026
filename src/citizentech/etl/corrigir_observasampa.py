
"""
APOKET | CORREÇÃO DOS VALORES DO OBSERVASAMPA

Recupera os campos:
- ResultadoIndicador
- ResultadoIndicadorStr

Usa os Parquets tratados existentes.
Não relê as bases nacionais.
Não modifica os JSONL filtrados.

Substitui cada Parquet tratado somente após
a validação da nova versão.
"""

import json
import os
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]

PASTA = (
    ROOT / "data/processed/observasampa/tratados"
)

ARQUIVOS = {
    "indicadores": 134567,
    "variaveis": 161381,
}

TAMANHO_LOTE = 10000

NOVAS_COLUNAS = {
    "resultado_indicador_bruto",
    "resultado_indicador_str_bruto",
}


def como_texto(valor):
    """
    Preserva o conteúdo sem interpretá-lo
    como medida, moeda ou percentual.
    """
    if valor is None:
        return None

    if isinstance(valor, (dict, list)):
        return json.dumps(
            valor,
            ensure_ascii=False,
            default=str
        )

    return str(valor)


def preenchido(valor):
    if valor is None:
        return False

    if isinstance(valor, str):
        return bool(valor.strip())

    # O número zero é um valor válido.
    return True


def processar(nome, esperado):
    caminho = (
        PASTA /
        f"observasampa_{nome}_sp.parquet"
    )

    if not caminho.is_file():
        raise FileNotFoundError(caminho)

    origem = pq.ParquetFile(caminho)

    if origem.metadata.num_rows != esperado:
        raise ValueError(
            f"{nome}: contagem original divergente."
        )

    if NOVAS_COLUNAS.issubset(
        origem.schema_arrow.names
    ):
        print(
            f"[REUTILIZADO] {nome}: "
            "campos já recuperados."
        )
        return

    if "registro_json" not in origem.schema_arrow.names:
        raise ValueError(
            "Coluna registro_json ausente."
        )

    temporario = Path(
        str(caminho) + ".partial"
    )

    if temporario.exists():
        raise FileExistsError(
            f"Arquivo parcial existente: {temporario}. "
            "Verifique antes de repetir."
        )

    total = 0
    com_primario = 0
    com_texto = 0
    com_valor = 0
    sem_valor = 0

    escritor = None

    try:
        for lote in origem.iter_batches(
            batch_size=TAMANHO_LOTE
        ):
            df = lote.to_pandas()

            valores_primarios = []
            valores_textuais = []
            campos_escolhidos = []
            valores_escolhidos = []

            for conteudo in df["registro_json"]:
                registro = json.loads(
                    conteudo,
                    parse_float=Decimal
                )

                if not isinstance(registro, dict):
                    raise ValueError(
                        "Registro JSON não é objeto."
                    )

                if (
                    "ResultadoIndicador" not in registro
                    or "ResultadoIndicadorStr" not in registro
                ):
                    raise ValueError(
                        "Campos do resultado ausentes "
                        "no registro original."
                    )

                primario = registro[
                    "ResultadoIndicador"
                ]

                textual = registro[
                    "ResultadoIndicadorStr"
                ]

                valores_primarios.append(
                    como_texto(primario)
                )

                valores_textuais.append(
                    como_texto(textual)
                )

                if preenchido(primario):
                    campo = "ResultadoIndicador"
                    valor = primario
                    com_valor += 1

                elif preenchido(textual):
                    campo = "ResultadoIndicadorStr"
                    valor = textual
                    com_valor += 1

                else:
                    campo = None
                    valor = None
                    sem_valor += 1

                campos_escolhidos.append(campo)
                valores_escolhidos.append(
                    como_texto(valor)
                )

                com_primario += int(
                    preenchido(primario)
                )

                com_texto += int(
                    preenchido(textual)
                )

                total += 1

            df["resultado_indicador_bruto"] = (
                pd.array(
                    valores_primarios,
                    dtype="string"
                )
            )

            df["resultado_indicador_str_bruto"] = (
                pd.array(
                    valores_textuais,
                    dtype="string"
                )
            )

            # Corrige as duas colunas antigas.
            df["campo_valor_original"] = pd.array(
                campos_escolhidos,
                dtype="string"
            )

            df["valor_original"] = pd.array(
                valores_escolhidos,
                dtype="string"
            )

            if escritor is None:
                tabela = pa.Table.from_pandas(
                    df,
                    preserve_index=False
                )

                escritor = pq.ParquetWriter(
                    str(temporario),
                    tabela.schema,
                    compression="zstd"
                )

            else:
                tabela = pa.Table.from_pandas(
                    df,
                    schema=escritor.schema,
                    preserve_index=False
                )

            escritor.write_table(tabela)

    finally:
        if escritor is not None:
            escritor.close()

    if total != esperado:
        raise ValueError(
            f"{nome}: esperados {esperado:,}, "
            f"encontrados {total:,}."
        )

    verificado = pq.ParquetFile(temporario)

    if verificado.metadata.num_rows != esperado:
        raise RuntimeError(
            "A nova versão possui contagem incorreta."
        )

    if not NOVAS_COLUNAS.issubset(
        verificado.schema_arrow.names
    ):
        raise RuntimeError(
            "A nova versão não contém "
            "os campos recuperados."
        )

    # A troca ocorre somente após as validações.
    # O JSONL filtrado permanece como fonte
    # independente para recuperação.
    os.replace(temporario, caminho)

    print(f"\n[OK] {nome}")
    print(f"  Registros: {total:,}")
    print(f"  ResultadoIndicador preenchido: {com_primario:,}")
    print(f"  ResultadoIndicadorStr preenchido: {com_texto:,}")
    print(f"  Com pelo menos um valor: {com_valor:,}")
    print(f"  Sem valor nos dois campos: {sem_valor:,}")


def executar():
    print("=" * 60)
    print("APOKET - CORREÇÃO OBSERVASAMPA")
    print("=" * 60)

    for nome, esperado in ARQUIVOS.items():
        print(f"\n[PROCESSANDO] {nome}")
        processar(nome, esperado)

    print("\n" + "=" * 60)
    print("CORREÇÃO CONCLUÍDA")
    print("=" * 60)


if __name__ == "__main__":
    executar()
