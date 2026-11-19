import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { buildChatRequest } from '../src/features/lupa/services/requestAdapter.js';
import { buildIndex } from '../src/features/territory/data/territoryData.js';

const readData = (name) =>
  JSON.parse(fs.readFileSync(fileURLToPath(new URL(`../public/data/${name}`, import.meta.url)), 'utf8'));
const real = buildIndex(readData('districts.json'), readData('districts.geojson'));

const A = '355030801';
const B = '355030825';

test('distrito e comparação viram contexto com código e nome', () => {
  const body = buildChatRequest({
    message: 'Compare os dois distritos.',
    category: 'gym',
    selectedDistrictCode: A,
    selectedDistrictName: real.byCode.get(A).nm_dist,
    comparisonDistrictCode: B,
    comparisonDistrictName: real.byCode.get(B).nm_dist,
  });
  assert.equal(body.categoria, 'academia');
  assert.equal(body.contexto.distrito_cd, A);
  assert.equal(body.contexto.distrito_nome, real.byCode.get(A).nm_dist);
  assert.equal(body.contexto.distrito_comparacao_cd, B);
  assert.equal(body.contexto.distrito_comparacao_nome, real.byCode.get(B).nm_dist);
});

test('sem distrito selecionado, o contexto não carrega campos de distrito', () => {
  const body = buildChatRequest({ message: 'Olá', selectedDistrictCode: null });
  assert.equal(body.contexto?.distrito_cd, undefined);
  assert.equal(body.contexto?.distrito_nome, undefined);
});

test('os 96 distritos reais passam na validação de nome e de código do adaptador', () => {
  assert.equal(real.districts.length, 96);
  for (const district of real.districts) {
    const body = buildChatRequest({
      message: 'Teste',
      selectedDistrictCode: district.cd_dist,
      selectedDistrictName: district.nm_dist,
    });
    assert.equal(body.contexto.distrito_cd, district.cd_dist, `código de ${district.nm_dist}`);
    assert.equal(body.contexto.distrito_nome, district.nm_dist, `nome de ${district.nm_dist} foi descartado`);
  }
});

test('o código do distrito continua string no payload', () => {
  const body = buildChatRequest({ message: 'Teste', selectedDistrictCode: A });
  assert.equal(typeof body.contexto.distrito_cd, 'string');
});
