
"""
APOKET | ETAPA 3.2 - TRATAMENTO DO IBGE

Entradas:
    data/processed/ibge/*_sp.parquet

Saídas:
    data/processed/ibge/tratados/
        setores_sp_integrado.parquet
        distritos_sp_integrado.parquet

Relatórios:
    data/exports/tratamento/ibge/

Regras:
- Preserva todas as variáveis originais.
- Não transforma X ou - em zero.
- Não remove setores sem dados complementares.
- Relaciona dados por códigos oficiais do IBGE.
- Não modifica os Parquets de entrada.
"""

import unicodedata
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]

ENTRADA = ROOT / "data/processed/ibge"
SAIDA = ENTRADA / "tratados"
RELATORIOS = ROOT / "data/exports/tratamento/ibge"


ARQUIVOS = {
    "setores_basico":
        "Agregados_por_setores_basico_BR_sp.parquet",

    "domicilio1":
        "Agregados_por_setores_caracteristicas_"
        "domicilio1_BR_20261021_sp.parquet",

    "domicilio3":
        "Agregados_por_setores_caracteristicas_"
        "domicilio3_BR_20250417_sp.parquet",

    "demografia":
        "Agregados_por_setores_demografia_BR_sp.parquet",

    "renda":
        "Agregados_por_distritos_renda_responsavel_BR_sp.parquet",

    "entorno_faces":
        "Agregados_por_distritos_entorno_faces_BR_sp.parquet",

    "entorno_moradores":
        "Agregados_por_distritos_entorno_moradores_BR_sp.parquet",
}


def normalizar_nome(valor):
    if pd.isna(valor):
        return ""

    texto = unicodedata.normalize(
        "NFKD", str(valor)
    )

    texto = "".join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )

    return " ".join(texto.upper().split())


def padronizar_coluna(df, destino, candidatos):
    encontrados = [
        coluna
        for coluna in df.columns
        if coluna.upper() in candidatos
    ]

    if len(encontrados) != 1:
        raise ValueError(
            f"Chave {destino} ausente ou ambígua. "
            f"Colunas disponíveis: {list(df.columns)}"
        )

    df = df.rename(
        columns={encontrados[0]: destino}
    )

    df[destino] = (
        df[destino]
        .astype("string")
        .str.strip()
    )

    return df


def ler_base(nome, tipo):
    caminho = ENTRADA / ARQUIVOS[nome]

    if not caminho.is_file():
        raise FileNotFoundError(caminho)

    print(f"\n[LENDO] {nome}")

    df = pd.read_parquet(caminho)

    df.columns = [
        str(coluna).strip()
        for coluna in df.columns
    ]

    if tipo == "setor":
        df = padronizar_coluna(
            df,
            "CD_SETOR",
            {"CD_SETOR", "SETOR"}
        )

    if tipo == "distrito":
        df = padronizar_coluna(
            df,
            "CD_DIST",
            {"CD_DIST"}
        )

    if tipo == "setor" and any(
        c.upper() == "CD_DIST"
        for c in df.columns
    ):
        df = padronizar_coluna(
            df, "CD_DIST", {"CD_DIST"}
        )

    if any(
        c.upper() == "NM_DIST"
        for c in df.columns
    ):
        df = padronizar_coluna(
            df, "NM_DIST", {"NM_DIST"}
        )

    print(
        f"[OK] {len(df):,} registros | "
        f"{len(df.columns)} colunas"
    )

    return df


def validar_chave(df, coluna, padrao, nome):
    if coluna not in df.columns:
        raise ValueError(
            f"{nome}: chave {coluna} ausente."
        )

    validos = (
        df[coluna]
        .astype("string")
        .str.fullmatch(padrao)
        .fillna(False)
    )

    if not validos.all():
        raise ValueError(
            f"{nome}: {int((~validos).sum())} "
            f"códigos inválidos."
        )

    duplicados = int(
        df[coluna].duplicated().sum()
    )

    if duplicados:
        raise ValueError(
            f"{nome}: {duplicados} chaves duplicadas."
        )


