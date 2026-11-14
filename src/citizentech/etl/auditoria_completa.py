
"""
APOKET - AUDITORIA COMPLETA DAS FONTES

Fontes:
- IBGE (8 CSVs)
- IPVS (1 CSV)
- ObservaSampa (2 JSONs)
- Receita Federal (10 arquivos .ESTABELE)

Regras:
- Não modifica data/raw.
- Não realiza limpeza nem filtragem.
- Percorre todos os registros dos arquivos.
- Processa arquivos grandes em streaming.
- Produz relatórios em data/exports/auditoria.
"""

import csv
import re
import sys
from collections import Counter
from pathlib import Path

import ijson

ROOT = Path(__file__).resolve().parents[3]

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "exports" / "auditoria"

OUT.mkdir(parents=True, exist_ok=True)

csv.field_size_limit(10_000_000)

CODIGO_SP_IBGE = "3550308"
CODIGO_SP_RECEITA = "7107"

PROGRESSO_A_CADA = 1_000_000


# ============================================================
# 1. MANIFESTO DOS ARQUIVOS
# ============================================================

IBGE = [
    "Agregados_por_distritos_entorno_faces_BR.csv",
    "Agregados_por_distritos_entorno_moradores_BR.csv",
    "Agregados_por_distritos_renda_responsavel_BR.csv",
    "Agregados_por_municipios_basico_BR.csv",
    "Agregados_por_setores_basico_BR.csv",
    "Agregados_por_setores_caracteristicas_domicilio1_BR_20261021.csv",
    "Agregados_por_setores_caracteristicas_domicilio3_BR_20250417.csv",
    "Agregados_por_setores_demografia_BR.csv",
]

IPVS = ["ipvs_msp.csv"]

OBSERVASAMPA = [
    "ObservaSampaDadosAbertosIndicadoresJSON.json",
    "ObservaSampaDadosAbertosVariaveisJSON.json",
]

RECEITA = [
    f"K3241.K03200Y{i}.D61010.ESTABELE"
    for i in range(10)
]

FONTES = {
    "ibge": IBGE,
    "ipvs": IPVS,
    "observasampa": OBSERVASAMPA,
    "receita_federal": RECEITA,
}


# ============================================================
# 2. LAYOUT DA RECEITA FEDERAL
#
# Arquivos .ESTABELE:
# - Sem cabeçalho
# - Separador ;
# - Codificação Latin-1
# - 30 posições no registro
# ============================================================

COLUNAS_RECEITA = [
    "cnpj_basico",
    "cnpj_ordem",
    "cnpj_dv",
    "identificador_matriz_filial",
    "nome_fantasia",
    "situacao_cadastral",
    "data_situacao_cadastral",
    "motivo_situacao_cadastral",
    "nome_cidade_exterior",
    "pais",
    "data_inicio_atividade",
    "cnae_fiscal_principal",
    "cnae_fiscal_secundaria",
    "tipo_logradouro",
    "logradouro",
    "numero",
    "complemento",
    "bairro",
    "cep",
    "uf",
    "municipio",
    "ddd_1",
    "telefone_1",
    "ddd_2",
    "telefone_2",
    "ddd_fax",
    "fax",
    "email",
    "situacao_especial",
    "data_situacao_especial",
]


# ============================================================
# 3. RESULTADOS DA AUDITORIA
# ============================================================

inventario = []
perfil_colunas = []
territorio = []
problemas = []

# Somente CNPJs de estabelecimentos ativos
# no município de São Paulo.
cnpjs_sp_ativos = set()

regex_cnpj = re.compile(r"[A-Z0-9]{12}[0-9]{2}")


def registrar_problema(fonte, arquivo, problema):
    problemas.append({
        "fonte": fonte,
        "arquivo": arquivo,
        "problema": str(problema)[:500],
    })


def codificacao(caminho, fonte):
    if fonte == "receita_federal":
        return "latin-1"

    if fonte == "observasampa":
        return "utf-8"

    if fonte == "ipvs":
        return "cp1252"

    if fonte == "ibge":
        nome = caminho.name.lower()

        if (
            "caracteristicas_domicilio" in nome
            or "demografia" in nome
        ):
            return "utf-8-sig"

        return "cp1252"

    return "utf-8-sig"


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


# ============================================================
# 4. AUDITORIA DE CSV E .ESTABELE
# ============================================================

