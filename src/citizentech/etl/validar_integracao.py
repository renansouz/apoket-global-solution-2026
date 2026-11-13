
"""
APOKET | ETAPA 4 - VALIDAÇÃO INTEGRADA

Valida IBGE, IPVS, ObservaSampa e Receita.

Não modifica os dados.
Não acessa o PostgreSQL.
Não relê arquivos nacionais.

Saídas:
data/exports/validacao_integrada/
"""

import csv
import re
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "processed"
OUT = ROOT / "data" / "exports" / "validacao_integrada"

OUT.mkdir(parents=True, exist_ok=True)

RESULTADOS = []
RECEITA_RELATORIO = []


def conferir(nome, encontrado, esperado, alerta=False):
    aprovado = encontrado == esperado

    situacao = (
        "OK" if aprovado
        else "ALERTA" if alerta
        else "ERRO"
    )

    RESULTADOS.append({
        "verificacao": nome,
        "encontrado": str(encontrado),
        "esperado": str(esperado),
        "situacao": situacao,
    })

    print(
        f"[{situacao}] {nome}: "
        f"{encontrado} / {esperado}"
    )

    return aprovado


def ler_parquet(caminho, colunas):
    if not caminho.is_file():
        raise FileNotFoundError(caminho)

    return pd.read_parquet(
        caminho,
        columns=colunas
    )


# ====================================================
# 1. IBGE
# ====================================================

def validar_ibge():
    print("\n[1] VALIDANDO IBGE")

    pasta = DATA / "ibge" / "tratados"

    distritos = ler_parquet(
        pasta / "distritos_sp_integrado.parquet",
        ["CD_DIST", "NM_DIST"]
    )

    setores = ler_parquet(
        pasta / "setores_sp_integrado.parquet",
        [
            "CD_SETOR",
            "CD_DIST",
            "tem_domicilio1",
            "tem_domicilio3",
            "tem_demografia",
        ]
    )

    conferir("IBGE distritos", len(distritos), 96)
    conferir("IBGE setores", len(setores), 27301)

    conferir(
        "IBGE distritos duplicados",
        int(distritos["CD_DIST"].duplicated().sum()),
        0
    )

    conferir(
        "IBGE setores duplicados",
        int(setores["CD_SETOR"].duplicated().sum()),
        0
    )

    codigos = set(
        distritos["CD_DIST"].astype(str)
    )

    conferir(
        "IBGE códigos distritais válidos",
        int(
            distritos["CD_DIST"]
            .astype("string")
            .str.fullmatch(r"3550308[0-9]{2}")
            .fillna(False)
            .sum()
        ),
        len(distritos)
    )

    conferir(
        "IBGE códigos setoriais válidos",
        int(
            setores["CD_SETOR"]
            .astype("string")
            .str.fullmatch(r"3550308[0-9]{8}")
            .fillna(False)
            .sum()
        ),
        len(setores)
    )

    conferir(
        "IBGE setores com distrito conhecido",
        int(
            setores["CD_DIST"]
            .astype(str)
            .isin(codigos)
            .sum()
        ),
        len(setores)
    )

    conjuntos_ausentes = []

    for nome in (
        "domicilio1",
        "domicilio3",
        "demografia"
    ):
        flag = f"tem_{nome}"

        mascara = setores[flag].fillna(False)

        cobertura = int(mascara.sum())

        conferir(
            f"IBGE cobertura {nome}",
            cobertura,
            26889
        )

        conjuntos_ausentes.append(
            frozenset(
                setores.loc[
                    ~mascara, "CD_SETOR"
                ].astype(str)
            )
        )

    conferir(
        "IBGE mesmas ausências nas três bases",
        len(set(conjuntos_ausentes)),
        1
    )

    return codigos


# ====================================================
# 2. IPVS
# ====================================================

