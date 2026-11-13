
BEGIN;

CREATE TABLE IF NOT EXISTS core.pontos_overture (
    id TEXT PRIMARY KEY,

    cd_dist VARCHAR(9)
        REFERENCES core.distritos(cd_dist),

    qtd_distritos SMALLINT NOT NULL
        CHECK (qtd_distritos >= 1),

    nome TEXT,
    categoria_basica TEXT,
    categoria_taxonomia TEXT,

    confianca DOUBLE PRECISION
        CHECK (
            confianca IS NULL
            OR confianca BETWEEN 0 AND 1
        ),

    situacao_operacional TEXT,
    versao INTEGER,

    nomes JSONB,
    taxonomia JSONB,
    marca JSONB,
    enderecos JSONB,
    contatos JSONB,
    fontes JSONB,

    geom geometry(Point, 4326) NOT NULL,

    carregado_em TIMESTAMPTZ
        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_overture_distrito
    CHECK (
        (qtd_distritos = 1 AND cd_dist IS NOT NULL)
        OR
        (qtd_distritos > 1 AND cd_dist IS NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_overture_geom
ON core.pontos_overture
USING GIST (geom);

CREATE INDEX IF NOT EXISTS idx_overture_distrito
ON core.pontos_overture (cd_dist);

CREATE INDEX IF NOT EXISTS idx_overture_categoria
ON core.pontos_overture (categoria_basica);

CREATE INDEX IF NOT EXISTS idx_overture_taxonomia
ON core.pontos_overture (categoria_taxonomia);

COMMIT;