def auditar_tabela(caminho, fonte):
    print(f"\n[{fonte.upper()}] {caminho.name}")

    encoding = codificacao(caminho, fonte)

    sem_cabecalho = fonte == "receita_federal"

    total = 0
    inconsistentes = 0

    linhas_sp = 0
    receita_sp_ativos = 0
    receita_duplicados = 0
    receita_cnpj_invalidos = 0
    receita_cnae_invalidos = 0
    receita_cep_invalidos = 0

    regioes = set()
    grupos = set()

    tamanho_mb = round(
        caminho.stat().st_size / (1024 ** 2),
        2
    )

    with caminho.open(
        "r",
        encoding=encoding,
        newline=""
    ) as arquivo:

        leitor = csv.reader(
            arquivo,
            delimiter=";",
            quotechar='"'
        )

        if sem_cabecalho:
            colunas = COLUNAS_RECEITA
        else:
            colunas = [
                c.strip().lstrip("\ufeff")
                for c in next(leitor)
            ]

        if len(colunas) != len(set(colunas)):
            registrar_problema(
                fonte, caminho.name,
                "Cabeçalho contém nomes duplicados."
            )

        indices = {
            nome.lower(): i
            for i, nome in enumerate(colunas)
        }

        vazios = [0] * len(colunas)
        marcadores = [0] * len(colunas)

        # Identificador territorial conforme a fonte.
        chave_ibge = next(
            (
                c for c in (
                    "cd_setor", "setor",
                    "cd_dist", "cd_mun"
                )
                if c in indices
            ),
            None
        )

        chaves_sp = set()

        for linha in leitor:
            total += 1

            if len(linha) != len(colunas):
                inconsistentes += 1

                if inconsistentes <= 5:
                    registrar_problema(
                        fonte,
                        caminho.name,
                        f"Linha de dados {total}: "
                        f"{len(linha)} campos; "
                        f"esperados {len(colunas)}."
                    )

                continue

            # Inspecionar todos os campos, não apenas
            # uma amostra de linhas.
            for i, valor in enumerate(linha):
                valor = valor.strip()

                if not valor:
                    vazios[i] += 1

                elif valor in ("X", "-", "..."):
                    marcadores[i] += 1

            # ----------------------------------------
            # IBGE
            # ----------------------------------------

            if fonte == "ibge" and chave_ibge:
                codigo = linha[
                    indices[chave_ibge]
                ].strip()

                if codigo.startswith(CODIGO_SP_IBGE):
                    linhas_sp += 1
                    chaves_sp.add(codigo)

            # ----------------------------------------
            # IPVS
            # ----------------------------------------

            elif fonte == "ipvs":
                if "cod_distr" in indices:
                    codigo = linha[
                        indices["cod_distr"]
                    ].strip()

                    regioes.add(codigo)

                    if codigo.startswith(CODIGO_SP_IBGE):
                        linhas_sp += 1

                if "grupo_ipvs" in indices:
                    grupos.add(
                        linha[indices["grupo_ipvs"]].strip()
                    )

            # ----------------------------------------
            # RECEITA FEDERAL
            # ----------------------------------------

            elif fonte == "receita_federal":
                uf = linha[indices["uf"]].strip().upper()

                municipio = linha[
                    indices["municipio"]
                ].strip()

                situacao = linha[
                    indices["situacao_cadastral"]
                ].strip()

                # SP aqui significa o município,
                # não o estado inteiro.
                if (
                    uf == "SP"
                    and municipio == CODIGO_SP_RECEITA
                ):
                    linhas_sp += 1

                    if situacao == "02":
                        receita_sp_ativos += 1

                        cnpj = (
                            linha[indices["cnpj_basico"]].strip()
                            + linha[indices["cnpj_ordem"]].strip()
                            + linha[indices["cnpj_dv"]].strip()
                        ).upper()

                        if not regex_cnpj.fullmatch(cnpj):
                            receita_cnpj_invalidos += 1

                        else:
                            if cnpj in cnpjs_sp_ativos:
                                receita_duplicados += 1
                            else:
                                cnpjs_sp_ativos.add(cnpj)

                        cnae = linha[
                            indices["cnae_fiscal_principal"]
                        ].strip()

                        if (
                            len(cnae) != 7
                            or not cnae.isdigit()
                        ):
                            receita_cnae_invalidos += 1

                        cep = linha[
                            indices["cep"]
                        ].strip()

                        if (
                            len(cep) != 8
                            or not cep.isdigit()
                            or cep == "00000000"
                        ):
                            receita_cep_invalidos += 1

            if total % PROGRESSO_A_CADA == 0:
                print(
                    f"  Processados: {total:,} registros",
                    flush=True
                )

    # Perfil de todas as colunas.
    for i, coluna in enumerate(colunas):
        perfil_colunas.append({
            "fonte": fonte,
            "arquivo": caminho.name,
            "coluna": coluna,
            "total_registros": total,
            "vazios": vazios[i],
            "marcadores_especiais": marcadores[i],
            "preenchidos": (
                total
                - inconsistentes
                - vazios[i]
            ),
        })

    territorio.append({
        "fonte": fonte,
        "arquivo": caminho.name,
        "registros_sp": linhas_sp,
        "chaves_sp_distintas": len(chaves_sp),
        "regioes_distintas": len(regioes),
        "grupos_distintos": len(grupos),
        "receita_sp_ativos": receita_sp_ativos,
        "cnpj_duplicados_sp_ativos": receita_duplicados,
        "cnpj_formato_invalido": receita_cnpj_invalidos,
        "cnae_formato_invalido": receita_cnae_invalidos,
        "cep_formato_invalido": receita_cep_invalidos,
    })

    if inconsistentes:
        registrar_problema(
            fonte,
            caminho.name,
            f"{inconsistentes} linhas com quantidade "
            "incorreta de colunas."
        )

    inventario.append({
        "fonte": fonte,
        "arquivo": caminho.name,
        "formato": (
            "ESTABELE" if sem_cabecalho else "CSV"
        ),
        "tamanho_mb": tamanho_mb,
        "encoding": encoding,
        "colunas": len(colunas),
        "registros": total,
        "linhas_inconsistentes": inconsistentes,
        "situacao": (
            "ALERTA" if inconsistentes else "OK"
        ),
    })

    print(
        f"[OK] {total:,} registros | "
        f"{len(colunas)} colunas | "
        f"{tamanho_mb:,} MB"
    )

    if fonte == "receita_federal":
        print(
            f"  São Paulo município ativos: "
            f"{receita_sp_ativos:,}"
        )

        print(
            f"  Duplicados detectados: "
            f"{receita_duplicados:,}"
        )


