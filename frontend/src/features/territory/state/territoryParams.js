import { CATEGORY_LABELS, isDistrictCode, territoryCategories } from '../data/territoryData.js';

/**
 * Estado territorial na URL (fonte única da verdade para distrito, categoria, camada e comparação).
 * Funções puras: não dependem de React nem do router, então são testáveis em Node.
 */

export const PARAM = Object.freeze({
  district: 'district',
  category: 'category',
  layer: 'layer',
  compare: 'compare',
});

/** Só camadas com dado real exportado. O cluster entra quando houver revisão humana do modelo. */
export const LAYERS = Object.freeze([
  { key: 'population', label: 'População' },
  { key: 'offer', label: 'Oferta por 10 mil hab.' },
  { key: 'income', label: 'Renda média do responsável' },
  { key: 'vulnerability', label: 'Vulnerabilidade (IPVS)' },
  { key: 'score', label: 'Score de triagem (ML)' },
]);

export const DEFAULT_LAYER = 'population';

const LAYER_KEYS = new Set(LAYERS.map((layer) => layer.key));

/** Código com formato válido e, se o índice já estiver carregado, existente nos 96 distritos. */
function isKnownDistrict(value, index) {
  if (!isDistrictCode(value)) return false;
  return index?.byCode ? index.byCode.has(value) : true;
}

function allowedCategories(index) {
  return index ? territoryCategories(index).map((item) => item.key) : Object.keys(CATEGORY_LABELS);
}

function readParam(searchParams, name) {
  const value = searchParams.get(name);
  return value === null || value === '' ? null : value;
}

/**
 * Lê e valida os parâmetros. Valores inválidos são descartados e listados em `invalid`.
 * Sem `index` (dados ainda carregando), valida apenas o formato.
 *
 * @param {URLSearchParams} searchParams
 * @param {{ byCode?: Map<string, any>, meta?: any } | null} [index]
 * @returns {{ district: string|null, compare: string|null, category: string|null, layer: string, invalid: string[] }}
 */
export function parseTerritoryParams(searchParams, index = null) {
  const invalid = [];

  let district = readParam(searchParams, PARAM.district);
  if (district !== null && !isKnownDistrict(district, index)) {
    invalid.push(PARAM.district);
    district = null;
  }

  let compare = readParam(searchParams, PARAM.compare);
  if (compare !== null) {
    if (!isKnownDistrict(compare, index) || district === null || compare === district) {
      invalid.push(PARAM.compare);
      compare = null;
    }
  }

  let category = readParam(searchParams, PARAM.category);
  if (category !== null && !allowedCategories(index).includes(category)) {
    invalid.push(PARAM.category);
    category = null;
  }

  let layer = readParam(searchParams, PARAM.layer);
  if (layer === null) {
    layer = DEFAULT_LAYER;
  } else if (!LAYER_KEYS.has(layer)) {
    invalid.push(PARAM.layer);
    layer = DEFAULT_LAYER;
  }

  return { district, compare, category, layer, invalid };
}

/**
 * Aplica uma alteração parcial e devolve novos parâmetros, preservando os demais.
 * `null` remove o parâmetro. A camada padrão não é escrita na URL.
 * Mantém a coerência: sem distrito não há comparação, e comparação nunca é igual ao distrito.
 *
 * @param {URLSearchParams | string} current
 * @param {{ district?: string|null, category?: string|null, layer?: string|null, compare?: string|null }} patch
 * @returns {URLSearchParams}
 */
export function applyTerritoryPatch(current, patch) {
  const next = new URLSearchParams(current);
  const has = (key) => Object.hasOwn(patch, key);
  const put = (name, value) => {
    if (value === null || value === undefined || value === '') next.delete(name);
    else next.set(name, String(value));
  };

  if (has('district')) put(PARAM.district, patch.district);
  if (has('category')) put(PARAM.category, patch.category);
  if (has('layer')) put(PARAM.layer, patch.layer === DEFAULT_LAYER ? null : patch.layer);
  if (has('compare')) put(PARAM.compare, patch.compare);

  const district = next.get(PARAM.district);
  if (!district || next.get(PARAM.compare) === district) next.delete(PARAM.compare);

  return next;
}
