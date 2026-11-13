
-- ============================================================
-- APOKET - INDICADORES GERAIS DE OFERTA
-- Todas as categorias Overture
-- Censo IBGE 2022 + Overture Places
-- ============================================================

BEGIN;

-- ============================================================
-- 1. PONTOS CONSOLIDADOS
-- ============================================================
-- Mantém core.pontos_overture intacta.
--
-- Possíveis duplicações:
-- mesmo nome normalizado
-- mesmas coordenadas exatas
-- mesma categoria básica
-- mesma taxonomia
--
-- Categorias diferentes não são unificadas.
-- Dados sem nome usam o ID como identificador.
-- ============================================================

CREATE MATERIALIZED VIEW IF NOT EXISTS
mart.pontos_overture_consolidados AS

WITH classificados AS (
    SELECT
        p.id,
        p.cd_dist,
        p.nome,
        p.categoria_basica,
        p.categoria_taxonomia,
        p.confianca,
        p.situacao_operacional,
        p.versao,
        p.geom,

        COUNT(*) OVER (
            PARTITION BY
                COALESCE(
                    NULLIF(
                        LOWER(
                            REGEXP_REPLACE(
                                BTRIM(p.nome),
                                '[[:space:]]+',
                                ' ',
                                'g'
                            )
                        ),
                        ''
                    ),
                    p.id
                ),
                ST_X(p.geom),
                ST_Y(p.geom),
                COALESCE(p.categoria_basica, ''),
                COALESCE(p.categoria_taxonomia, '')
        ) AS qtd_registros_grupo,

        ROW_NUMBER() OVER (
            PARTITION BY
                COALESCE(
                    NULLIF(
                        LOWER(
                            REGEXP_REPLACE(
                                BTRIM(p.nome),
                                '[[:space:]]+',
                                ' ',
                                'g'
                            )
                        ),
                        ''
                    ),
                    p.id
                ),
                ST_X(p.geom),
                ST_Y(p.geom),
                COALESCE(p.categoria_basica, ''),
                COALESCE(p.categoria_taxonomia, '')

            ORDER BY
                p.confianca DESC NULLS LAST,
                p.versao DESC NULLS LAST,
                p.id ASC
        ) AS posicao

    FROM core.pontos_overture p
    WHERE p.cd_dist IS NOT NULL
)

SELECT
    id,
    cd_dist,
    nome,
    categoria_basica,
    categoria_taxonomia,
    confianca,
    situacao_operacional,
    versao,
    geom,
    qtd_registros_grupo
FROM classificados
WHERE posicao = 1;

CREATE UNIQUE INDEX IF NOT EXISTS
idx_mart_overture_id
ON mart.pontos_overture_consolidados (id);

CREATE INDEX IF NOT EXISTS
idx_mart_overture_distrito_basica
ON mart.pontos_overture_consolidados
(cd_dist, categoria_basica);

CREATE INDEX IF NOT EXISTS
idx_mart_overture_distrito_taxonomia
ON mart.pontos_overture_consolidados
(cd_dist, categoria_taxonomia);

CREATE INDEX IF NOT EXISTS
idx_mart_overture_geom
ON mart.pontos_overture_consolidados
USING GIST (geom);


-- ============================================================
-- 2. INDICADORES GERAIS POR DISTRITO
-- ============================================================

CREATE OR REPLACE VIEW
mart.indicadores_oferta_geral_distritos AS

WITH demografia AS (
    SELECT
        cd_dist,
        COUNT(*) AS setores,
        SUM(populacao) AS populacao,
        SUM(domicilios) AS domicilios
    FROM core.setores_ibge
    GROUP BY cd_dist
),

oferta AS (
    SELECT
        cd_dist,
        COUNT(*) AS pontos_mapeados,

        COUNT(*) FILTER (
            WHERE confianca >= 0.7
        ) AS pontos_confianca_alta,

        COUNT(*) FILTER (
            WHERE confianca < 0.5
        ) AS pontos_confianca_baixa,

        COUNT(*) FILTER (
            WHERE situacao_operacional IS NULL
        ) AS situacao_desconhecida

    FROM mart.pontos_overture_consolidados
    GROUP BY cd_dist
)

SELECT
    d.cd_dist,
    d.nm_dist,

    COALESCE(demo.setores, 0) AS setores,
    demo.populacao,
    demo.domicilios,

    COALESCE(o.pontos_mapeados, 0)
        AS pontos_mapeados,

    COALESCE(o.pontos_confianca_alta, 0)
        AS pontos_confianca_alta,

    COALESCE(o.pontos_confianca_baixa, 0)
        AS pontos_confianca_baixa,

    COALESCE(o.situacao_desconhecida, 0)
        AS situacao_desconhecida,

    ROUND(
        10000.0 * COALESCE(o.pontos_mapeados, 0)
        / NULLIF(demo.populacao, 0),
        2
    ) AS pontos_por_10mil_habitantes

