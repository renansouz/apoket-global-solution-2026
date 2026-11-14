
-- ============================================================
-- APOKET | MIGRACAO 010
-- Diagnostico de oferta comercial por categoria
--
-- Base: IBGE 2022 + IPVS + Overture consolidado
-- Nao altera os dados originais.
-- ============================================================

BEGIN;

-- ============================================================
-- 1. REFERENCIA MUNICIPAL POR CATEGORIA
-- ============================================================

CREATE OR REPLACE VIEW
mart.referencia_oferta_municipal_categorias AS

SELECT
    nivel_categoria,
    categoria,

    COUNT(*) AS distritos,

    SUM(populacao_censo_2022)
        AS populacao_municipal,

    SUM(pontos_mapeados)::bigint
        AS pontos_municipio,

    SUM(pontos_confianca_alta)::bigint
        AS pontos_alta_confianca_municipio,

    ROUND(
        10000.0 * SUM(pontos_mapeados)
        / NULLIF(SUM(populacao_censo_2022), 0),
        2
    ) AS oferta_municipal_por_10mil,

    ROUND(
        10000.0 * SUM(pontos_confianca_alta)
        / NULLIF(SUM(populacao_censo_2022), 0),
        2
    ) AS oferta_alta_confianca_por_10mil

FROM mart.perfil_comercial_categorias

GROUP BY nivel_categoria, categoria;


-- ============================================================
-- 2. FUNCAO GENERICA DE COMPARACAO
-- ============================================================

CREATE OR REPLACE FUNCTION mart.comparar_oferta_comercial(
    p_nivel_categoria TEXT,
    p_categoria TEXT,
    p_populacao_minima BIGINT DEFAULT 30000,
    p_apenas_alta_confianca BOOLEAN DEFAULT FALSE,
    p_limite INTEGER DEFAULT 15
)

RETURNS TABLE (
    cd_dist VARCHAR(9),
    distrito TEXT,
    populacao NUMERIC,
    renda_media_responsavel NUMERIC,
    ipvs_alta_muito_alta_pct NUMERIC,
    pontos_total_local BIGINT,
    pontos_alta_confianca_local BIGINT,
    pontos_considerados BIGINT,
    oferta_por_10mil NUMERIC,
    media_municipal_por_10mil NUMERIC,
    razao_vs_media_municipal NUMERIC,
    pontos_categoria_municipio BIGINT,
    pct_confianca_alta_local NUMERIC,
    observacao TEXT
)

LANGUAGE plpgsql
STABLE

AS $func$

DECLARE
    v_nivel TEXT;
    v_categoria TEXT;
    v_somente_alta BOOLEAN;

BEGIN

    v_nivel := LOWER(BTRIM(p_nivel_categoria));
    v_categoria := BTRIM(p_categoria);

    v_somente_alta := COALESCE(
        p_apenas_alta_confianca,
        FALSE
    );

    -- --------------------------------------------------------
    -- VALIDAR PARAMETROS
    -- --------------------------------------------------------

    IF v_nivel IS NULL
       OR v_nivel NOT IN ('basica', 'taxonomia')
    THEN
        RAISE EXCEPTION
            'Nivel deve ser basica ou taxonomia';
    END IF;

    IF NULLIF(v_categoria, '') IS NULL THEN
        RAISE EXCEPTION
            'Categoria nao pode ser vazia';
    END IF;

    IF p_populacao_minima IS NULL
       OR p_populacao_minima < 0
    THEN
        RAISE EXCEPTION
            'Populacao minima deve ser >= 0';
    END IF;

    IF p_limite IS NULL
       OR p_limite NOT BETWEEN 1 AND 96
    THEN
        RAISE EXCEPTION
            'Limite deve estar entre 1 e 96';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM mart.referencia_oferta_municipal_categorias r
        WHERE r.nivel_categoria = v_nivel
          AND r.categoria = v_categoria
    ) THEN
        RAISE EXCEPTION
            'Categoria nao encontrada: % / %',
            v_nivel,
            v_categoria;
    END IF;

    -- --------------------------------------------------------
    -- COMPARAR DISTRITOS
    -- --------------------------------------------------------

    RETURN QUERY

    WITH base AS (
        SELECT
            p.cd_dist,
            p.nm_dist,

            p.populacao_censo_2022,
            p.renda_media_responsavel_2022,
            p.pct_ipvs_alta_muito_alta,

            p.pontos_mapeados,
            p.pontos_confianca_alta,

            r.populacao_municipal,

            CASE
                WHEN v_somente_alta
                THEN p.pontos_confianca_alta
                ELSE p.pontos_mapeados
            END::bigint AS qtd_considerada,

            CASE
                WHEN v_somente_alta
                THEN r.pontos_alta_confianca_municipio
                ELSE r.pontos_municipio
            END::bigint AS qtd_municipal

        FROM mart.perfil_comercial_categorias p

        JOIN mart.referencia_oferta_municipal_categorias r
            ON r.nivel_categoria = p.nivel_categoria
           AND r.categoria = p.categoria

        WHERE p.nivel_categoria = v_nivel
          AND p.categoria = v_categoria

          AND p.populacao_censo_2022
              >= p_populacao_minima
    )

    SELECT
        b.cd_dist,
        b.nm_dist::text,

        b.populacao_censo_2022::numeric,
        b.renda_media_responsavel_2022::numeric,
        b.pct_ipvs_alta_muito_alta::numeric,

        b.pontos_mapeados::bigint,
        b.pontos_confianca_alta::bigint,
        b.qtd_considerada,

        ROUND(
            10000.0 * b.qtd_considerada
            / NULLIF(b.populacao_censo_2022, 0),
            2
        ),

        ROUND(
            10000.0 * b.qtd_municipal
            / NULLIF(b.populacao_municipal, 0),
            2
        ),

        ROUND(
            (
                b.qtd_considerada::numeric
                * b.populacao_municipal
            )
            /
            NULLIF(
                b.qtd_municipal::numeric
                * b.populacao_censo_2022,
                0
            ),
            3
        ),

        b.qtd_municipal,

        ROUND(
            100.0 * b.pontos_confianca_alta
            / NULLIF(b.pontos_mapeados, 0),
            2
        ),

        CASE
            WHEN b.qtd_municipal < 30
            THEN 'Categoria com poucos pontos no municipio'

            WHEN b.qtd_considerada = 0
            THEN 'Nenhum ponto mapeado com o filtro'

            ELSE 'Comparacao descritiva de oferta'
        END::text

    FROM base b

    ORDER BY
        (
            10000.0 * b.qtd_considerada
            / NULLIF(b.populacao_censo_2022, 0)
        ) ASC NULLS LAST,
        b.populacao_censo_2022 DESC,
        b.nm_dist ASC

    LIMIT p_limite;

END;

$func$;

COMMIT;

-- ============================================================
-- 3. CONFERENCIA DOS OBJETOS
-- ============================================================

SELECT
    nivel_categoria,
    COUNT(*) AS categorias,
    COUNT(*) FILTER (
        WHERE distritos <> 96
    ) AS categorias_com_distritos_incompletos,
    SUM(pontos_municipio) AS pontos
FROM mart.referencia_oferta_municipal_categorias
GROUP BY nivel_categoria
ORDER BY nivel_categoria;