def conferir_nomes(df, referencia, nome):
    if "NM_DIST" not in df.columns:
        raise ValueError(
            f"{nome}: NM_DIST ausente."
        )

    comparacao = df[
        ["CD_DIST", "NM_DIST"]
    ].merge(
        referencia,
        on="CD_DIST",
        how="left",
        validate="one_to_one",
        suffixes=("_fonte", "_referencia"),
        indicator=True
    )

    divergentes = comparacao[
        comparacao["_merge"].ne("both")
        | (
            comparacao["NM_DIST_fonte"].map(
                normalizar_nome
            )
            != comparacao["NM_DIST_referencia"].map(
                normalizar_nome
            )
        )
    ]

    if not divergentes.empty:
        raise ValueError(
            f"{nome}: {len(divergentes)} "
            "distritos com nomes ou códigos divergentes."
        )


def integrar_distritos(referencia):
    print("\n" + "=" * 60)
    print("INTEGRAÇÃO DISTRITAL")
    print("=" * 60)

    integrado = referencia.copy()
    resumo = []

    for nome in (
        "renda",
        "entorno_faces",
        "entorno_moradores"
    ):
        df = ler_base(nome, "distrito")

        validar_chave(
            df, "CD_DIST",
            r"3550308[0-9]{2}",
            nome
        )

        if len(df) != 96:
            raise ValueError(
                f"{nome}: esperados 96 distritos."
            )

        conferir_nomes(df, referencia, nome)

        extras = set(df["CD_DIST"]) - set(
            referencia["CD_DIST"]
        )

        if extras:
            raise ValueError(
                f"{nome}: códigos distritais extras."
            )

        renomear = {
            coluna: f"{nome}__{coluna}"
            for coluna in df.columns
            if coluna not in ("CD_DIST", "NM_DIST")
        }

        complementar = (
            df.rename(columns=renomear)
            .drop(columns=["NM_DIST"])
        )

        flag = f"tem_{nome}"

        complementar[flag] = True

        integrado = integrado.merge(
            complementar,
            on="CD_DIST",
            how="left",
            validate="one_to_one"
        )

        integrado[flag] = (
            integrado[flag]
            .fillna(False)
            .astype(bool)
        )

        cobertura = int(
            integrado[flag].sum()
        )

        resumo.append({
            "base": nome,
            "origem": len(df),
            "distritos_integrados": cobertura,
            "distritos_ausentes": 96 - cobertura
        })

        print(
            f"[OK] {nome}: {cobertura}/96 distritos"
        )

    if len(integrado) != 96:
        raise RuntimeError(
            "A integração alterou a quantidade "
            "de distritos."
        )

    pd.DataFrame(resumo).to_csv(
        RELATORIOS / "resumo_distritos.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    return integrado


def integrar_setores(basico, referencia):
    print("\n" + "=" * 60)
    print("INTEGRAÇÃO SETORIAL")
    print("=" * 60)

    validar_chave(
        basico,
        "CD_SETOR",
        r"3550308[0-9]{8}",
        "setores_basico"
    )

    if len(basico) != 27301:
        raise ValueError(
            f"Esperados 27.301 setores; "
            f"encontrados {len(basico):,}."
        )

    if "CD_DIST" not in basico.columns:
        raise ValueError(
            "A base básica não contém CD_DIST."
        )

    codigos_distritos = set(
        referencia["CD_DIST"]
    )

    if not basico["CD_DIST"].isin(
        codigos_distritos
    ).all():
        raise ValueError(
            "Existem setores com distrito desconhecido."
        )

    integrado = basico.copy()

    controle = basico[
        ["CD_SETOR", "CD_DIST"]
    ].copy()

    chaves_basico = set(
        basico["CD_SETOR"]
    )

    resumo = []
    ausencias = []

    for nome in (
        "domicilio1",
        "domicilio3",
        "demografia"
    ):
        df = ler_base(nome, "setor")

        validar_chave(
            df,
            "CD_SETOR",
            r"3550308[0-9]{8}",
            nome
        )

        chaves = set(df["CD_SETOR"])

        faltantes = chaves_basico - chaves
        extras = chaves - chaves_basico

        print(
            f"[COBERTURA] {nome}: "
            f"{len(faltantes)} ausentes | "
            f"{len(extras)} extras"
        )

        if extras:
            raise ValueError(
                f"{nome}: setores fora da base básica."
            )

        flag = f"tem_{nome}"

        controle[flag] = (
            controle["CD_SETOR"].isin(chaves)
        )

        for codigo in sorted(faltantes):
            ausencias.append({
                "base": nome,
                "CD_SETOR": codigo,
                "motivo": "ausente_na_base_complementar"
            })

        renomear = {
            coluna: f"{nome}__{coluna}"
            for coluna in df.columns
            if coluna != "CD_SETOR"
        }

        complementar = df.rename(
            columns=renomear
        )

        complementar[flag] = True

        integrado = integrado.merge(
            complementar,
            on="CD_SETOR",
            how="left",
            validate="one_to_one",
            sort=False
        )

        integrado[flag] = (
            integrado[flag]
            .fillna(False)
            .astype(bool)
        )

        resumo.append({
            "base": nome,
            "setores_origem": len(df),
            "setores_ausentes": len(faltantes),
            "setores_extras": len(extras),
            "setores_integrados": int(
                integrado[flag].sum()
            )
        })

    if len(integrado) != len(basico):
        raise RuntimeError(
            "A integração modificou o número de setores."
        )

    # Relatórios de rastreabilidade.
    pd.DataFrame(resumo).to_csv(
        RELATORIOS / "resumo_setores.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    pd.DataFrame(ausencias).to_csv(
        RELATORIOS / "setores_ausentes.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    controle.to_csv(
        RELATORIOS / "controle_setores.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    cobertura = controle.groupby(
        "CD_DIST",
        as_index=False
    ).agg(
        setores=("CD_SETOR", "size"),
        com_domicilio1=("tem_domicilio1", "sum"),
        com_domicilio3=("tem_domicilio3", "sum"),
        com_demografia=("tem_demografia", "sum")
    )

    cobertura.to_csv(
        RELATORIOS / "cobertura_distritos.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig"
    )

    return integrado


def salvar_parquet(df, nome):
    destino = SAIDA / nome

    if destino.exists():
        raise FileExistsError(
            f"Saída já existente: {destino}. "
            "Confira antes de substituir."
        )

    temporario = Path(
        str(destino) + ".partial"
    )

    if temporario.exists():
        raise FileExistsError(
            f"Arquivo temporário existente: {temporario}"
        )

    df.to_parquet(
        temporario,
        engine="pyarrow",
        compression="zstd",
        index=False
    )

    linhas = pq.ParquetFile(
        temporario
    ).metadata.num_rows

    if linhas != len(df):
        raise RuntimeError(
            f"Contagem divergente ao salvar {nome}."
        )

    temporario.rename(destino)

    print(
        f"[SALVO] {nome} | {linhas:,} registros "
        f"| {len(df.columns)} colunas"
    )


def executar():
    print("=" * 60)
    print("APOKET - TRATAMENTO E INTEGRAÇÃO IBGE")
    print("=" * 60)

    SAIDA.mkdir(parents=True, exist_ok=True)
    RELATORIOS.mkdir(parents=True, exist_ok=True)

    basico = ler_base(
        "setores_basico", "setor"
    )

    if "NM_DIST" not in basico.columns:
        raise ValueError(
            "A base básica não contém NM_DIST."
        )

    referencia = basico[
        ["CD_DIST", "NM_DIST"]
    ].drop_duplicates().copy()

    validar_chave(
        referencia,
        "CD_DIST",
        r"3550308[0-9]{2}",
        "distritos_referencia"
    )

    if len(referencia) != 96:
        raise ValueError(
            f"Esperados 96 distritos; "
            f"encontrados {len(referencia)}."
        )

    distritos = integrar_distritos(
        referencia
    )

    setores = integrar_setores(
        basico, referencia
    )

    salvar_parquet(
        distritos,
        "distritos_sp_integrado.parquet"
    )

    salvar_parquet(
        setores,
        "setores_sp_integrado.parquet"
    )

    print("\n" + "=" * 60)
    print("TRATAMENTO DO IBGE CONCLUÍDO")
    print("=" * 60)

    print(f"Distritos: {len(distritos):,}")
    print(f"Setores: {len(setores):,}")

    print(f"Dados: {SAIDA}")
    print(f"Relatórios: {RELATORIOS}")


if __name__ == "__main__":
    executar()
