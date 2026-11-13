
-- APOKET | 005 - Geometrias dos setores IBGE
-- Preserva os 27.301 setores já carregados.

BEGIN;

ALTER TABLE core.setores_ibge
ADD COLUMN IF NOT EXISTS geom
    geometry(MultiPolygon, 4674);

CREATE INDEX IF NOT EXISTS idx_setores_ibge_geom
ON core.setores_ibge
USING GIST (geom);

COMMIT;
