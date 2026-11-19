import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { buildIndex, normalizeText, searchDistricts } from '../src/features/territory/data/territoryData.js';
import {
  CLASS_COUNT,
  LAYER_META,
  buildClassification,
  layerValue,
  legendItems,
  resolveCategory,
} from '../src/features/territory/data/mapLayers.js';

const readData = (name) => JSON.parse(fs.readFileSync(fileURLToPath(new URL(`../public/data/${name}`, import.meta.url)), 'utf8'));
const real = buildIndex(readData('districts.json'), readData('districts.geojson'));

const fakeIndex = (districts, categories = ['pharmacy', 'gym']) => ({
  meta: { categorias_oferta: categories },
  districts,
});
const popIndex = (values) =>
  fakeIndex(values.map((populacao, i) => ({ cd_dist: String(i + 1), nm_dist: `D${i + 1}`, populacao })));
const sum = (list) => list.reduce((a, b) => a + b, 0);

/* ---------- layerValue ---------- */

test('layerValue: número válido passa; null, texto e NaN viram null', () => {
  assert.equal(layerValue({ populacao: 1200 }, 'population'), 1200);
  assert.equal(layerValue({ populacao: null }, 'population'), null);
  assert.equal(layerValue({ populacao: '1200' }, 'population'), null);
  assert.equal(layerValue({ populacao: Number.NaN }, 'population'), null);
  assert.equal(layerValue({}, 'population'), null);
});

test('layerValue: zero continua zero (nunca vira ausente)', () => {
  assert.equal(layerValue({ ipvs: { pct_alta_muito_alta: 0 } }, 'vulnerability'), 0);
});

test('layerValue: oferta prefere o nível taxonomia e cai para basica', () => {
  const both = { oferta: { gym: { basica: { por_10mil: 9 }, taxonomia: { por_10mil: 5 } } } };
  const onlyBasic = { oferta: { gym: { basica: { por_10mil: 9 } } } };
  assert.equal(layerValue(both, 'offer', 'gym'), 5);
  assert.equal(layerValue(onlyBasic, 'offer', 'gym'), 9);
  assert.equal(layerValue(both, 'offer', 'pharmacy'), null);
  assert.equal(layerValue(both, 'offer', null), null);
});

test('layerValue: camada desconhecida é null', () => {
  assert.equal(layerValue({ populacao: 10 }, 'score'), null);
});

/* ---------- classificação ---------- */

test('10 valores: quebras arredondadas, contagens e legenda coerentes', () => {
  const c = buildClassification(popIndex([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]), 'population', null);
  assert.deepEqual(c.breaks, [3, 5, 6, 8]);
  assert.deepEqual(c.counts, [3, 2, 1, 2, 2]);
  assert.equal(c.withData, 10);
  assert.deepEqual(
    legendItems(c).map((item) => item.label),
    ['até 3', 'mais de 3 até 5', 'mais de 5 até 6', 'mais de 6 até 8', 'mais de 8'],
  );
});

test('valor ausente fica sem classe e não entra nas contagens', () => {
  const c = buildClassification(popIndex([1, 2, 3, 4, 5, null, null]), 'population', null);
  assert.equal(c.total, 7);
  assert.equal(c.withData, 5);
  assert.equal(c.classes.get('6'), null);
  assert.equal(c.classes.get('7'), null);
  assert.equal(sum(c.counts), 5);
});

test('zero observado recebe classe (não é tratado como ausente)', () => {
  const values = [0, 0, 0, 0, 5, 10, 20, 30, 40, 50];
  const index = fakeIndex(
    values.map((pct, i) => ({ cd_dist: String(i + 1), nm_dist: `D${i + 1}`, ipvs: { pct_alta_muito_alta: pct } })),
  );
  const c = buildClassification(index, 'vulnerability', null);
  assert.equal(c.classes.get('1'), 1);
  assert.equal(c.withData, 10);
});

test('todos os valores iguais: uma única classe', () => {
  const c = buildClassification(popIndex([100, 100, 100, 100, 100]), 'population', null);
  assert.deepEqual(c.breaks, []);
  assert.deepEqual(c.counts, [5]);
  assert.deepEqual(legendItems(c).map((item) => item.label), ['100']);
});

test('todos ausentes: sem classes e sem legenda', () => {
  const c = buildClassification(popIndex([null, null, null]), 'population', null);
  assert.equal(c.withData, 0);
  assert.equal(c.min, null);
  assert.equal(c.max, null);
  assert.deepEqual(c.counts, []);
  assert.deepEqual(legendItems(c), []);
});

