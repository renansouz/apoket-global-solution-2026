"""Modulo auxiliar opcional para fechar_etl.py: produz documentacao dinamica.

Importar: from gerar_relatorio_etl import gerar_relatorio
Colocar este arquivo ao lado de fechar_etl.py.
"""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


def _fmt(value, decimals=0):
    if pd.isna(value):
        return "—"
    txt = f"{float(value):,.{decimals}f}" if decimals else f"{int(value):,}"
    return txt.replace(",", "X").replace(".", ",").replace("X", ".")


def _markdown(df, columns):
    # columns: [(coluna, titulo, decimais ou None para texto)]
    out = ["| " + " | ".join(c[1] for c in columns) + " |",
           "| " + " | ".join("---" for _ in columns) + " |"]
    for _, row in df.iterrows():
        values = []
        for field, _, decimals in columns:
            val = row[field]
            content = _fmt(val, decimals) if decimals is not None else ("—" if pd.isna(val) else str(val))
            values.append(content.replace("|", "\\|").replace("\n", " "))
        out.append("| " + " | ".join(values) + " |")
    return "\n".join(out)


def gerar_relatorio(consultar, auditoria, distritos, ofertas, observasampa, anos, arquivos, manifesto, ROOT):
    """Somente leitura PostgreSQL. Executar APOS todas as validacoes do fechamento."""
    ROOT = Path(ROOT)
    destino = ROOT / "docs" / "ETL_FECHAMENTO.md"
    destino.parent.mkdir(parents=True, exist_ok=True)

    categorias = consultar("""
        SELECT nivel_categoria, COUNT(DISTINCT categoria) AS categorias,
               COUNT(*) AS combinacoes, SUM(pontos_mapeados) AS pontos
        FROM mart.perfil_comercial_categorias
        GROUP BY nivel_categoria ORDER BY nivel_categoria
    """)
    ranking = consultar("""
        SELECT categoria, SUM(pontos_mapeados) AS pontos
        FROM mart.perfil_comercial_categorias
        WHERE nivel_categoria='basica'
        GROUP BY categoria ORDER BY pontos DESC LIMIT 12
    """)
    comparacao = consultar("""
        SELECT nm_dist AS distrito, categoria,
               populacao_censo_2022 AS populacao,
               renda_media_responsavel_2022 AS renda,
               pct_ipvs_alta_muito_alta AS ipvs_pct,
               pontos_mapeados AS pontos,
               pontos_confianca_alta AS alta_confianca,
               pontos_por_10mil_habitantes AS densidade
        FROM mart.perfil_comercial_categorias
        WHERE nm_dist IN ('Água Rasa','Itaquera','Moema')
          AND ((nivel_categoria='basica' AND categoria IN
                 ('restaurant','personal_or_beauty_service'))
            OR (nivel_categoria='taxonomia' AND categoria='gym'))
        ORDER BY categoria,nm_dist
    """)
    restaurantes = consultar("""
        SELECT distrito, populacao, pontos_considerados AS pontos,
               oferta_por_10mil AS densidade,
               media_municipal_por_10mil AS media_municipal,
               razao_vs_media_municipal AS razao
        FROM mart.comparar_oferta_comercial('basica','restaurant',30000,FALSE,15)
    """)
    academias = consultar("""
        SELECT distrito, populacao, pontos_considerados AS pontos,
               oferta_por_10mil AS densidade,
               razao_vs_media_municipal AS razao
        FROM mart.comparar_oferta_comercial('taxonomia','gym',30000,TRUE,10)
    """)
    beleza = consultar("""
        SELECT distrito, populacao, renda_media_responsavel AS renda,
               ipvs_alta_muito_alta_pct AS ipvs_pct,
               pontos_total_local AS pontos,
               pontos_alta_confianca_local AS alta_confianca,
               oferta_por_10mil AS densidade,
               razao_vs_media_municipal AS razao
        FROM mart.comparar_oferta_comercial(
           'basica','personal_or_beauty_service',30000,FALSE,10)
    """)
    ipvs = consultar("""
        SELECT grupo_ipvs, COUNT(DISTINCT cd_dist) AS distritos,
               SUM(n_pessoas) AS pessoas, SUM(n_domicilios) AS domicilios
        FROM core.ipvs_grupos GROUP BY grupo_ipvs ORDER BY grupo_ipvs
    """)
    integridade = consultar("""
        SELECT
          (SELECT COUNT(*) FROM core.distritos WHERE geom IS NULL OR NOT ST_IsValid(geom)) AS distritos_invalidos,
          (SELECT COUNT(*) FROM core.setores_ibge WHERE geom IS NULL OR NOT ST_IsValid(geom)) AS setores_invalidos,
          (SELECT COUNT(*) FROM core.pontos_overture WHERE geom IS NULL OR NOT ST_IsValid(geom)) AS pontos_invalidos,
          (SELECT COUNT(*) FROM core.pontos_overture WHERE cd_dist IS NULL) AS pontos_sem_distrito,
          (SELECT COUNT(*) FROM core.setores_ibge s LEFT JOIN core.distritos d ON d.cd_dist=s.cd_dist WHERE d.cd_dist IS NULL) AS setores_sem_distrito
    """)
    problemas = {k: int(v) for k, v in integridade.iloc[0].items()}
    if any(problemas.values()):
        raise RuntimeError(f"Auditoria espacial nao passou: {problemas}")

    inventario = pd.DataFrame([{"objeto": k, "registros": int(auditoria.iloc[0][k])}
                               for k in auditoria.columns])
    series = pd.DataFrame([{"codigo": k, "descricao": v, "ano": anos[k]}
                           for k, v in {
                              "773":"Estabelecimentos formais — total",
                              "776":"Estabelecimentos formais — comércio",
                              "781":"Empregos formais — comércio",
                              "782":"Empregos formais — total"}.items()])
    atual = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")

    texto = f"""# Apoket — Relatório técnico de fechamento do ETL (v1)

**Gerado automaticamente:** {atual}  
**Recorte geográfico:** município de São Paulo (96 distritos)  
**Objetivo:** integrar registros territoriais, demográficos, socioeconômicos e comerciais em bases confiáveis para análises exploratórias, ML e a plataforma Apoket.

## 1. Arquitetura e fluxo de dados

O ETL (**Extract, Transform, Load**) extrai fontes distintas, padroniza identificadores e valores, associa territórios e carrega registros em PostgreSQL/PostGIS. As tabelas `core` preservam dados consolidados de origem; as views `mart` produzem indicadores e consultas reutilizáveis. Em seguida, o fechamento exporta snapshots Parquet para análises.

**Fluxo:** `data/raw/` → `data/processed/` → `core` → `mart` → `data/exports/etl_v1/`.

## 2. Fontes utilizadas

| Fonte | Dados incorporados | Aplicação | Ressalva |
| --- | --- | --- | --- |
| IBGE — Censo 2022 | População, domicílios, renda e malhas de distritos/setores | Denominadores populacionais e perfis distritais | A variável `V06004` não corresponde a renda per capita |
| IPVS | Grupos de vulnerabilidade social por distrito | Análises de desigualdade e necessidades territoriais | A população classificada difere da população censitária total |
| Receita Federal | Estabelecimentos cadastrais filtrados para São Paulo | Inventário empresarial e futura integração cadastral | CNPJ ativo não comprova comércio presencial em funcionamento |
| Overture | Pontos de interesse georreferenciados e categorias | Oferta, concorrentes, distância e densidade | Cobertura incompleta e situação operacional nem sempre conhecida |
| ObservaSampa | Indicadores distritais históricos de economia e emprego | Análises de estrutura produtiva e séries temporais | Período de referência varia conforme a série |

## 3. Inventário de dados no PostgreSQL

Contagens consultadas no momento do fechamento:

{_markdown(inventario, [('objeto','Objeto',None),('registros','Registros',0)])}

**Deduplicação conservadora do Overture:** {_fmt(auditoria.iloc[0]['overture'])} pontos originais → {_fmt(auditoria.iloc[0]['consolidados'])} consolidados. Foram agrupados {_fmt(int(auditoria.iloc[0]['overture'])-int(auditoria.iloc[0]['consolidados']))} registros excedentes conforme regra determinística. Isso **não** comprova que cada registro agrupado era um estabelecimento duplicado.

## 4. Tratamentos e verificações técnicas

1. Auditoria de arquivos, colunas, tipos e abrangência geográfica.
2. Padronização de identificadores de distrito/setor e tratamento de números com vírgula decimal.
3. Integração de 96 distritos e 27.301 setores censitários; agregação de habitantes e domicílios.
4. Importação de geometrias no PostGIS, validação de polígonos e associação dos setores aos distritos.
5. Filtragem e carga de estabelecimentos da Receita Federal para o município.
6. Importação dos pontos Overture, categorização e consolidação conservadora por atributos e coordenadas.
7. Cálculo da oferta comercial geral e por categoria, incluindo combinações sem pontos mapeados.
8. Integração de renda distrital (`V06004`) e grupos do IPVS.
9. Validação de quatro séries econômicas do ObservaSampa, com conversão para contagens inteiras e verificação de cobertura.

**Auditoria espacial complementar:** geometrias inválidas/nulas de distritos, setores e pontos = 0; pontos sem distrito = 0; setores com distrito inexistente = 0. Também foram verificadas as combinações únicas distrito/categoria e a soma de pontos em cada nível de classificação.

## 5. Objetos e migrações analíticas

| Migração | Principais objetos | Função |
| --- | --- | --- |
| `007` | `mart.pontos_overture_consolidados`; `mart.indicadores_oferta_geral_distritos`; `mart.indicadores_oferta_por_categoria_distritos` | Consolidação e oferta para todos os tipos de estabelecimentos |
| `008` | `mart.buscar_concorrentes(...)` | Busca espacial por latitude, longitude, raio, categoria e confiança |
| `009` | `core.renda_distritos_ibge`; `mart.perfil_socioeconomico_distritos`; `mart.perfil_comercial_categorias` | Integra renda, IPVS e comércio |
| `010` | `mart.referencia_oferta_municipal_categorias`; `mart.comparar_oferta_comercial(...)` | Compara oferta por habitante com a referência municipal |

As migrações anteriores produziram as tabelas de ingestão e as geometrias. Consultar `sql/migrations/` para o DDL completo.

## 6. Cobertura comercial consolidada

{_markdown(categorias, [('nivel_categoria','Nível',None),('categorias','Categorias',0),('combinacoes','Combinações distrito/categoria',0),('pontos','Pontos contabilizados',0)])}

**Atenção:** as classificações básica e taxonomia contam os mesmos pontos sob dois esquemas diferentes. Não se deve somar os totais como se fossem estabelecimentos distintos.

### Categorias básicas mais presentes

{_markdown(ranking, [('categoria','Categoria',None),('pontos','Pontos mapeados',0)])}

## 7. Comparações reproduzidas das migrações

### 7.1 Água Rasa, Itaquera e Moema — três atividades

Esta comparação demonstra que a mesma estrutura atende academias (`taxonomia=gym`), restaurantes (`basica=restaurant`) e serviços de beleza (`basica=personal_or_beauty_service`). A densidade corresponde a pontos mapeados por **10 mil residentes**.

{_markdown(comparacao, [('distrito','Distrito',None),('categoria','Categoria',None),('populacao','População',0),('renda','Renda V06004 (R$)',2),('ipvs_pct','IPVS alta/muito alta (%)',2),('pontos','Pontos',0),('alta_confianca','Confiança ≥ 0,7',0),('densidade','Por 10 mil hab.',2)])}

### 7.2 Restaurantes — menor densidade, mínimo de 30 mil residentes

**Razão versus município:** densidade distrital dividida pela densidade municipal da mesma categoria; 0,40 significa 40% da oferta mapeada por residente na referência municipal, e não probabilidade de sucesso ou lucro.

{_markdown(restaurantes, [('distrito','Distrito',None),('populacao','População',0),('pontos','Restaurantes',0),('densidade','Por 10 mil',2),('media_municipal','Média municipal',2),('razao','Razão',3)])}

### 7.3 Academias — apenas confiança ≥ 0,7

{_markdown(academias, [('distrito','Distrito',None),('populacao','População',0),('pontos','Academias ≥ 0,7',0),('densidade','Por 10 mil',2),('razao','Razão',3)])}

### 7.4 Beleza e estética — oferta, renda e vulnerabilidade

{_markdown(beleza, [('distrito','Distrito',None),('populacao','População',0),('renda','Renda V06004 (R$)',2),('ipvs_pct','IPVS alta/muito alta (%)',2),('pontos','Pontos',0),('alta_confianca','Confiança ≥ 0,7',0),('densidade','Por 10 mil',2),('razao','Razão',3)])}

Essas tabelas são **evidências de validação funcional**, não análises causais ou recomendações finais. Os EDAs posteriores investigarão distribuições, cobertura, vieses e relações entre variáveis.

## 8. Distribuição dos grupos IPVS

{_markdown(ipvs, [('grupo_ipvs','Grupo',None),('distritos','Distritos',0),('pessoas','Pessoas',0),('domicilios','Domicílios',0)])}

A base IPVS cobre {_fmt(distritos['pessoas_classificadas_ipvs'].sum())} pessoas classificadas, enquanto os setores censitários integram {_fmt(distritos['populacao_censo_2022'].sum())} moradores. Os denominadores não são intercambiáveis.

## 9. ObservaSampa — séries históricas selecionadas

{_markdown(series, [('codigo','Código',None),('descricao','Indicador',None),('ano','Ano mais recente disponível',0)])}

Foram selecionadas **quatro séries de contagem**, com 16 períodos por série e 96 distritos por período, perfazendo {_fmt(len(observasampa))} registros. O snapshot `distritos_eda_ml.parquet` recebe o último ano efetivamente disponível de cada série, acompanhado por `ano_*` para explicitar a referência temporal.

## 10. Limitações metodológicas

- **Subcobertura:** poucos POIs não comprovam ausência real de estabelecimentos; há negócios informais, atualizações e possíveis omissões.
- **Confiança:** o atributo de confiança do Overture não é certificado de operação atual.
- **Tempo:** Censo, IPVS, ObservaSampa e Overture não descrevem necessariamente o mesmo ano.
- **Renda:** `V06004` é rendimento nominal médio mensal do responsável com rendimento, não renda per capita nem faturamento comercial.
- **IPVS:** o percentual usa somente a população classificada pelo índice; vulnerabilidade não deve ser critério automático de exclusão de territórios.
- **População residente:** densidade comercial por habitantes não captura fluxo pendular, turismo, transporte, aluguel ou poder de compra dos visitantes.
- **Receita Federal:** o cadastro de CNPJs não foi conciliado individualmente com os pontos do Overture.
- **Machine Learning:** não há variável-alvo validada de lucro, sucesso, fechamento ou demanda; clustering de regiões pode ser exploratório, mas não previsão de faturamento.
- **Duplicações:** a regra de consolidação agrupa possíveis duplicatas e pode conter casos ambíguos.
- **Taxonomias:** não somar pontos de categoria básica com pontos da taxonomia.

## 11. Entregáveis para EDA e ML

| Arquivo | Conteúdo | Quantidade de linhas |
| --- | --- | --- |
| `data/exports/etl_v1/distritos_eda_ml.parquet` | Perfil distrital e quatro indicadores econômicos | {_fmt(len(distritos))} |
| `data/exports/etl_v1/oferta_categorias.parquet` | Oferta por categoria × distrito | {_fmt(len(ofertas))} |
| `data/exports/etl_v1/observasampa_economia_historico.parquet` | Séries econômicas | {_fmt(len(observasampa))} |
| `data/exports/etl_v1/manifesto.json` | Linhas, hashes SHA-256 e anos das séries | 1 |

**Como reproduzir**, a partir da raiz do repositório:

```bash
python -m py_compile src/citizentech/etl/fechar_etl.py
python -u src/citizentech/etl/fechar_etl.py
```

O processo consulta o PostgreSQL, valida os dados e atualiza os arquivos exportados; não recarrega tabelas `core`. Os hashes do manifesto permitem conferir a identidade exata dos snapshots.

## 12. Próximas fases

1. **EDA:** distribuições, séries temporais, mapas, correlações e análise da cobertura dos dados.
2. **Features para ML:** selecionar atributos, avaliar escalas, valores faltantes e diferenças temporais.
3. **Clustering:** identificar perfis de distritos e avaliar qualidade, estabilidade e interpretabilidade de agrupamentos.
4. **Aplicação Apoket:** selecionar local e atividade econômica, consultar concorrentes e apresentar evidências transparentes.
"""
    destino.write_text(texto, encoding="utf-8")
    return destino


