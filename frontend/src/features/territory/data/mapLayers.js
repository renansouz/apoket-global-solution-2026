import { mlScore, pickOferta, territoryCategories } from './territoryData.js';

/**
 * Classificação visual das camadas do mapa. Não calcula indicadores: só lê os valores exportados
 * e os agrupa em classes (quintis) para colorir. Valor ausente continua null ("sem dado").
 *
 * As quebras são arredondadas às casas decimais da legenda ANTES de classificar. Assim o texto da
 * legenda ("mais de 1,6 até 2,2") e a cor de cada distrito sempre concordam.
 */

export const CLASS_COUNT = 5;

/** Chave do catálogo (meta.catalogo_indicadores) e casas decimais da legenda por camada. */
export const LAYER_META = Object.freeze({
  population: { catalogKey: 'populacao', digits: 0 },
  offer: { catalogKey: 'oferta.por_10mil', digits: 1 },
  income: { catalogKey: 'renda_media_responsavel', digits: 0 },
  vulnerability: { catalogKey: 'ipvs.pct_alta_muito_alta', digits: 1 },
  score: { catalogKey: null, digits: 1 },
});

/** Categoria válida para a camada de oferta (cai na primeira exportada se a pedida não existir). */
export function resolveCategory(index, category) {
  const keys = territoryCategories(index).map((item) => item.key);
  return keys.includes(category) ? category : (keys[0] ?? null);
}

/** Valor exportado de um distrito para a camada. Ausente => null. */
export function layerValue(district, layer, category, index = null) {
  let raw = null;
  switch (layer) {
    case 'population':
      raw = district?.populacao;
      break;
    case 'offer':
      raw = category ? pickOferta(district, category)?.entry?.por_10mil : null;
      break;
    case 'income':
      raw = district?.renda_media_responsavel;
      break;
    case 'vulnerability':
      raw = district?.ipvs?.pct_alta_muito_alta;
      break;
    case 'score':
      raw = category && district ? mlScore(index, category, district.cd_dist) : null;
      break;
    default:
      raw = null;
  }
  return typeof raw === 'number' && Number.isFinite(raw) ? raw : null;
}

function quantile(sorted, p) {
  const position = p * (sorted.length - 1);
  const low = Math.floor(position);
  const high = Math.ceil(position);
  return sorted[low] + (sorted[high] - sorted[low]) * (position - low);
}

function roundTo(value, digits) {
  const factor = 10 ** digits;
  return Math.round(value * factor) / factor;
}

/**
 * @returns {{
 *   layer: string, category: string|null,
 *   values: Map<string, number|null>, classes: Map<string, number|null>,
 *   breaks: number[], counts: number[], min: number|null, max: number|null,
 *   withData: number, total: number
 * }}
 */
export function buildClassification(index, layer, category) {
  const resolved = layer === 'offer' || layer === 'score' ? resolveCategory(index, category) : null;
  const digits = LAYER_META[layer]?.digits ?? 0;

  const values = new Map();
  for (const district of index.districts) {
    values.set(district.cd_dist, layerValue(district, layer, resolved, index));
  }

  const present = [...values.values()].filter((value) => value !== null).sort((a, b) => a - b);
  const min = present.length ? present[0] : null;
  const max = present.length ? present[present.length - 1] : null;

  // Quebras arredondadas, únicas, crescentes e dentro de [min, max). Empates não geram classes vazias.
  const breaks = [];
  if (present.length > 0) {
    for (let k = 1; k < CLASS_COUNT; k += 1) {
      const edge = roundTo(quantile(present, k / CLASS_COUNT), digits);
      const last = breaks.length ? breaks[breaks.length - 1] : -Infinity;
      if (edge >= min && edge < max && edge > last) breaks.push(edge);
    }
  }

  const classes = new Map();
  const counts = new Array(present.length ? breaks.length + 1 : 0).fill(0);
  for (const [code, value] of values) {
    if (value === null) {
      classes.set(code, null);
      continue;
    }
    const cls = 1 + breaks.filter((edge) => value > edge).length;
    classes.set(code, cls);
    counts[cls - 1] += 1;
  }

  return {
    layer,
    category: resolved,
    values,
    classes,
    breaks,
    counts,
    min,
    max,
    withData: present.length,
    total: values.size,
  };
}

/** Itens da legenda: uma entrada por classe existente. */
export function legendItems(classification) {
  const { breaks, counts, min, layer } = classification;
  const digits = LAYER_META[layer]?.digits ?? 0;
  const format = (value) =>
    new Intl.NumberFormat('pt-BR', { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value);

  const n = counts.length;
  return counts.map((count, i) => {
    const cls = i + 1;
    let label;
    if (n === 1) label = format(min);
    else if (cls === 1) label = `até ${format(breaks[0])}`;
    else if (cls === n) label = `mais de ${format(breaks[n - 2])}`;
    else label = `mais de ${format(breaks[cls - 2])} até ${format(breaks[cls - 1])}`;
    return { cls, label, count };
  });
}