test('categoria: fallback para a primeira exportada e ignorada fora da oferta', () => {
  const index = fakeIndex([{ cd_dist: '1', nm_dist: 'A', populacao: 1 }]);
  assert.equal(resolveCategory(index, 'gym'), 'gym');
  assert.equal(resolveCategory(index, 'restaurant'), 'pharmacy');
  assert.equal(resolveCategory(fakeIndex([], []), 'gym'), null);
  assert.equal(buildClassification(index, 'offer', 'restaurant').category, 'pharmacy');
  assert.equal(buildClassification(index, 'population', 'gym').category, null);
});

/* ---------- dados reais: classes coerentes com a legenda ---------- */

const REAL_CASES = [
  ['population', null],
  ['offer', 'pharmacy'],
  ['offer', 'gym'],
  ['income', null],
  ['vulnerability', null],
];

for (const [layer, category] of REAL_CASES) {
  test(`dados reais: ${layer}${category ? ` / ${category}` : ''} tem classes coerentes com a legenda`, () => {
    const c = buildClassification(real, layer, category);
    const digits = LAYER_META[layer].digits;
    const n = c.counts.length;

    assert.equal(c.total, 96);
    assert.ok(c.withData > 0 && c.withData <= 96);
    assert.equal(sum(c.counts), c.withData);
    assert.ok(n >= 1 && n <= CLASS_COUNT);

    for (let i = 0; i < c.breaks.length; i += 1) {
      const scaled = c.breaks[i] * 10 ** digits;
      assert.ok(Math.abs(scaled - Math.round(scaled)) < 1e-9, `quebra ${c.breaks[i]} fora das ${digits} casas`);
      if (i > 0) assert.ok(c.breaks[i] > c.breaks[i - 1], 'quebras devem ser estritamente crescentes');
    }

    for (const [code, cls] of c.classes) {
      const value = c.values.get(code);
      if (value === null) {
        assert.equal(cls, null);
        continue;
      }
      if (cls > 1) assert.ok(value > c.breaks[cls - 2], `${code}: ${value} deveria ser maior que ${c.breaks[cls - 2]}`);
      if (cls < n) assert.ok(value <= c.breaks[cls - 1], `${code}: ${value} deveria ser no máximo ${c.breaks[cls - 1]}`);
    }

    assert.equal(legendItems(c).length, n);
  });
}

/* ---------- busca (dados reais) ---------- */

test('busca ignora acento e maiúsculas', () => {
  assert.equal(searchDistricts(real, 'agua rasa')[0].cd_dist, '355030801');
  assert.equal(searchDistricts(real, 'ÁGUA RASA')[0].cd_dist, '355030801');
  assert.ok(searchDistricts(real, 'grajau').some((d) => d.nm_dist === 'Grajaú'));
  assert.deepEqual(
    searchDistricts(real, 'sé', 96).map((d) => d.cd_dist),
    searchDistricts(real, 'se', 96).map((d) => d.cd_dist),
  );
});

test('busca por código completo e por prefixo', () => {
  const exact = searchDistricts(real, '355030801');
  assert.equal(exact.length, 1);
  assert.equal(exact[0].nm_dist, 'Água Rasa');

  const prefix = searchDistricts(real, '3550308', 96);
  assert.ok(prefix.length > 0);
  assert.ok(prefix.every((d) => d.cd_dist.startsWith('3550308')));
});

test('busca vazia, só espaços ou sem correspondência devolve lista vazia', () => {
  assert.deepEqual(searchDistricts(real, ''), []);
  assert.deepEqual(searchDistricts(real, '   '), []);
  assert.deepEqual(searchDistricts(real, 'zzzzzz'), []);
});

test('busca respeita o limite', () => {
  assert.equal(searchDistricts(real, 'a', 5).length, 5);
});

test('busca: nomes que começam com o termo vêm antes dos que apenas o contêm', () => {
  const q = normalizeText('vila');
  const results = searchDistricts(real, 'vila', 96);
  assert.ok(results.length > 0);
  let sawContains = false;
  for (const district of results) {
    const startsWith = normalizeText(district.nm_dist).startsWith(q);
    if (!startsWith) sawContains = true;
    else assert.equal(sawContains, false, `${district.nm_dist} apareceu depois de um resultado que só contém o termo`);
  }
});

test('todos os 96 distritos são encontráveis pelo próprio nome e pelo próprio código', () => {
  assert.equal(real.districts.length, 96);
  for (const district of real.districts) {
    assert.ok(
      searchDistricts(real, district.nm_dist, 96).some((d) => d.cd_dist === district.cd_dist),
      `nome não encontrou ${district.nm_dist}`,
    );
    assert.ok(
      searchDistricts(real, district.cd_dist, 96).some((d) => d.cd_dist === district.cd_dist),
      `código não encontrou ${district.cd_dist}`,
    );
  }
});