def validar_ipvs(codigos_ibge):
    print("\n[2] VALIDANDO IPVS")

    pasta = DATA / "ipvs" / "tratados"

    grupos = ler_parquet(
        pasta / "ipvs_grupos_sp.parquet",
        [
            "cod_distr",
            "grupo_ipvs",
            "n_pessoas",
            "n_domicilios",
            "n_setor"
        ]
    )

    distritos = ler_parquet(
        pasta / "ipvs_distritos_sp.parquet",
        [
            "cod_distr",
            "pessoas_classificadas_ipvs",
            "domicilios_classificados_ipvs",
            "setores_classificados_ipvs",
        ]
    )

    conferir("IPVS grupos", len(grupos), 576)
    conferir("IPVS distritos", len(distritos), 96)

    conferir(
        "IPVS grupos distintos",
        grupos["grupo_ipvs"].nunique(),
        6
    )

    conferir(
        "IPVS combinações duplicadas",
        int(
            grupos.duplicated(
                ["cod_distr", "grupo_ipvs"]
            ).sum()
        ),
        0
    )

    conferir(
        "IPVS correspondência IBGE",
        set(grupos["cod_distr"].astype(str)),
        codigos_ibge
    )

    conferir(
        "IPVS totais de pessoas",
        int(grupos["n_pessoas"].sum()),
        int(
            distritos[
                "pessoas_classificadas_ipvs"
            ].sum()
        )
    )

    conferir(
        "IPVS totais de domicílios",
        int(grupos["n_domicilios"].sum()),
        int(
            distritos[
                "domicilios_classificados_ipvs"
            ].sum()
        )
    )

    conferir(
        "IPVS totais de setores",
        int(grupos["n_setor"].sum()),
        int(
            distritos[
                "setores_classificados_ipvs"
            ].sum()
        )
    )


# ====================================================
# 3. OBSERVASAMPA
# ====================================================

def validar_observasampa(codigos_ibge):
    print("\n[3] VALIDANDO OBSERVASAMPA")

    pasta = DATA / "observasampa" / "tratados"

    arquivos = {
        "indicadores": 134567,
        "variaveis": 161381,
    }

    for nome, esperado in arquivos.items():
        caminho = (
            pasta /
            f"observasampa_{nome}_sp.parquet"
        )

        df = ler_parquet(
            caminho,
            [
                "registro_origem",
                "cd_dist",
                "periodo",
                "campo_valor_original",
                "valor_original",
            ]
        )

        conferir(
            f"ObservaSampa {nome} registros",
            len(df),
            esperado
        )

        conferir(
            f"ObservaSampa {nome} distritos",
            df["cd_dist"].nunique(),
            96
        )

        conferir(
            f"ObservaSampa {nome} períodos",
            df["periodo"].nunique(),
            30
        )

        conferir(
            f"ObservaSampa {nome} chaves territoriais",
            set(df["cd_dist"].dropna().astype(str)),
            codigos_ibge
        )

        conferir(
            f"ObservaSampa {nome} registros duplicados",
            int(
                df["registro_origem"]
                .duplicated().sum()
            ),
            0
        )

        # Campo de valor não identificado não significa
        # que o registro foi perdido, pois o JSON
        # original continua armazenado no Parquet.
        valores_detectados = int(
            df["campo_valor_original"]
            .notna().sum()
        )

        conferir(
            f"ObservaSampa {nome} possui campo de valor",
            valores_detectados > 0,
            True,
            alerta=True
        )

        print(
            f"  Valores identificados: "
            f"{valores_detectados:,}/{len(df):,}"
        )


# ====================================================
# 4. RECEITA FEDERAL
# ====================================================

