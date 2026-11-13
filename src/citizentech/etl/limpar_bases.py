
"""
APOKET | ETAPA 2 - LIMPEZA DAS BASES

Define e testa regras de limpeza para:
- IBGE
- IPVS
- ObservaSampa
- Receita Federal (.ESTABELE)

Não modifica os originais.
Não realiza filtragem territorial.
Não recria cópias nacionais gigantes.

As funções serão reutilizadas na próxima etapa
para limpar cada lote ANTES de filtrá-lo.
"""

import csv
import json
import unicodedata
from itertools import islice

import ijson
import pandas as pd
from auditoria_completa import COLUNAS_RECEITA, FONTES, RAW, ROOT, codificacao

OUT = ROOT / "data" / "exports" / "limpeza"
AMOSTRA = 2000


# ====================================================
# 1. LIMPEZA DE TEXTOS
# ====================================================

def limpar_texto(valor):
    """
    Remove espaços externos e padroniza Unicode.

    Preserva acentos, zeros à esquerda e marcadores
    especiais como X, - e ...
    """

    if valor is None:
        return None

    valor = str(valor)

    valor = valor.replace("\u00a0", " ")

    valor = unicodedata.normalize("NFC", valor)

    valor = valor.strip()

    return valor if valor else None


# ====================================================
# 2. LIMPEZA DE CSVs E ARQUIVOS .ESTABELE
# ====================================================

def limpar_lote_csv(df, fonte):
    """
    Recebe um DataFrame e devolve uma versão limpa.

    Não elimina linhas, não remove duplicados
    e não converte variáveis censitárias em números.
    """

    limpo = df.copy()

    novas_colunas = [
        limpar_texto(coluna)
        for coluna in limpo.columns
    ]

    if any(coluna is None for coluna in novas_colunas):
        raise ValueError("Existe nome de coluna vazio.")

    if len(novas_colunas) != len(set(novas_colunas)):
        raise ValueError(
            "Colunas duplicadas após normalização."
        )

    limpo.columns = novas_colunas

    for coluna in limpo.columns:
        serie = limpo[coluna].astype("string")

        serie = (
            serie
            .str.replace("\u00a0", " ", regex=False)
            .str.normalize("NFC")
            .str.strip()
        )

        # Apenas campos cujo formato exige maiúsculas.
        if coluna in (
            "uf",
            "cnpj_basico",
            "cnpj_ordem",
            "cnpj_dv"
        ):
            serie = serie.str.upper()

        # Vazio não é zero.
        serie = serie.mask(serie.eq(""), pd.NA)

        limpo[coluna] = serie

    # O código do município, distrito, setor,
    # CEP, CNAE e CNPJ continua sendo TEXTO.

    if fonte == "receita_federal":
        if len(limpo.columns) != 30:
            raise ValueError(
                "Layout da Receita precisa ter 30 colunas."
            )

    if len(limpo) != len(df):
        raise RuntimeError(
            "A limpeza não pode alterar o número de linhas."
        )

    return limpo


# ====================================================
# 3. LIMPEZA DOS REGISTROS JSON
# ====================================================

def limpar_valor_json(valor):
    """
    Preserva números, booleanos e estruturas JSON.

    Limpa somente os valores textuais.
    """

    if isinstance(valor, str):
        return limpar_texto(valor)

    if isinstance(valor, list):
        return [
            limpar_valor_json(item)
            for item in valor
        ]

    if isinstance(valor, dict):
        resultado = {}

        for chave, conteudo in valor.items():
            nome = limpar_texto(chave)

            if nome is None:
                raise ValueError(
                    "JSON com nome de campo vazio."
                )

            if nome in resultado:
                raise ValueError(
                    f"Campo JSON duplicado: {nome}"
                )

            resultado[nome] = limpar_valor_json(
                conteudo
            )

        return resultado

    return valor


def limpar_registro_json(registro):
    if not isinstance(registro, dict):
        raise ValueError(
            "Esperado um objeto JSON."
        )

    return limpar_valor_json(registro)


# ====================================================
# 4. TESTAR REGRAS NAS FONTES CSV
# ====================================================

