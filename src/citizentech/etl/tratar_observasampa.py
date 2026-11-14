
"""
APOKET | ETAPA 3.4 - TRATAMENTO OBSERVASAMPA

Entradas:
  data/processed/observasampa/*_distritos.jsonl

Saídas:
  data/processed/observasampa/tratados/
    observasampa_indicadores_sp.parquet
    observasampa_variaveis_sp.parquet

Relatórios:
  data/exports/tratamento/observasampa/

Regras:
- Não altera arquivos de entrada.
- Não elimina observações históricas.
- Relaciona os 96 distritos ao IBGE.
- Preserva o JSON completo de cada registro.
- Não interpreta valores sem conferir seu significado.
"""

import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]

ENTRADA = ROOT / "data/processed/observasampa"

IBGE = (
    ROOT
    / "data/processed/ibge/tratados"
    / "distritos_sp_integrado.parquet"
)

SAIDA = ENTRADA / "tratados"

RELATORIOS = (
    ROOT / "data/exports/tratamento/observasampa"
)

ARQUIVOS = {
    "indicadores": (
        "ObservaSampaDadosAbertos"
        "IndicadoresJSON_distritos.jsonl"
    ),
    "variaveis": (
        "ObservaSampaDadosAbertos"
        "VariaveisJSON_distritos.jsonl"
    ),
}

ESPERADOS = {
    "indicadores": 134567,
    "variaveis": 161381,
}

TAMANHO_LOTE = 10000

# Campos possíveis de valores.
# Não presumimos que o nome seja igual nas duas fontes.
CANDIDATOS_VALOR = {
    "valor",
    "valorindicador",
    "valorvariavel",
    "valor_indicador",
    "valor_variavel",
    "vl_indicador",
    "vl_variavel",
}

ESQUEMA = pa.schema([
    ("fonte", pa.string()),
    ("registro_origem", pa.int64()),
    ("cd_dist", pa.string()),
    ("nm_dist", pa.string()),
    ("regiao_original", pa.string()),
    ("periodo", pa.string()),
    ("codigo_indicador", pa.string()),
    ("nome_indicador", pa.string()),
    ("nome_variavel", pa.string()),
    ("campo_valor_original", pa.string()),
    ("valor_original", pa.string()),
    ("registro_json", pa.string()),
    ("resultado_indicador_bruto", pa.string()),
    ("resultado_indicador_str_bruto", pa.string()),
])


def normalizar_nome(valor):
    texto = str(valor or "").strip()

    texto = re.sub(
        r"\s*\(\s*distrito\s*\)\s*$",
        "",
        texto,
        flags=re.IGNORECASE,
    )

    texto = unicodedata.normalize("NFKD", texto)

    texto = "".join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )

    return " ".join(texto.upper().split())


def texto(valor):
    if valor is None:
        return None

    resultado = str(valor).strip()

    return resultado if resultado else None


def obter_valor(registro):
    # Prioriza o resultado numérico e utiliza
    # o textual somente quando necessário.
    for campo in (
        "ResultadoIndicador",
        "ResultadoIndicadorStr",
    ):
        valor = registro.get(campo)

        if valor is None:
            continue

        if isinstance(valor, str):
            valor = valor.strip()
            if not valor:
                continue

        if isinstance(valor, (dict, list)):
            valor = json.dumps(
                valor,
                ensure_ascii=False
            )
        else:
            valor = str(valor)

        return campo, valor

    return None, None


def carregar_distritos():
    df = pd.read_parquet(
        IBGE,
        columns=["CD_DIST", "NM_DIST"]
    )

    if len(df) != 96:
        raise ValueError(
            f"Esperados 96 distritos: {len(df)}"
        )

    mapa = {}

    for codigo, nome in df.itertuples(
        index=False, name=None
    ):
        normalizado = normalizar_nome(nome)

        if normalizado in mapa:
            raise ValueError(
                f"Nome distrital duplicado: {nome}"
            )

        mapa[normalizado] = (
            str(codigo),
            str(nome)
        )

    return mapa


def escrever_lote(escritor, lote):
    if not lote:
        return

    tabela = pa.Table.from_pylist(
        lote,
        schema=ESQUEMA
    )

    escritor.write_table(tabela)


