import test from 'node:test';
import assert from 'node:assert/strict';
import {
  DEFAULT_LAYER,
  LAYERS,
  applyTerritoryPatch,
  parseTerritoryParams,
} from '../src/features/territory/state/territoryParams.js';

const A = '355030801';
const B = '355030825';

const index = {
  byCode: new Map([
    [A, { cd_dist: A, nm_dist: 'Água Rasa' }],
    [B, { cd_dist: B, nm_dist: 'Cidade Tiradentes' }],
  ]),
  meta: { categorias_oferta: ['pharmacy', 'gym'] },
};

const params = (query) => new URLSearchParams(query);

test('URL vazia: tudo nulo, camada padrão, sem inválidos', () => {
  const state = parseTerritoryParams(params(''), index);
  assert.deepEqual(state, { district: null, compare: null, category: null, layer: DEFAULT_LAYER, invalid: [] });
});

test('parâmetros válidos são lidos e o código continua string', () => {
  const state = parseTerritoryParams(params(`district=${A}&compare=${B}&category=gym&layer=offer`), index);
  assert.equal(state.district, A);
  assert.equal(typeof state.district, 'string');
  assert.equal(state.compare, B);
  assert.equal(state.category, 'gym');
  assert.equal(state.layer, 'offer');
  assert.deepEqual(state.invalid, []);
});

test('código inexistente nos 96 distritos é descartado e reportado', () => {
  const state = parseTerritoryParams(params('district=355030999'), index);
  assert.equal(state.district, null);
  assert.deepEqual(state.invalid, ['district']);
});

test('código com formato inválido é descartado', () => {
  for (const bad of ['abc', '12', '35503080a', '1e9']) {
    const state = parseTerritoryParams(params(`district=${bad}`), index);
    assert.equal(state.district, null, bad);
    assert.deepEqual(state.invalid, ['district'], bad);
  }
});

test('compare sem district é descartado', () => {
  const state = parseTerritoryParams(params(`compare=${B}`), index);
  assert.equal(state.compare, null);
  assert.deepEqual(state.invalid, ['compare']);
});

test('compare igual ao district é descartado', () => {
  const state = parseTerritoryParams(params(`district=${A}&compare=${A}`), index);
  assert.equal(state.district, A);
  assert.equal(state.compare, null);
  assert.deepEqual(state.invalid, ['compare']);
});

test('categoria fora das exportadas é descartada', () => {
  const state = parseTerritoryParams(params('category=restaurant'), index);
  assert.equal(state.category, null);
  assert.deepEqual(state.invalid, ['category']);
});

test('camada desconhecida volta ao padrão e é reportada', () => {
  const state = parseTerritoryParams(params('layer=cluster'), index);
  assert.equal(state.layer, DEFAULT_LAYER);
  assert.deepEqual(state.invalid, ['layer']);
});

test('todas as camadas declaradas são aceitas', () => {
  for (const layer of LAYERS) {
    assert.equal(parseTerritoryParams(params(`layer=${layer.key}`), index).layer, layer.key);
  }
});

test('sem índice (dados carregando), valida só o formato', () => {
  const state = parseTerritoryParams(params('district=355030999&category=pharmacy'), null);
  assert.equal(state.district, '355030999');
  assert.equal(state.category, 'pharmacy');
  assert.deepEqual(state.invalid, []);
  assert.equal(parseTerritoryParams(params('district=xyz'), null).district, null);
});

test('patch define e remove parâmetros preservando os demais', () => {
  let next = applyTerritoryPatch(params('foo=bar'), { district: A, category: 'gym' });
  assert.equal(next.get('foo'), 'bar');
  assert.equal(next.get('district'), A);
  assert.equal(next.get('category'), 'gym');

  next = applyTerritoryPatch(next, { category: null });
  assert.equal(next.has('category'), false);
  assert.equal(next.get('district'), A);
});

test('camada padrão não é escrita na URL e uma camada anterior é removida', () => {
  let next = applyTerritoryPatch(params(''), { layer: 'offer' });
  assert.equal(next.get('layer'), 'offer');
  next = applyTerritoryPatch(next, { layer: DEFAULT_LAYER });
  assert.equal(next.has('layer'), false);
});

test('limpar o distrito também remove a comparação', () => {
  const next = applyTerritoryPatch(params(`district=${A}&compare=${B}`), { district: null });
  assert.equal(next.has('district'), false);
  assert.equal(next.has('compare'), false);
});

test('escolher como distrito o que estava em comparação remove a comparação', () => {
  const next = applyTerritoryPatch(params(`district=${A}&compare=${B}`), { district: B });
  assert.equal(next.get('district'), B);
  assert.equal(next.has('compare'), false);
});

test('definir compare sem distrito não grava nada', () => {
  const next = applyTerritoryPatch(params(''), { compare: B });
  assert.equal(next.has('compare'), false);
});

test('patch não altera o objeto original', () => {
  const original = params(`district=${A}`);
  applyTerritoryPatch(original, { district: B });
  assert.equal(original.get('district'), A);
});