# ============================================================
# 5. AUDITORIA DE JSON OBSERVASAMPA
# ============================================================

def auditar_json(caminho):
    fonte = "observasampa"

    print(f"\n[OBSERVASAMPA] {caminho.name}")

    total = 0
    distritais = 0

    regioes = set()
    periodos = set()
    indicadores = set()

    presentes = Counter()
    vazios = Counter()
    marcadores = Counter()

    with caminho.open("rb") as arquivo:

        # Os arquivos originais são listas JSON.
        # Leitura incremental sem carregar tudo.
        for registro in ijson.items(
            arquivo, "item"
        ):
            total += 1

            if not isinstance(registro, dict):
                registrar_problema(
                    fonte,
                    caminho.name,
                    "Registro JSON não é um objeto."
                )
                continue

            for campo, valor in registro.items():
                presentes[campo] += 1

                if (
                    valor is None
                    or (
                        isinstance(valor, str)
                        and not valor.strip()
                    )
                ):
                    vazios[campo] += 1

                elif (
                    isinstance(valor, str)
                    and valor.strip() in ("X", "-", "...")
                ):
                    marcadores[campo] += 1

            regiao = str(
                registro.get("Regiao") or ""
            ).strip()

            periodo = str(
                registro.get("Periodo") or ""
            ).strip()

            indicador = str(
                registro.get("cd_indicador") or ""
            ).strip()

            if regiao:
                regioes.add(regiao)

            if periodo:
                periodos.add(periodo)

            if indicador:
                indicadores.add(indicador)

            if regiao.casefold().endswith(
                "(distrito)"
            ):
                distritais += 1

            if total % PROGRESSO_A_CADA == 0:
                print(
                    f"  Processados: {total:,} registros",
                    flush=True
                )

    for campo in sorted(presentes):
        ausentes = total - presentes[campo]

        perfil_colunas.append({
            "fonte": fonte,
            "arquivo": caminho.name,
            "coluna": campo,
            "total_registros": total,
            "vazios": vazios[campo] + ausentes,
            "marcadores_especiais": marcadores[campo],
            "preenchidos": (
                presentes[campo] - vazios[campo]
            ),
        })

    tamanho_mb = round(
        caminho.stat().st_size / (1024 ** 2),
        2
    )

    inventario.append({
        "fonte": fonte,
        "arquivo": caminho.name,
        "formato": "JSON",
        "tamanho_mb": tamanho_mb,
        "encoding": "utf-8",
        "colunas": len(presentes),
        "registros": total,
        "linhas_inconsistentes": 0,
        "situacao": "OK",
    })

    territorio.append({
        "fonte": fonte,
        "arquivo": caminho.name,
        "registros_sp": distritais,
        "chaves_sp_distintas": 0,
        "regioes_distintas": len(regioes),
        "grupos_distintos": 0,
        "receita_sp_ativos": 0,
        "cnpj_duplicados_sp_ativos": 0,
        "cnpj_formato_invalido": 0,
        "cnae_formato_invalido": 0,
        "cep_formato_invalido": 0,
    })

    print(
        f"[OK] {total:,} registros | "
        f"{len(regioes)} regiões | "
        f"{len(periodos)} períodos | "
        f"{len(indicadores)} códigos de indicador"
    )

    print(
        f"  Registros classificados como distrito: "
        f"{distritais:,}"
    )


