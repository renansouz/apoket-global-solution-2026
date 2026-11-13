
-- APOKET | 004 - Geometria dos distritos
-- Mantém as 96 linhas já existentes.

BEGIN;

ALTER TABLE core.distritos
ADD COLUMN IF NOT EXISTS geom
    geometry(MultiPolygon, 4674);

CREATE INDEX IF NOT EXISTS idx_distritos_geom
ON core.distritos
USING GIST (geom);

COMMIT;