def testar_csv(caminho, fonte):
    argumentos = {
        "sep": ";",
        "encoding": codificacao(caminho, fonte),
        "dtype": "string",
        "keep_default_na": False,
        "nrows": AMOSTRA,
    }

    # Arquivos da Receita não possuem cabeçalho.
    if fonte == "receita_federal":
        argumentos["header"] = None
        argumentos["names"] = COLUNAS_RECEITA

    original = pd.read_csv(
        caminho, **argumentos
    )

    limpo = limpar_lote_csv(original, fonte)

    if len(original) != len(limpo):
        raise RuntimeError("Número de linhas alterado.")

    antes = original.copy()
    antes.columns = limpo.columns

    alteracoes = 0

    for coluna in limpo.columns:
        esquerda = (
            antes[coluna]
            .astype("string")
            .fillna("<AUSENTE>")
        )

        direita = (
            limpo[coluna]
            .astype("string")
            .fillna("<AUSENTE>")
        )

        alteracoes += int(
            esquerda.ne(direita).sum()
        )

    vazios = int(
        limpo.isna().sum().sum()
    )

    especiais = 0

    for coluna in limpo.columns:
        especiais += int(
            limpo[coluna]
            .isin(["X", "-", "..."])
            .sum()
        )

    return {
        "registros_testados": len(limpo),
        "colunas": len(limpo.columns),
        "valores_normalizados": alteracoes,
        "valores_ausentes": vazios,
        "marcadores_preservados": especiais,
    }


# ====================================================
# 5. TESTAR REGRAS NO OBSERVASAMPA
# ====================================================

def testar_json(caminho):
    registros = 0
    alterados = 0
    campos = set()

    with caminho.open("rb") as arquivo:
        for registro in islice(
            ijson.items(arquivo, "item"),
            AMOSTRA
        ):
            limpo = limpar_registro_json(
                registro
            )

            registros += 1
            campos.update(limpo.keys())

            # Comparação apenas para diagnóstico.
            antes = json.dumps(
                registro,
                ensure_ascii=False,
                sort_keys=True,
                default=str
            )

            depois = json.dumps(
                limpo,
                ensure_ascii=False,
                sort_keys=True,
                default=str
            )

            if antes != depois:
                alterados += 1

    return {
        "registros_testados": registros,
        "colunas": len(campos),
        "valores_normalizados": alterados,
        "valores_ausentes": "",
        "marcadores_preservados": "",
    }


# ====================================================
# 6. EXECUÇÃO DO TESTE
# ====================================================

def executar():
    print("=" * 60)
    print("APOKET - TESTE DAS REGRAS DE LIMPEZA")
    print("=" * 60)

    OUT.mkdir(parents=True, exist_ok=True)

    resultados = []
    erros = []

    for fonte, nomes in FONTES.items():
        print(f"\n[FONTE] {fonte.upper()}")

        for nome in nomes:
            caminho = RAW / fonte / nome

            print(f"  {nome}")

            try:
                if not caminho.is_file():
                    raise FileNotFoundError(caminho)

                if fonte == "observasampa":
                    info = testar_json(caminho)
                else:
                    info = testar_csv(caminho, fonte)

                resultados.append({
                    "fonte": fonte,
                    "arquivo": nome,
                    "situacao": "OK",
                    **info
                })

                print(
                    f"  [OK] {info['registros_testados']} "
                    "registros testados"
                )

            except Exception as erro:
                erros.append(
                    f"{fonte}/{nome}: "
                    f"{type(erro).__name__}: {erro}"
                )

                resultados.append({
                    "fonte": fonte,
                    "arquivo": nome,
                    "situacao": "ERRO",
                    "registros_testados": 0,
                    "colunas": 0,
                    "valores_normalizados": 0,
                    "valores_ausentes": 0,
                    "marcadores_preservados": 0,
                })

                print(f"  [ERRO] {erro}")

    destino = OUT / "teste_regras_limpeza.csv"

    with destino.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as arquivo:
        colunas = [
            "fonte",
            "arquivo",
            "situacao",
            "registros_testados",
            "colunas",
            "valores_normalizados",
            "valores_ausentes",
            "marcadores_preservados",
        ]

        escritor = csv.DictWriter(
            arquivo,
            fieldnames=colunas,
            delimiter=";"
        )

        escritor.writeheader()
        escritor.writerows(resultados)

    aprovados = sum(
        r["situacao"] == "OK"
        for r in resultados
    )

    print("\n" + "=" * 60)
    print("RESUMO DA VERIFICAÇÃO")
    print("=" * 60)

    print(
        f"Arquivos aprovados: "
        f"{aprovados}/{len(resultados)}"
    )

    print(f"Relatório: {destino}")

    if erros:
        for erro in erros:
            print(f"[ERRO] {erro}")

        raise SystemExit(1)

    if aprovados != 21:
        raise RuntimeError(
            "A verificação deve cobrir os 21 arquivos."
        )

    print("\nREGRAS DE LIMPEZA VALIDADAS NA AMOSTRA.")
    print(
        "A aplicação integral ocorrerá na etapa "
        "de processamento em lotes."
    )


if __name__ == "__main__":
    executar()