FROM core.distritos d

LEFT JOIN demografia demo
    ON demo.cd_dist = d.cd_dist

LEFT JOIN oferta o
    ON o.cd_dist = d.cd_dist;


-- ============================================================
-- 3. INDICADORES POR CATEGORIA E DISTRITO
-- ============================================================
-- nivel_categoria:
--   basica   = basic_category
--   taxonomia = taxonomy.primary
--
-- Inclui todas as categorias encontradas.
-- Inclui os distritos com ZERO pontos na categoria.
-- Categoria ausente aparece como '(sem categoria)'.
--
-- Cada nível é uma classificação separada.
-- Não somar os dois níveis entre si.
-- ============================================================

CREATE OR REPLACE VIEW
mart.indicadores_oferta_por_categoria_distritos AS

WITH demografia AS (
    SELECT
        cd_dist,
        SUM(populacao) AS populacao,
        SUM(domicilios) AS domicilios
    FROM core.setores_ibge
    GROUP BY cd_dist
),

categorias AS (
    SELECT DISTINCT
        'basica'::text AS nivel_categoria,
        COALESCE(
            NULLIF(categoria_basica, ''),
            '(sem categoria)'
        ) AS categoria
    FROM mart.pontos_overture_consolidados

    UNION

    SELECT DISTINCT
        'taxonomia'::text AS nivel_categoria,
        COALESCE(
            NULLIF(categoria_taxonomia, ''),
            '(sem categoria)'
        ) AS categoria
    FROM mart.pontos_overture_consolidados
),

oferta AS (
    SELECT
        cd_dist,
        'basica'::text AS nivel_categoria,

        COALESCE(
            NULLIF(categoria_basica, ''),
            '(sem categoria)'
        ) AS categoria,

        COUNT(*) AS pontos_mapeados,

        COUNT(*) FILTER (
            WHERE confianca >= 0.7
        ) AS pontos_confianca_alta,

        COUNT(*) FILTER (
            WHERE confianca < 0.5
        ) AS pontos_confianca_baixa

    FROM mart.pontos_overture_consolidados

    GROUP BY
        cd_dist,
        COALESCE(
            NULLIF(categoria_basica, ''),
            '(sem categoria)'
        )

    UNION ALL

    SELECT
        cd_dist,
        'taxonomia'::text AS nivel_categoria,

        COALESCE(
            NULLIF(categoria_taxonomia, ''),
            '(sem categoria)'
        ) AS categoria,

        COUNT(*) AS pontos_mapeados,

        COUNT(*) FILTER (
            WHERE confianca >= 0.7
        ) AS pontos_confianca_alta,

        COUNT(*) FILTER (
            WHERE confianca < 0.5
        ) AS pontos_confianca_baixa

    FROM mart.pontos_overture_consolidados

    GROUP BY
        cd_dist,
        COALESCE(
            NULLIF(categoria_taxonomia, ''),
            '(sem categoria)'
        )
)

SELECT
    d.cd_dist,
    d.nm_dist,

    c.nivel_categoria,
    c.categoria,

    demo.populacao,
    demo.domicilios,

    COALESCE(o.pontos_mapeados, 0)
        AS pontos_mapeados,

    COALESCE(o.pontos_confianca_alta, 0)
        AS pontos_confianca_alta,

    COALESCE(o.pontos_confianca_baixa, 0)
        AS pontos_confianca_baixa,

    ROUND(
        10000.0 *
        COALESCE(o.pontos_mapeados, 0)
        / NULLIF(demo.populacao, 0),
        2
    ) AS pontos_por_10mil_habitantes,

    ROUND(
        10000.0 *
        COALESCE(o.pontos_confianca_alta, 0)
        / NULLIF(demo.populacao, 0),
        2
    ) AS pontos_alta_confianca_por_10mil

FROM core.distritos d

CROSS JOIN categorias c

LEFT JOIN demografia demo
    ON demo.cd_dist = d.cd_dist

LEFT JOIN oferta o
    ON o.cd_dist = d.cd_dist
   AND o.nivel_categoria = c.nivel_categoria
   AND o.categoria = c.categoria;

COMMIT;

-- ============================================================
-- 4. RESUMO DA MIGRACAO
-- ============================================================

SELECT
    COUNT(*) AS pontos_originais
FROM core.pontos_overture;

SELECT
    COUNT(*) AS pontos_consolidados
FROM mart.pontos_overture_consolidados;

SELECT
    COUNT(*) AS distritos
FROM mart.indicadores_oferta_geral_distritos;
