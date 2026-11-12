-- 001 | Extensão espacial e schemas do APOKET
-- Idempotente: pode ser executada várias vezes sem erro e sem duplicar nada.
--
-- Camadas RAW e STAGING ficam fora do banco (data/raw/ e etapa Python).
--   core : entidades normalizadas (setores, população, estabelecimentos, ...)
--   mart : indicadores e visões prontos para consumo (JV, Talles, Kevin)
--   meta : fontes, releases, cargas e verificações de qualidade

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS mart;
CREATE SCHEMA IF NOT EXISTS meta;

COMMENT ON SCHEMA core IS 'Entidades normalizadas do APOKET';
COMMENT ON SCHEMA mart IS 'Indicadores e visões para consumo da aplicação';
COMMENT ON SCHEMA meta IS 'Fontes, releases, cargas e qualidade dos dados';