# ============================================================
# 6. EXECUÇÃO COMPLETA
# ============================================================

def executar():
    print("=" * 64)
    print("APOKET - AUDITORIA COMPLETA DAS BASES")
    print("=" * 64)

    total_esperado = sum(
        len(arquivos)
        for arquivos in FONTES.values()
    )

    print(f"Arquivos esperados: {total_esperado}")
    print(f"Origem: {RAW}")
    print(f"Relatórios: {OUT}")

    for fonte, arquivos in FONTES.items():
        pasta = RAW / fonte

        print(f"\n{'=' * 64}")
        print(f"FONTE: {fonte.upper()}")
        print(f"{'=' * 64}")

        for nome in arquivos:
            caminho = pasta / nome

            if not caminho.is_file():
                print(f"[AUSENTE] {caminho}")

                inventario.append({
                    "fonte": fonte,
                    "arquivo": nome,
                    "formato": caminho.suffix,
                    "tamanho_mb": 0,
                    "encoding": "",
                    "colunas": 0,
                    "registros": 0,
                    "linhas_inconsistentes": 0,
                    "situacao": "AUSENTE",
                })

                registrar_problema(
                    fonte, nome,
                    "Arquivo original não encontrado."
                )

                continue

            try:
                if fonte == "observasampa":
                    auditar_json(caminho)
                else:
                    auditar_tabela(caminho, fonte)

            except (
                OSError,
                ValueError,
                UnicodeError,
                csv.Error,
                Exception
            ) as erro:
                print(f"[ERRO] {type(erro).__name__}: {erro}")

                registrar_problema(
                    fonte, nome,
                    f"{type(erro).__name__}: {erro}"
                )

                inventario.append({
                    "fonte": fonte,
                    "arquivo": nome,
                    "formato": caminho.suffix,
                    "tamanho_mb": round(
                        caminho.stat().st_size / (1024 ** 2),
                        2
                    ),
                    "encoding": "",
                    "colunas": 0,
                    "registros": 0,
                    "linhas_inconsistentes": 0,
                    "situacao": "ERRO",
                })

    print("\n" + "=" * 64)
    print("SALVANDO RELATÓRIOS")
    print("=" * 64)

    salvar_csv(
        "inventario_arquivos.csv",
        inventario,
        [
            "fonte", "arquivo", "formato",
            "tamanho_mb", "encoding",
            "colunas", "registros",
            "linhas_inconsistentes", "situacao"
        ]
    )

    salvar_csv(
        "perfil_colunas.csv",
        perfil_colunas,
        [
            "fonte", "arquivo", "coluna",
            "total_registros", "vazios",
            "marcadores_especiais", "preenchidos"
        ]
    )

    salvar_csv(
        "diagnostico_territorial.csv",
        territorio,
        [
            "fonte", "arquivo",
            "registros_sp",
            "chaves_sp_distintas",
            "regioes_distintas",
            "grupos_distintos",
            "receita_sp_ativos",
            "cnpj_duplicados_sp_ativos",
            "cnpj_formato_invalido",
            "cnae_formato_invalido",
            "cep_formato_invalido",
        ]
    )

    salvar_csv(
        "problemas_auditoria.csv",
        problemas,
        ["fonte", "arquivo", "problema"]
    )

    resumo_fontes = []

    for fonte in FONTES:
        itens = [
            item for item in inventario
            if item["fonte"] == fonte
        ]

        resumo_fontes.append({
            "fonte": fonte,
            "arquivos_esperados": len(FONTES[fonte]),
            "arquivos_ok": sum(
                x["situacao"] == "OK"
                for x in itens
            ),
            "arquivos_com_alerta": sum(
                x["situacao"] in (
                    "ALERTA", "ERRO", "AUSENTE"
                )
                for x in itens
            ),
            "registros_lidos": sum(
                x["registros"] for x in itens
            ),
        })

    salvar_csv(
        "resumo_fontes.csv",
        resumo_fontes,
        [
            "fonte", "arquivos_esperados",
            "arquivos_ok", "arquivos_com_alerta",
            "registros_lidos"
        ]
    )

    print("\n" + "=" * 64)
    print("RESUMO FINAL")
    print("=" * 64)

    for item in resumo_fontes:
        print(
            f"{item['fonte']}: "
            f"{item['arquivos_ok']}/"
            f"{item['arquivos_esperados']} OK | "
            f"{item['registros_lidos']:,} registros"
        )

    print(
        "\nCNPJs distintos ativos do município de SP:",
        f"{len(cnpjs_sp_ativos):,}"
    )

    print(f"Problemas registrados: {len(problemas)}")
    print(f"Relatórios: {OUT}")

    if any(
        x["situacao"] != "OK"
        for x in inventario
    ):
        print("\n[ATENÇÃO] Revisar os relatórios de problemas.")
        sys.exit(1)

    print("\nAUDITORIA CONCLUÍDA COM SUCESSO!")


