
"""
APOKET | ETAPA 3.3 - TRATAMENTO DO IPVS

Entrada:
  data/processed/ipvs/ipvs_msp_sp.parquet

Saídas:
  data/processed/ipvs/tratados/
    ipvs_grupos_sp.parquet
    ipvs_distritos_sp.parquet

Relatório:
  data/exports/tratamento/ipvs/
    resumo_validacao_ipvs.csv

Não altera os arquivos originais.
Não inventa valores ausentes.
Confere os 96 distritos com o IBGE tratado.
"""

from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]

ENTRADA = (
    ROOT / "data/processed/ipvs/ipvs_msp_sp.parquet"
)

IBGE = (
    ROOT / "data/processed/ibge/tratados/"
    "distritos_sp_integrado.parquet"
)

SAIDA = ROOT / "data/processed/ipvs/tratados"
RELATORIOS = ROOT / "data/exports/tratamento/ipvs"

CAMPOS = [
    "cod_distr",
    "grupo_ipvs",
    "n_pessoas",
    "n_domicilios",
    "n_setor",
]

NUMERICOS = [
    "n_pessoas",
    "n_domicilios",
    "n_setor",
]


def salvar_parquet(df, nome):
    destino = SAIDA / nome
    temporario = destino.with_name(
        destino.name + ".partial"
    )

    if destino.exists() or temporario.exists():
        raise FileExistsError(
            f"Saída já existente: {destino}. "
            "Não será sobrescrita."
        )

    df.to_parquet(
        temporario,
        engine="pyarrow",
        compression="zstd",
        index=False,
    )

    quantidade = (
        pq.ParquetFile(temporario)
        .metadata.num_rows
    )

    if quantidade != len(df):
        raise RuntimeError(
            f"Contagem divergente: {nome}"
        )

    temporario.rename(destino)

    print(
        f"[SALVO] {nome}: {quantidade:,} registros"
    )


