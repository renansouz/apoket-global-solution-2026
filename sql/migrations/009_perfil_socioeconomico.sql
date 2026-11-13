
-- ============================================================
-- APOKET | MIGRACAO 009
-- Perfil socioeconomico geral dos distritos
--
-- IBGE Censo 2022 + IPVS 2022 + Overture
-- Todas as categorias comerciais
-- ============================================================

BEGIN;

-- 1. TABELA PARA RENDA OFICIAL DO IBGE

CREATE TABLE IF NOT EXISTS
core.renda_distritos_ibge (
    cd_dist VARCHAR(9) PRIMARY KEY
        REFERENCES core.distritos(cd_dist),

    renda_media_responsavel NUMERIC(14,2)
        CHECK (
            renda_media_responsavel IS NULL
            OR renda_media_responsavel >= 0
        ),

    ano_referencia SMALLINT NOT NULL
        DEFAULT 2022
        CHECK (ano_referencia = 2022),

    variavel_origem TEXT NOT NULL
        DEFAULT 'V06004'
        CHECK (variavel_origem = 'V06004'),

    carregado_em TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP
);

-- 2. PERFIL SOCIOECONOMICO POR DISTRITO

CREATE OR REPLACE VIEW
mart.perfil_socioeconomico_distritos AS

WITH demografia AS (
    SELECT
        cd_dist,
        COUNT(*) AS setores,
        SUM(populacao) AS populacao,
        SUM(domicilios) AS domicilios
    FROM core.setores_ibge
    GROUP BY cd_dist
),

vulnerabilidade AS (
    SELECT
        cd_dist,

        COUNT(*) AS grupos_ipvs,
        SUM(n_pessoas) AS pessoas_classificadas_ipvs,
        SUM(n_domicilios) AS domicilios_classificados_ipvs,

        COALESCE(
            SUM(n_pessoas) FILTER (
                WHERE BTRIM(grupo_ipvs) IN (
                    'Alta Vulnerabilidade',
                    'Muito Alta Vulnerabilidade'
                )
            ),
            0
        ) AS pessoas_alta_muito_alta,

        COALESCE(
            SUM(n_pessoas) FILTER (
                WHERE BTRIM(grupo_ipvs) IN (
                    'Média Vulnerabilidade',
                    'Alta Vulnerabilidade',
                    'Muito Alta Vulnerabilidade'
                )
            ),
            0
        ) AS pessoas_media_alta_muito_alta

    FROM core.ipvs_grupos
    GROUP BY cd_dist
)

SELECT
    d.cd_dist,
    d.nm_dist,

    demo.setores,
    demo.populacao AS populacao_censo_2022,
    demo.domicilios AS domicilios_censo_2022,

    r.renda_media_responsavel
        AS renda_media_responsavel_2022,

    v.grupos_ipvs,
    v.pessoas_classificadas_ipvs,
    v.domicilios_classificados_ipvs,

    v.pessoas_alta_muito_alta,
    v.pessoas_media_alta_muito_alta,

    ROUND(
        100.0 * v.pessoas_alta_muito_alta
        / NULLIF(v.pessoas_classificadas_ipvs, 0),
        2
    ) AS pct_ipvs_alta_muito_alta,

    ROUND(
        100.0 * v.pessoas_media_alta_muito_alta
        / NULLIF(v.pessoas_classificadas_ipvs, 0),
        2
    ) AS pct_ipvs_media_alta_muito_alta,

    COALESCE(o.pontos_mapeados, 0)
        AS pontos_comerciais_mapeados,

    COALESCE(o.pontos_confianca_alta, 0)
        AS pontos_comerciais_confianca_alta

FROM core.distritos d

LEFT JOIN demografia demo
    ON demo.cd_dist = d.cd_dist

LEFT JOIN core.renda_distritos_ibge r
    ON r.cd_dist = d.cd_dist

LEFT JOIN vulnerabilidade v
    ON v.cd_dist = d.cd_dist

LEFT JOIN mart.indicadores_oferta_geral_distritos o
    ON o.cd_dist = d.cd_dist;


-- 3. PERFIL SOCIOECONOMICO POR CATEGORIA COMERCIAL

CREATE OR REPLACE VIEW
mart.perfil_comercial_categorias AS

SELECT
    c.cd_dist,
    c.nm_dist,

    c.nivel_categoria,
    c.categoria,

    s.populacao_censo_2022,
    s.domicilios_censo_2022,
    s.renda_media_responsavel_2022,

    s.pessoas_classificadas_ipvs,
    s.pct_ipvs_alta_muito_alta,
    s.pct_ipvs_media_alta_muito_alta,

    c.pontos_mapeados,
    c.pontos_confianca_alta,
    c.pontos_confianca_baixa,

    c.pontos_por_10mil_habitantes,
    c.pontos_alta_confianca_por_10mil

FROM mart.indicadores_oferta_por_categoria_distritos c

JOIN mart.perfil_socioeconomico_distritos s
    ON s.cd_dist = c.cd_dist;

COMMIT;

-- Conferencia inicial

SELECT
    COUNT(*) AS distritos,
    COUNT(*) FILTER (
        WHERE grupos_ipvs = 6
    ) AS distritos_com_6_grupos,
    COUNT(renda_media_responsavel_2022)
        AS distritos_com_renda
FROM mart.perfil_socioeconomico_distritos;
