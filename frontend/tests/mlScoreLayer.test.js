import test from 'node:test';
import assert from 'node:assert/strict';
import { mlScore } from '../src/features/territory/data/territoryData.js';
import { buildClassification, layerValue } from '../src/features/territory/data/mapLayers.js';

const codes = ['355030801', '355030802', '355030803', '355030804', '355030805', '355030806'];

const index = {
  meta: { categorias_oferta: ['gym'] },
  districts: codes.map((cd_dist) => ({ cd_dist, nm_dist: cd_dist })),
  mlScores: {
    categorias: {
      gym: {
        scores: {
          355030801: { score: 10 },
          355030802: { score: 20 },
          355030803: { score: 30 },
          355030804: { score: 40 },
          355030805: { score: 50 },
          355030806: { score: 'x' },
        },
      },
    },
  },
};

test('mlScore devolve o número exportado', () => {
  assert.equal(mlScore(index, 'gym', '355030802'), 20);
});

test('mlScore devolve null para categoria, distrito ou valor inválido', () => {
  assert.equal(mlScore(index, 'pharmacy', '355030802'), null);
  assert.equal(mlScore(index, 'gym', '999999999'), null);
  assert.equal(mlScore(index, 'gym', '355030806'), null);
  assert.equal(mlScore({ mlScores: null }, 'gym', '355030801'), null);
});

test('layerValue da camada score lê só o valor exportado', () => {
  assert.equal(layerValue({ cd_dist: '355030803' }, 'score', 'gym', index), 30);
  assert.equal(layerValue({ cd_dist: '355030803' }, 'score', 'gym'), null);
  assert.equal(layerValue({ cd_dist: '355030803' }, 'score', null, index), null);
});

test('classificação do score mantém "sem dado" como null e nunca como 0', () => {
  const result = buildClassification(index, 'score', 'gym');
  assert.equal(result.total, 6);
  assert.equal(result.withData, 5);
  assert.equal(result.values.get('355030806'), null);
  assert.equal(result.classes.get('355030806'), null);
  assert.equal(result.classes.get('355030801'), 1);
});

test('score sem arquivo de scores deixa todos os distritos sem dado', () => {
  const result = buildClassification({ ...index, mlScores: null }, 'score', 'gym');
  assert.equal(result.withData, 0);
  assert.ok([...result.classes.values()].every((value) => value === null));
});
