import test from 'node:test';
import assert from 'node:assert/strict';
import { buildRows, fmt, validPosition } from '../src/features/comparison/comparisonRows.js';

function district(code, name, extra = {}) {
  return {
    cd_dist: code,
    nm_dist: name,
    populacao: 100000,
    domicilios: 40000,
    renda_media_responsavel: 2500,
    ipvs: { pct_alta_muito_alta: 12.34 },
    oferta: {
      gym: {
        taxonomia: {
          pontos_mapeados: 10,
          por_10mil: 1.5,
          posicao_por_10mil_crescente: 20,
          total_com_dado: 96,
        },
      },
    },
    ...extra,
  };
}

const a = district('355030801', 'Alfa');
const b = district('355030802', 'Beta', {
  renda_media_responsavel: null,
  oferta: { gym: { taxonomia: { pontos_mapeados: 0, por_10mil: 0, posicao_por_10mil_crescente: 1, total_com_dado: 96 } } },
});

const base = { meta: { categorias_oferta: ['gym'], catalogo_indicadores: [] } };
const withScores = {
  ...base,
  mlScores: {
    meta: { distritos: 96 },
    categorias: {
      gym: {
        scores: {
          355030801: { score: 40.26, posicao_score_decrescente: 30 },
          355030802: { score: 80, posicao_score_decrescente: 2 },
        },
      },
    },
  },
};

test('sem categoria válida há só as quatro linhas sociais', () => {
  assert.equal(buildRows({ meta: {} }, a, b, null).length, 4);
});

test('com categoria exportada entram pontos e oferta por 10 mil', () => {
  const keys = buildRows(base, a, b, 'gym').map((row) => row.key);
  assert.deepEqual(keys, ['populacao', 'domicilios', 'renda', 'ipvs', 'pontos', 'oferta']);
});

test('com scores exportados entra a linha de score, com posição', () => {
  const rows = buildRows(withScores, a, b, 'gym');
  const score = rows.find((row) => row.key === 'score');
  assert.equal(score.position.a, 30);
  assert.equal(score.position.b, 2);
  assert.equal(score.position.total, 96);
});

test('valor ausente continua nulo e zero exportado continua zero', () => {
  const rows = buildRows(base, a, b, 'gym');
  assert.equal(rows.find((row) => row.key === 'renda').b, null);
  assert.equal(rows.find((row) => row.key === 'pontos').b, '0');
});

test('posição fora do intervalo é descartada', () => {
  assert.equal(validPosition(0, 96), null);
  assert.equal(validPosition(97, 96), null);
  assert.equal(validPosition(5, null), null);
  assert.equal(validPosition(5, 1), null);
  assert.equal(validPosition(5, 96), 5);
});

test('a comparação não declara vencedor', () => {
  for (const row of buildRows(withScores, a, b, 'gym')) {
    assert.ok(!('winner' in row) && !('best' in row));
  }
});

test('fmt devolve null para não numérico', () => {
  assert.equal(fmt(null, new Intl.NumberFormat('pt-BR')), null);
  assert.equal(fmt(Number.NaN, new Intl.NumberFormat('pt-BR')), null);
});