def reauditar_apenas_ipvs():
    """
    Audita somente o IPVS e atualiza os relatórios
    anteriores sem reler IBGE, ObservaSampa ou Receita.
    """

    nomes = [
        "inventario_arquivos.csv",
        "perfil_colunas.csv",
        "diagnostico_territorial.csv",
        "problemas_auditoria.csv",
        "resumo_fontes.csv",
    ]

    anteriores = {}

    # Ler os cinco relatórios antes de modificar qualquer um.
    for nome in nomes:
        caminho = OUT / nome

        if not caminho.is_file():
            raise FileNotFoundError(
                f"Relatório anterior ausente: {caminho}"
            )

        with caminho.open(
            "r", encoding="utf-8-sig", newline=""
        ) as arquivo:
            leitor = csv.DictReader(
                arquivo, delimiter=";"
            )

            anteriores[nome] = (
                leitor.fieldnames,
                list(leitor)
            )

    inventario_anterior = anteriores[
        "inventario_arquivos.csv"
    ][1]

    if len(inventario_anterior) != 21:
        raise ValueError(
            "O inventário anterior não possui "
            "os 21 arquivos esperados."
        )

    # Executar novamente apenas a auditoria do IPVS.
    caminho_ipvs = RAW / "ipvs" / "ipvs_msp.csv"

    if not caminho_ipvs.is_file():
        raise FileNotFoundError(caminho_ipvs)

    print("=" * 60)
    print("APOKET - REAUDITORIA DO IPVS")
    print("=" * 60)

    auditar_tabela(caminho_ipvs, "ipvs")

    if (
        len(inventario) != 1
        or inventario[0]["situacao"] != "OK"
    ):
        raise RuntimeError(
            "IPVS ainda apresenta problemas estruturais. "
            "Relatórios anteriores preservados."
        )

    substituicoes = {
        "inventario_arquivos.csv": inventario,
        "perfil_colunas.csv": perfil_colunas,
        "diagnostico_territorial.csv": territorio,
        "problemas_auditoria.csv": problemas,
    }

    # Reconstruir os resultados em memória,
    # removendo apenas os registros antigos do IPVS.
    atualizados = {}

    for nome, novos in substituicoes.items():
        colunas, antigos = anteriores[nome]

        preservados = [
            linha for linha in antigos
            if linha["fonte"] != "ipvs"
        ]

        atualizados[nome] = (
            colunas,
            preservados + novos
        )

    # Atualizar o resumo das fontes.
    colunas_resumo, resumo = anteriores[
        "resumo_fontes.csv"
    ]

    for linha in resumo:
        if linha["fonte"] == "ipvs":
            linha["arquivos_ok"] = "1"
            linha["arquivos_com_alerta"] = "0"
            linha["registros_lidos"] = str(
                inventario[0]["registros"]
            )

    atualizados["resumo_fontes.csv"] = (
        colunas_resumo,
        resumo
    )

    # Gravar os relatórios atualizados.
    for nome in nomes:
        colunas, linhas = atualizados[nome]

        salvar_csv(nome, linhas, colunas)

    print("\n" + "=" * 60)
    print("REAUDITORIA CONCLUÍDA")
    print("=" * 60)

    print(
        f"IPVS: {inventario[0]['registros']:,} registros"
    )
    print("IBGE, ObservaSampa e Receita preservados.")
    print(f"Relatórios: {OUT}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        executar()

    elif sys.argv[1:] == ["--somente-ipvs"]:
        reauditar_apenas_ipvs()

    else:
        raise SystemExit(
            "Uso: auditoria_completa.py [--somente-ipvs]"
        )