def executar():
    print("=" * 60)
    print("APOKET - TRATAMENTO E INTEGRAÇÃO IPVS")
    print("=" * 60)

    if not ENTRADA.is_file():
        raise FileNotFoundError(ENTRADA)

    if not IBGE.is_file():
        raise FileNotFoundError(IBGE)

    SAIDA.mkdir(parents=True, exist_ok=True)
    RELATORIOS.mkdir(parents=True, exist_ok=True)

    # 1. Ler o IPVS já filtrado.
    df = pd.read_parquet(ENTRADA)

    df.columns = [
        str(coluna).strip()
        for coluna in df.columns
    ]

    ausentes = set(CAMPOS) - set(df.columns)

    if ausentes:
        raise ValueError(
            f"Colunas ausentes: {sorted(ausentes)}"
        )

    df = df[CAMPOS].copy()

    for coluna in CAMPOS:
        df[coluna] = (
            df[coluna]
            .astype("string")
            .str.strip()
        )

    print(f"\n[LENDO] IPVS: {len(df):,} registros")

    if len(df) != 576:
        raise ValueError(
            f"Esperados 576 registros: {len(df)}"
        )

    if df[CAMPOS].isna().any().any():
        raise ValueError(
            "Existem valores nulos no IPVS."
        )

    if df[CAMPOS].eq("").any().any():
        raise ValueError(
            "Existem campos vazios no IPVS."
        )

    # 2. Validar códigos de distrito.
    codigos_validos = (
        df["cod_distr"]
        .str.fullmatch(r"3550308[0-9]{2}")
        .fillna(False)
    )

    if not codigos_validos.all():
        raise ValueError(
            "Códigos distritais inválidos."
        )

    # 3. Conferir correspondência com IBGE.
    distritos_ibge = pd.read_parquet(
        IBGE,
        columns=["CD_DIST", "NM_DIST"]
    )

    chaves_ibge = set(
        distritos_ibge["CD_DIST"].astype(str)
    )

    chaves_ipvs = set(df["cod_distr"])

    if chaves_ibge != chaves_ipvs:
        raise ValueError(
            "Os distritos do IPVS não correspondem "
            "exatamente aos distritos do IBGE."
        )

    if len(chaves_ipvs) != 96:
        raise ValueError(
            "Esperados 96 distritos no IPVS."
        )

    print("[OK] 96 distritos correspondem ao IBGE")

    # 4. Validar grupos.
    grupos = sorted(df["grupo_ipvs"].unique())

    if len(grupos) != 6:
        raise ValueError(
            f"Esperados 6 grupos: {len(grupos)}"
        )

    duplicados = df.duplicated(
        subset=["cod_distr", "grupo_ipvs"]
    )

    if duplicados.any():
        raise ValueError(
            "Existem distritos/grupos duplicados."
        )

    grupos_por_distrito = df.groupby(
        "cod_distr"
    )["grupo_ipvs"].nunique()

    if not grupos_por_distrito.eq(6).all():
        raise ValueError(
            "Alguns distritos não possuem os 6 grupos."
        )

    print("[OK] 6 grupos por distrito")
    print("[OK] Nenhuma chave duplicada")

    # 5. Converter contagens para inteiros.
    for coluna in NUMERICOS:
        valido = (
            df[coluna]
            .str.fullmatch(r"[0-9]+")
            .fillna(False)
        )

        if not valido.all():
            raise ValueError(
                f"Valores inválidos em {coluna}"
            )

        df[coluna] = df[coluna].astype("int64")

    # 6. Totalizar dados por distrito.
    resumo = (
        df.groupby("cod_distr", as_index=False)
        .agg(
            pessoas_classificadas_ipvs=(
                "n_pessoas", "sum"
            ),
            domicilios_classificados_ipvs=(
                "n_domicilios", "sum"
            ),
            setores_classificados_ipvs=(
                "n_setor", "sum"
            ),
            grupos_presentes=(
                "grupo_ipvs", "nunique"
            ),
        )
    )

    # Adicionar nomes oficiais do IBGE.
    resumo = resumo.merge(
        distritos_ibge.rename(
            columns={
                "CD_DIST": "cod_distr",
                "NM_DIST": "nome_distrito",
            }
        ),
        on="cod_distr",
        how="left",
        validate="one_to_one",
    )

    if resumo["nome_distrito"].isna().any():
        raise ValueError(
            "Distrito sem nome correspondente."
        )

    # 7. Calcular participação dos grupos.
    df = df.merge(
        resumo[
            ["cod_distr", "pessoas_classificadas_ipvs"]
        ],
        on="cod_distr",
        how="left",
        validate="many_to_one",
    )

    denominador = df[
        "pessoas_classificadas_ipvs"
    ].replace(0, float("nan"))

    df["percentual_pessoas_ipvs"] = (
        df["n_pessoas"] / denominador * 100
    )

    # O percentual usa somente a população
    # classificada na própria fonte IPVS.
    # Não equivale necessariamente à população
    # total do Censo em cada distrito.

    df = df.sort_values(
        ["cod_distr", "grupo_ipvs"]
    ).reset_index(drop=True)

    resumo = resumo.sort_values(
        "cod_distr"
    ).reset_index(drop=True)

    # 8. Conferir integridade dos totais.
    if (
        df["n_pessoas"].sum()
        != resumo["pessoas_classificadas_ipvs"].sum()
    ):
        raise RuntimeError(
            "Totais de pessoas inconsistentes."
        )

    if len(resumo) != 96 or len(df) != 576:
        raise RuntimeError(
            "O tratamento alterou a cobertura."
        )

    print("[OK] Totais consolidados por distrito")

    # 9. Gravar resultados.
    salvar_parquet(
        df, "ipvs_grupos_sp.parquet"
    )

    salvar_parquet(
        resumo, "ipvs_distritos_sp.parquet"
    )

    # 10. Gerar relatório final.
    relatorio = pd.DataFrame([{
        "registros_origem": len(df),
        "distritos": len(resumo),
        "grupos": len(grupos),
        "chaves_duplicadas": int(duplicados.sum()),
        "pessoas_classificadas": int(
            resumo["pessoas_classificadas_ipvs"].sum()
        ),
        "domicilios_classificados": int(
            resumo["domicilios_classificados_ipvs"].sum()
        ),
        "setores_classificados": int(
            resumo["setores_classificados_ipvs"].sum()
        ),
        "distritos_sem_populacao_classificada": int(
            resumo["pessoas_classificadas_ipvs"]
            .eq(0).sum()
        ),
    }])

    relatorio.to_csv(
        RELATORIOS / "resumo_validacao_ipvs.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 60)
    print("TRATAMENTO DO IPVS CONCLUÍDO")
    print("=" * 60)

    print(f"Registros por grupo: {len(df):,}")
    print(f"Distritos consolidados: {len(resumo)}")
    print(f"Grupos: {len(grupos)}")
    print(f"Dados: {SAIDA}")
    print(f"Relatórios: {RELATORIOS}")


if __name__ == "__main__":
    executar()
