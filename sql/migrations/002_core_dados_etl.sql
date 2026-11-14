
-- APOKET | 002 - Dados IBGE, IPVS e Receita
-- Complementa a migração 001.
-- Não altera as tabelas do contrato v0.
-- Não apaga dados existentes.

BEGIN;

CREATE TABLE IF NOT EXISTS core.distritos (
    cd_dist VARCHAR(9) PRIMARY KEY,
    nm_dist TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS core.setores_ibge (
    cd_setor VARCHAR(15) PRIMARY KEY,
    cd_dist VARCHAR(9) NOT NULL
        REFERENCES core.distritos(cd_dist),
    area_km2 NUMERIC,
    populacao BIGINT,
    domicilios BIGINT,
    situacao_codigo TEXT,
    tipo_setor_codigo TEXT
);

CREATE TABLE IF NOT EXISTS core.ipvs_grupos (
    cd_dist VARCHAR(9) NOT NULL
        REFERENCES core.distritos(cd_dist),
    grupo_ipvs TEXT NOT NULL,
    n_pessoas BIGINT,
    n_domicilios BIGINT,
    n_setor BIGINT,
    PRIMARY KEY (cd_dist, grupo_ipvs)
);

CREATE TABLE IF NOT EXISTS core.estabelecimentos_receita (
    cnpj VARCHAR(14) PRIMARY KEY,
    cnae_principal VARCHAR(7),
    cnae_secundaria TEXT,
    situacao_cadastral VARCHAR(2),
    data_inicio DATE,
    tipo_logradouro TEXT,
    logradouro TEXT,
    numero TEXT,
    complemento TEXT,
    bairro TEXT,
    bairro_normalizado TEXT,
    cep VARCHAR(8),
    uf VARCHAR(2),
    municipio_receita VARCHAR(4)
);

CREATE INDEX IF NOT EXISTS idx_setores_cd_dist
    ON core.setores_ibge(cd_dist);

CREATE INDEX IF NOT EXISTS idx_receita_cnae
    ON core.estabelecimentos_receita(cnae_principal);

CREATE INDEX IF NOT EXISTS idx_receita_cep
    ON core.estabelecimentos_receita(cep);

COMMIT;
