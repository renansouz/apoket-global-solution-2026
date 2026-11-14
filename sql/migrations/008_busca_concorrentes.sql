
-- ============================================================
-- APOKET | MIGRACAO 008
-- Busca generica de concorrentes por distancia
--
-- Funciona com todas as categorias Overture.
-- Nao altera os dados originais.
-- ============================================================

BEGIN;

-- ------------------------------------------------------------
-- 1. INDICES PARA BUSCA POR CATEGORIA
-- ------------------------------------------------------------

CREATE INDEX IF NOT EXISTS
idx_mart_overture_categoria_basica
ON mart.pontos_overture_consolidados
(categoria_basica);

CREATE INDEX IF NOT EXISTS
idx_mart_overture_categoria_taxonomia
ON mart.pontos_overture_consolidados
(categoria_taxonomia);

-- Indice espacial para distancias em metros.
-- A geometria original continua no SRID 4326.

CREATE INDEX IF NOT EXISTS
idx_mart_overture_geography
ON mart.pontos_overture_consolidados
USING GIST ((geom::geography));


-- ------------------------------------------------------------
-- 2. FUNCAO GERAL DE BUSCA
-- ------------------------------------------------------------

CREATE OR REPLACE FUNCTION mart.buscar_concorrentes(
    p_longitude DOUBLE PRECISION,
    p_latitude DOUBLE PRECISION,
    p_raio_metros DOUBLE PRECISION,
    p_nivel_categoria TEXT,
    p_categoria TEXT,
    p_confianca_minima DOUBLE PRECISION DEFAULT NULL
)
RETURNS TABLE (
    id TEXT,
    nome TEXT,
    cd_dist VARCHAR(9),
    distrito TEXT,
    categoria_basica TEXT,
    categoria_taxonomia TEXT,
    confianca DOUBLE PRECISION,
    situacao_operacional TEXT,
    distancia_m NUMERIC,
    longitude DOUBLE PRECISION,
    latitude DOUBLE PRECISION,
    qtd_registros_grupo BIGINT
)
LANGUAGE plpgsql
STABLE
AS $func$

DECLARE
    v_referencia GEOGRAPHY;
    v_nivel TEXT;

BEGIN

    -- --------------------------------------------------------
    -- VALIDAR COORDENADAS
    -- --------------------------------------------------------

    IF p_longitude IS NULL
       OR p_longitude NOT BETWEEN -180 AND 180
    THEN
        RAISE EXCEPTION
            'Longitude invalida: %',
            p_longitude;
    END IF;

    IF p_latitude IS NULL
       OR p_latitude NOT BETWEEN -90 AND 90
    THEN
        RAISE EXCEPTION
            'Latitude invalida: %',
            p_latitude;
    END IF;

    -- --------------------------------------------------------
    -- VALIDAR RAIO
    -- --------------------------------------------------------

    IF p_raio_metros IS NULL
       OR p_raio_metros <= 0
       OR p_raio_metros > 50000
    THEN
        RAISE EXCEPTION
            'Raio deve estar entre 0 e 50000 metros';
    END IF;

    -- --------------------------------------------------------
    -- VALIDAR CATEGORIA
    -- --------------------------------------------------------

    v_nivel := LOWER(BTRIM(p_nivel_categoria));

    IF v_nivel IS NULL
       OR v_nivel NOT IN ('basica', 'taxonomia')
    THEN
        RAISE EXCEPTION
            'Nivel deve ser basica ou taxonomia';
    END IF;

    IF NULLIF(BTRIM(p_categoria), '') IS NULL
    THEN
        RAISE EXCEPTION
            'Categoria nao pode ser vazia';
    END IF;

    -- --------------------------------------------------------
    -- VALIDAR CONFIANCA OPCIONAL
    -- --------------------------------------------------------

    IF p_confianca_minima IS NOT NULL
       AND (
           p_confianca_minima < 0
           OR p_confianca_minima > 1
       )
    THEN
        RAISE EXCEPTION
            'Confianca deve estar entre 0 e 1';
    END IF;

    -- --------------------------------------------------------
    -- CONSTRUIR PONTO DE REFERENCIA
    -- --------------------------------------------------------

    v_referencia := ST_SetSRID(
        ST_MakePoint(
            p_longitude,
            p_latitude
        ),
        4326
    )::geography;

    -- --------------------------------------------------------
    -- CONSULTAR PONTOS CONSOLIDADOS
    -- --------------------------------------------------------

    RETURN QUERY

    SELECT
        p.id,
        p.nome,
        p.cd_dist,
        d.nm_dist AS distrito,

        p.categoria_basica,
        p.categoria_taxonomia,
        p.confianca,
        p.situacao_operacional,

        ROUND(
            ST_Distance(
                p.geom::geography,
                v_referencia
            )::numeric,
            2
        ) AS distancia_m,

        ST_X(p.geom) AS longitude,
        ST_Y(p.geom) AS latitude,

        p.qtd_registros_grupo

    FROM mart.pontos_overture_consolidados p

    LEFT JOIN core.distritos d
        ON d.cd_dist = p.cd_dist

    WHERE ST_DWithin(
        p.geom::geography,
        v_referencia,
        p_raio_metros
    )

    AND (
        (
            v_nivel = 'basica'
            AND p.categoria_basica = BTRIM(p_categoria)
        )
        OR
        (
            v_nivel = 'taxonomia'
            AND p.categoria_taxonomia = BTRIM(p_categoria)
        )
    )

    AND (
        p_confianca_minima IS NULL
        OR p.confianca >= p_confianca_minima
    );

END;

$func$;

COMMIT;

-- ------------------------------------------------------------
-- 3. CONFERIR A FUNCAO
-- ------------------------------------------------------------

SELECT
    routine_schema,
    routine_name,
    routine_type
FROM information_schema.routines
WHERE routine_schema = 'mart'
  AND routine_name = 'buscar_concorrentes';