# ============================================================
# Pipeline de fechamento: valida, extrai, exporta e documenta
# ============================================================
import hashlib
import json
import re
import subprocess
from decimal import Decimal, InvalidOperation
from io import StringIO

ROOT = Path(__file__).resolve().parents[3]
SAIDA = ROOT / "data/exports/etl_v1"

INDICADORES = {
    "773": "estabelecimentos_formais_total",
    "776": "estabelecimentos_formais_comercio",
    "781": "empregos_formais_comercio",
    "782": "empregos_formais_total",
}
ESPERADO = {
    "distritos": 96, "setores": 27301, "ipvs": 576,
    "observasampa": 295948, "receita": 2760370,
    "overture": 483495, "consolidados": 483250,
    "renda": 96, "ofertas": 148704, "populacao": 11451999,
}


def consultar(sql):
    sql = sql.strip().rstrip(";")
    if not sql.lower().startswith(("select", "with")):
        raise ValueError("Fechamento aceita somente consultas SELECT/WITH")
    comando = f"COPY ({sql}) TO STDOUT WITH (FORMAT CSV, HEADER TRUE)"
    resultado = subprocess.run(
        ["docker", "exec", "-i", "apoket-db", "psql", "-U", "apoket",
         "-d", "apoket", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-c", comando],
        capture_output=True, text=True, encoding="utf-8",
    )
    if resultado.returncode != 0:
        raise RuntimeError(f"PostgreSQL falhou:\n{resultado.stderr}\nSQL:\n{sql}")
    return pd.read_csv(StringIO(resultado.stdout), dtype={
        "cd_dist": "string", "codigo_indicador": "string",
        "periodo": "string", "valor_original": "string",
    })


def exigir(condicao, mensagem):
    if not condicao:
        raise RuntimeError(f"[FALHA] {mensagem}")


def converter_contagem(valor):
    if pd.isna(valor):
        raise ValueError("Contagem do ObservaSampa ausente")
    texto = str(valor).strip().replace(" ", "").replace("\u00a0", "")
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?", texto):
        raise ValueError(f"Formato nao reconhecido: {valor!r}")
    try:
        numero = Decimal(texto.replace(".", "").replace(",", "."))
    except InvalidOperation as exc:
        raise ValueError(f"Contagem invalida: {valor!r}") from exc
    if not numero.is_finite() or numero < 0 or numero != numero.to_integral_value():
        raise ValueError(f"Contagem invalida/fracionaria: {valor!r}")
    return int(numero)


def hash_arquivo(caminho):
    hash_obj = hashlib.sha256()
    with caminho.open("rb") as entrada:
        for bloco in iter(lambda: entrada.read(1024 * 1024), b""):
            hash_obj.update(bloco)
    return hash_obj.hexdigest()


def executar():
    print("\n=== APOKET | FECHAMENTO DETALHADO ETL v1 ===", flush=True)
    print("[1/5] Auditoria de tabelas...", flush=True)
    auditoria = consultar("""
        SELECT
          (SELECT COUNT(*) FROM core.distritos) AS distritos,
          (SELECT COUNT(*) FROM core.setores_ibge) AS setores,
          (SELECT COUNT(*) FROM core.ipvs_grupos) AS ipvs,
          (SELECT COUNT(*) FROM core.observasampa_observacoes) AS observasampa,
          (SELECT COUNT(*) FROM core.estabelecimentos_receita) AS receita,
          (SELECT COUNT(*) FROM core.pontos_overture) AS overture,
          (SELECT COUNT(*) FROM mart.pontos_overture_consolidados) AS consolidados,
          (SELECT COUNT(*) FROM core.renda_distritos_ibge) AS renda,
          (SELECT COUNT(*) FROM mart.perfil_comercial_categorias) AS ofertas,
          (SELECT SUM(populacao) FROM core.setores_ibge) AS populacao
    """)
    for campo, esperado in ESPERADO.items():
        obtido = int(auditoria.iloc[0][campo])
        exigir(obtido == esperado, f"{campo}: esperado {esperado}, encontrado {obtido}")
        print(f"  [OK] {campo}: {_fmt(obtido)}", flush=True)

    print("[2/5] Extraindo snapshots distritais...", flush=True)
    distritos = consultar("SELECT * FROM mart.perfil_socioeconomico_distritos ORDER BY cd_dist")
    ofertas = consultar("""
        SELECT * FROM mart.perfil_comercial_categorias
        ORDER BY cd_dist, nivel_categoria, categoria
    """)
    exigir(len(distritos) == 96 and distritos.cd_dist.nunique() == 96,
           "Quantidade ou identificadores distritais invalidos")
    exigir(len(ofertas) == 148704, "Quantidade de combinacoes de oferta divergente")
    exigir(not ofertas.duplicated(["cd_dist", "nivel_categoria", "categoria"]).any(),
           "Duplicacoes nas combinacoes de oferta")
    totais = ofertas.groupby("nivel_categoria")["pontos_mapeados"].sum()
    exigir(set(totais.index) == {"basica", "taxonomia"} and
           all(int(v) == 483250 for v in totais), "Contagem de pontos por categoria divergente")
    exigir(int(distritos.populacao_censo_2022.sum()) == 11451999,
           "Populacao censitaria divergente")
    exigir(int(distritos.pessoas_classificadas_ipvs.sum()) == 11341162,
           "Populacao IPVS divergente")
    exigir(int(distritos.renda_media_responsavel_2022.notna().sum()) == 96,
           "Nem todos os distritos possuem renda")

    print("[3/5] Conferindo series do ObservaSampa...", flush=True)
    observasampa = consultar("""
        SELECT cd_dist, codigo_indicador, nome_indicador, periodo, valor_original
        FROM core.observasampa_observacoes
        WHERE fonte = 'indicadores'
          AND codigo_indicador IN ('773','776','781','782')
        ORDER BY codigo_indicador, periodo, cd_dist
    """)
    exigir(len(observasampa) == 6144, "Quantidade esperada de registros: 6144")
    exigir(not observasampa.duplicated(["cd_dist", "codigo_indicador", "periodo"]).any(),
           "ObservaSampa possui duplicacoes")
    cobertura = observasampa.groupby(
        ["codigo_indicador", "periodo"]
    )["cd_dist"].nunique()
    exigir(len(cobertura) == 64 and (cobertura == 96).all(),
           "Series ObservaSampa nao cobrem 96 distritos em 16 periodos cada")
    observasampa["valor"] = observasampa.valor_original.map(converter_contagem)
    observasampa["periodo"] = observasampa.periodo.astype(int)
    anos = {}
    for codigo, nome in INDICADORES.items():
        fatia = observasampa[observasampa.codigo_indicador == codigo]
        ano = int(fatia.periodo.max())
        anos[codigo] = ano
        ultimo = fatia.loc[fatia.periodo == ano, ["cd_dist", "valor"]].rename(
            columns={"valor": nome})
        exigir(len(ultimo) == 96 and ultimo[nome].nunique() > 1,
               f"Indicador {codigo} com cobertura/variacao invalida")
        distritos = distritos.merge(ultimo, on="cd_dist", how="left", validate="one_to_one")
        exigir(distritos[nome].notna().all(), f"Indicador {codigo} sem valores")
        distritos[f"ano_{nome}"] = ano
        print(f"  [OK] {codigo}: {nome}, ano {ano}", flush=True)

    print("[4/5] Exportando Parquets e manifesto...", flush=True)
    SAIDA.mkdir(parents=True, exist_ok=True)
    arquivos = {
        "distritos_eda_ml.parquet": distritos,
        "oferta_categorias.parquet": ofertas,
        "observasampa_economia_historico.parquet": observasampa,
    }
    manifesto = {
        "projeto": "Apoket", "versao": "etl_v1",
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(),
        "auditoria": {c: int(auditoria.iloc[0][c]) for c in ESPERADO},
        "anos_observasampa": anos, "arquivos": {},
    }
    for nome, dados in arquivos.items():
        destino = SAIDA / nome
        dados.to_parquet(destino, index=False)
        manifesto["arquivos"][nome] = {
            "linhas": len(dados), "colunas": len(dados.columns),
            "sha256": hash_arquivo(destino),
        }
        print(f"  [OK] {nome}: {_fmt(len(dados))} linhas", flush=True)
    (SAIDA / "manifesto.json").write_text(
        json.dumps(manifesto, indent=2, ensure_ascii=False), encoding="utf-8")

    print("[5/5] Gerando documentacao tecnica com tabelas reais...", flush=True)
    relatorio = gerar_relatorio(
        consultar, auditoria, distritos, ofertas, observasampa,
        anos, arquivos, manifesto, ROOT,
    )
    print(f"  [OK] {relatorio}", flush=True)
    print("\nETL FINALIZADO COM SUCESSO!", flush=True)


if __name__ == "__main__":
    executar()
