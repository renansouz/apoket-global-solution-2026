
-- APOKET | 003 - ObservaSampa e controle ETL
-- Complementa 001 e 002.
-- Não exclui nem altera registros existentes.

BEGIN;

CREATE TABLE IF NOT EXISTS core.observasampa_observacoes (
    fonte VARCHAR(20) NOT NULL
        CHECK (fonte IN ('indicadores', 'variaveis')),

    registro_origem BIGINT NOT NULL
        CHECK (registro_origem > 0),

    cd_dist VARCHAR(9) NOT NULL
        REFERENCES core.distritos(cd_dist),

    regiao_original TEXT,
    periodo TEXT,

    codigo_indicador TEXT,
    nome_indicador TEXT,
    nome_variavel TEXT,

    campo_valor_original TEXT,
    valor_original TEXT,

    resultado_indicador_bruto TEXT,
    resultado_indicador_str_bruto TEXT,

    registro_json JSONB NOT NULL,

    PRIMARY KEY (fonte, registro_origem)
);

CREATE INDEX IF NOT EXISTS
    idx_observasampa_distrito_periodo
ON core.observasampa_observacoes (
    cd_dist,
    periodo
);

CREATE INDEX IF NOT EXISTS
    idx_observasampa_indicador
ON core.observasampa_observacoes (
    codigo_indicador
);

COMMENT ON TABLE core.observasampa_observacoes IS
'Observacoes historicas distritais do ObservaSampa, com fonte, periodo e JSON original preservados.';

-- Controle e rastreabilidade das cargas ETL.

CREATE TABLE IF NOT EXISTS meta.cargas_etl (
    id BIGSERIAL PRIMARY KEY,

    fonte TEXT NOT NULL,
    tabela_destino TEXT NOT NULL,
    arquivo_origem TEXT NOT NULL,

    registros_esperados BIGINT,
    registros_carregados BIGINT,

    status TEXT NOT NULL
        CHECK (status IN (
            'iniciada',
            'concluida',
            'falhou'
        )),

    iniciada_em TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    concluida_em TIMESTAMPTZ,
    observacoes TEXT
);

COMMIT;