def validar_receita():
    print("\n[4] VALIDANDO RECEITA FEDERAL")

    pasta = DATA / "receita_federal"
    tratados = pasta / "tratados"

    originais = sorted(
        pasta.glob("*_sp.parquet")
    )

    arquivos = sorted(
        tratados.glob("*_sp.parquet")
    )

    conferir("Receita arquivos filtrados", len(originais), 10)
    conferir("Receita arquivos tratados", len(arquivos), 10)

    conferir(
        "Receita nomes de arquivos correspondentes",
        {p.name for p in arquivos},
        {p.name for p in originais}
    )

    # Os CNPJs são armazenados em memória somente
    # como identificadores para verificar duplicações.
    # Não carregamos todas as colunas da Receita.
    vistos = set()
    duplicados = 0
    cnpj_invalidos = 0
    cnpj_divergentes = 0
    filtro_invalidos = 0

    total = 0
    cep_invalidos = 0
    cnae_invalidos = 0

    campos = [
        "cnpj",
        "cnpj_basico",
        "cnpj_ordem",
        "cnpj_dv",
        "cnpj_formato_valido",
        "cnae_valido",
        "cep_valido",
        "uf",
        "municipio",
        "situacao_cadastral",
    ]

    regex_cnpj = re.compile(
        r"[A-Z0-9]{12}[0-9]{2}"
    )

    for arquivo in arquivos:
        print(f"\n  [LENDO] {arquivo.name}", flush=True)

        origem = pasta / arquivo.name

        if not origem.is_file():
            raise FileNotFoundError(origem)

        quantidade_origem = (
            pq.ParquetFile(origem)
            .metadata.num_rows
        )

        leitor = pq.ParquetFile(arquivo)

        quantidade_tratada = leitor.metadata.num_rows

        conferir(
            f"Receita contagem {arquivo.name}",
            quantidade_tratada,
            quantidade_origem
        )

        inicio_total = total

        for lote in leitor.iter_batches(
            batch_size=50000,
            columns=campos
        ):
            dados = lote.to_pydict()

            for i, cnpj in enumerate(dados["cnpj"]):
                total += 1

                basico = dados["cnpj_basico"][i] or ""
                ordem = dados["cnpj_ordem"][i] or ""
                dv = dados["cnpj_dv"][i] or ""

                reconstruido = (
                    basico + ordem + dv
                ).upper()

                if cnpj != reconstruido:
                    cnpj_divergentes += 1

                if (
                    not isinstance(cnpj, str)
                    or regex_cnpj.fullmatch(cnpj) is None
                    or not dados[
                        "cnpj_formato_valido"
                    ][i]
                ):
                    cnpj_invalidos += 1

                if cnpj in vistos:
                    duplicados += 1
                else:
                    vistos.add(cnpj)

                if not dados["cep_valido"][i]:
                    cep_invalidos += 1

                if not dados["cnae_valido"][i]:
                    cnae_invalidos += 1

                if not (
                    dados["uf"][i] == "SP"
                    and dados["municipio"][i] == "7107"
                    and dados["situacao_cadastral"][i] == "02"
                ):
                    filtro_invalidos += 1

        RECEITA_RELATORIO.append({
            "arquivo": arquivo.name,
            "registros": total - inicio_total,
            "registros_origem": quantidade_origem
        })

    conferir("Receita registros totais", total, 2760370)
    conferir("Receita CNPJs únicos", len(vistos), total)
    conferir("Receita CNPJs duplicados", duplicados, 0)
    conferir("Receita CNPJs inválidos", cnpj_invalidos, 0)
    conferir("Receita CNPJs divergentes", cnpj_divergentes, 0)
    conferir("Receita fora do filtro", filtro_invalidos, 0)

    print(f"\n  CEPs inválidos: {cep_invalidos:,}")
    print(f"  CNAEs inválidos: {cnae_invalidos:,}")

    RECEITA_RELATORIO.append({
        "arquivo": "TOTAL",
        "registros": total,
        "registros_origem": sum(
            item["registros_origem"]
            for item in RECEITA_RELATORIO
        ),
        "cep_invalidos": cep_invalidos,
        "cnae_invalidos": cnae_invalidos,
        "cnpj_duplicados": duplicados,
        "cnpj_invalidos": cnpj_invalidos,
    })


# ====================================================
# 5. RELATÓRIOS
# ====================================================

def salvar_csv(nome, linhas, colunas):
    destino = OUT / nome

    with destino.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as arquivo:
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=colunas,
            delimiter=";",
            extrasaction="ignore"
        )

        escritor.writeheader()
        escritor.writerows(linhas)

    print(f"[RELATÓRIO] {destino.name}")


def executar():
    print("=" * 60)
    print("APOKET - VALIDAÇÃO INTEGRADA")
    print("=" * 60)

    codigos_ibge = validar_ibge()

    validar_ipvs(codigos_ibge)

    validar_observasampa(codigos_ibge)

    validar_receita()

    salvar_csv(
        "resumo_validacao.csv",
        RESULTADOS,
        [
            "verificacao",
            "encontrado",
            "esperado",
            "situacao"
        ]
    )

    salvar_csv(
        "qualidade_receita.csv",
        RECEITA_RELATORIO,
        [
            "arquivo",
            "registros",
            "registros_origem",
            "cep_invalidos",
            "cnae_invalidos",
            "cnpj_duplicados",
            "cnpj_invalidos"
        ]
    )

    erros = [
        item for item in RESULTADOS
        if item["situacao"] == "ERRO"
    ]

    alertas = [
        item for item in RESULTADOS
        if item["situacao"] == "ALERTA"
    ]

    print("\n" + "=" * 60)
    print("RESULTADO DA VALIDAÇÃO")
    print("=" * 60)

    print(f"Verificações: {len(RESULTADOS)}")
    print(f"Erros: {len(erros)}")
    print(f"Alertas: {len(alertas)}")
    print(f"Relatórios: {OUT}")

    if erros:
        raise SystemExit(
            "VALIDAÇÃO COM ERROS. "
            "Corrija antes da carga no PostgreSQL."
        )

    print("\nVALIDAÇÃO ESTRUTURAL CONCLUÍDA.")
    print(
        "Ainda será necessária a validação "
        "semântica e geográfica."
    )


if __name__ == "__main__":
    executar()