def processar_fonte(fonte, nome, mapa):
    origem = ENTRADA / nome

    if not origem.is_file():
        raise FileNotFoundError(origem)

    destino = (
        SAIDA
        / f"observasampa_{fonte}_sp.parquet"
    )

    temporario = destino.with_name(
        destino.name + ".partial"
    )

    if destino.exists() or temporario.exists():
        raise FileExistsError(
            f"Saída existente: {destino} "
            "ou arquivo parcial."
        )

    print(f"\n[LENDO] {nome}")

    total = 0
    regioes = set()
    periodos = set()

    campos = Counter()
    campos_valor = Counter()

    periodos_ausentes = 0

    lote = []

    with origem.open(
        "r", encoding="utf-8"
    ) as arquivo:

        with pq.ParquetWriter(
            str(temporario),
            ESQUEMA,
            compression="zstd"
        ) as escritor:

            for numero, linha in enumerate(
                arquivo, start=1
            ):
                if not linha.strip():
                    raise ValueError(
                        f"Linha vazia: {numero}"
                    )

                registro = json.loads(linha)

                if not isinstance(registro, dict):
                    raise ValueError(
                        f"Registro não é objeto: {numero}"
                    )

                regiao = texto(
                    registro.get("Regiao")
                )

                if not regiao:
                    raise ValueError(
                        f"Região ausente: {numero}"
                    )

                normalizado = normalizar_nome(
                    regiao
                )

                if normalizado not in mapa:
                    raise ValueError(
                        f"Distrito não reconhecido: "
                        f"{regiao!r}"
                    )

                codigo, nome_ibge = mapa[
                    normalizado
                ]

                periodo = texto(
                    registro.get("Periodo")
                )

                if periodo is None:
                    periodos_ausentes += 1

                valor_campo, valor = obter_valor(
                    registro
                )

                if valor_campo:
                    campos_valor[valor_campo] += 1

                campos.update(registro.keys())

                total += 1
                regioes.add(codigo)

                if periodo:
                    periodos.add(periodo)

                lote.append({
                    "fonte": fonte,
                    "registro_origem": numero,
                    "cd_dist": codigo,
                    "nm_dist": nome_ibge,
                    "regiao_original": regiao,
                    "periodo": periodo,
                    "codigo_indicador": texto(
                        registro.get("cd_indicador")
                    ),
                    "nome_indicador": texto(
                        registro.get("NomeIndicador")
                    ),
                    "nome_variavel": texto(
                        registro.get("NomeVariavel")
                    ),
                    "campo_valor_original": valor_campo,
                    "valor_original": valor,
                    "registro_json": linha.rstrip("\r\n"),
                    "resultado_indicador_bruto": texto(
                        registro.get("ResultadoIndicador")
                    ),
                    "resultado_indicador_str_bruto": texto(
                        registro.get("ResultadoIndicadorStr")
                    ),
                })

                if len(lote) >= TAMANHO_LOTE:
                    escrever_lote(escritor, lote)
                    lote.clear()

            escrever_lote(escritor, lote)

    if total != ESPERADOS[fonte]:
        raise ValueError(
            f"{fonte}: esperado "
            f"{ESPERADOS[fonte]:,}, "
            f"encontrado {total:,}"
        )

    if regioes != {
        codigo for codigo, _ in mapa.values()
    }:
        raise ValueError(
            f"{fonte}: cobertura distrital divergente."
        )

    verificado = pq.ParquetFile(
        temporario
    ).metadata.num_rows

    if verificado != total:
        raise RuntimeError(
            "Parquet com quantidade divergente."
        )

    temporario.rename(destino)

    print(
        f"[OK] {total:,} registros | "
        f"{len(regioes)} distritos | "
        f"{len(periodos)} períodos"
    )

    return {
        "fonte": fonte,
        "registros": total,
        "distritos": len(regioes),
        "periodos": len(periodos),
        "periodos_ausentes": periodos_ausentes,
        "arquivo_saida": destino.name,
    }, campos, campos_valor


def salvar_csv(nome, registros, colunas):
    with (
        RELATORIOS / nome
    ).open(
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
        escritor.writerows(registros)


def executar():
    print("=" * 60)
    print("APOKET - TRATAMENTO OBSERVASAMPA")
    print("=" * 60)

    SAIDA.mkdir(
        parents=True, exist_ok=True
    )

    RELATORIOS.mkdir(
        parents=True, exist_ok=True
    )

    mapa = carregar_distritos()

    resumos = []
    detalhes = []

    for fonte, arquivo in ARQUIVOS.items():
        resumo, campos, valores = processar_fonte(
            fonte, arquivo, mapa
        )

        resumos.append(resumo)

        for nome_campo, quantidade in sorted(
            campos.items()
        ):
            detalhes.append({
                "fonte": fonte,
                "campo": nome_campo,
                "registros_com_campo": quantidade,
                "detectado_como_valor": (
                    valores.get(nome_campo, 0)
                ),
            })

    if sum(
        item["registros"]
        for item in resumos
    ) != 295948:
        raise ValueError(
            "Total integrado do ObservaSampa divergente."
        )

    salvar_csv(
        "resumo_observasampa.csv",
        resumos,
        [
            "fonte", "registros", "distritos",
            "periodos", "periodos_ausentes",
            "arquivo_saida",
        ]
    )

    salvar_csv(
        "campos_observasampa.csv",
        detalhes,
        [
            "fonte", "campo",
            "registros_com_campo",
            "detectado_como_valor",
        ]
    )

    print("\n" + "=" * 60)
    print("TRATAMENTO CONCLUÍDO")
    print("=" * 60)

    print("Total: 295.948 registros")
    print(f"Dados: {SAIDA}")
    print(f"Relatórios: {RELATORIOS}")


if __name__ == "__main__":
    executar()
