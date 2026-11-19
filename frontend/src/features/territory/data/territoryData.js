/**
 * Dados territoriais estáticos (frontend/public/data/districts.json e districts.geojson).
 * São gerados por frontend/scripts/export_districts_*.py. Nada aqui calcula indicadores:
 * só carrega, valida o formato, indexa e busca.
 */

export const DISTRICT_CODE_RE = /^\d{7,12}$/;

/** Rótulos de exibição das categorias com oferta exportada. */
export const CATEGORY_LABELS = Object.freeze({
  pharmacy: 'Farmácias',
  gym: 'Academias',
});

/** Nível de categoria preferido (o mesmo que a Lupa usa). */
const LEVEL_PREFERENCE = ['taxonomia', 'basica'];

export function isDistrictCode(value) {
  return typeof value === 'string' && DISTRICT_CODE_RE.test(value);
}

/** Minúsculas, sem acento e com espaços normalizados (para busca). */
export function normalizeText(value) {
  return String(value ?? '')
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .trim();
}

/**
 * Valida o formato dos dois arquivos e monta o índice usado pela interface.
 * Lança Error com mensagem clara se algo estiver inconsistente.
 */
export function buildIndex(doc, geojson) {
  if (!doc || !Array.isArray(doc.distritos) || doc.distritos.length === 0) {
    throw new Error('districts.json inválido: lista de distritos ausente.');
  }
  const features = Array.isArray(geojson?.features) ? geojson.features : [];
  if (features.length === 0) {
    throw new Error('districts.geojson inválido: nenhuma feição encontrada.');
  }

  const byCode = new Map();
  for (const district of doc.distritos) {
    if (!isDistrictCode(district?.cd_dist) || typeof district.nm_dist !== 'string') {
      throw new Error('districts.json inválido: distrito sem código ou nome válidos.');
    }
    if (byCode.has(district.cd_dist)) {
      throw new Error(`districts.json inválido: código duplicado ${district.cd_dist}.`);
    }
    byCode.set(district.cd_dist, district);
  }

  const geoCodes = new Set();
  for (const feature of features) {
    const code = feature?.properties?.cd_dist;
    if (!byCode.has(code)) {
      throw new Error(`districts.geojson tem um distrito que não está em districts.json: ${code}.`);
    }
    geoCodes.add(code);
  }
  if (geoCodes.size !== byCode.size) {
    throw new Error('districts.geojson e districts.json não cobrem os mesmos distritos.');
  }

  const districts = [...byCode.values()].sort((a, b) => a.nm_dist.localeCompare(b.nm_dist, 'pt-BR'));
  const searchKeys = new Map(districts.map((d) => [d.cd_dist, normalizeText(d.nm_dist)]));

  return {
    meta: doc.meta ?? {},
    municipal: doc.municipal ?? {},
    districts,
    byCode,
    geojson,
    searchKeys,
  };
}

/** Busca por nome (sem acento, sem diferenciar maiúsculas) ou por código. Começa-com vem antes de contém. */
export function searchDistricts(index, query, limit = 8) {
  const q = normalizeText(query);
  if (!q) return [];

  const startsWith = [];
  const contains = [];
  const numeric = /^\d+$/.test(q);

  for (const district of index.districts) {
    if (numeric) {
      if (district.cd_dist.startsWith(q)) startsWith.push(district);
      continue;
    }
    const key = index.searchKeys.get(district.cd_dist) ?? '';
    if (key.startsWith(q)) startsWith.push(district);
    else if (key.includes(q)) contains.push(district);
  }
  return [...startsWith, ...contains].slice(0, limit);
}

/** Categorias que têm oferta exportada e rótulo de exibição conhecido. */
export function territoryCategories(index) {
  const keys = Array.isArray(index?.meta?.categorias_oferta) ? index.meta.categorias_oferta : [];
  return keys.filter((key) => Object.hasOwn(CATEGORY_LABELS, key)).map((key) => ({ key, label: CATEGORY_LABELS[key] }));
}

/** Oferta de um distrito em uma categoria, no nível preferido disponível. */
export function pickOferta(district, category) {
  const levels = district?.oferta?.[category];
  if (!levels || typeof levels !== 'object') return null;
  for (const level of LEVEL_PREFERENCE) {
    if (levels[level]) return { level, entry: levels[level] };
  }
  const first = Object.entries(levels)[0];
  return first ? { level: first[0], entry: first[1] } : null;
}

/** Referência municipal (calculada na exportação) para a categoria e o nível. */
export function municipalReference(index, category, level) {
  return index?.municipal?.oferta?.[category]?.[level] ?? null;
}

/* ---------- carregamento (uma única vez) ---------- */

const BASE = String(import.meta.env?.BASE_URL ?? '/').replace(/\/?$/, '/');
let cached = null;

async function fetchJson(file) {
  const response = await fetch(`${BASE}data/${file}`);
  if (!response.ok) {
    throw new Error(`Não foi possível carregar ${file} (HTTP ${response.status}).`);
  }
  return response.json();
}

/** O arquivo de scores é opcional: se estiver ausente ou fora do formato, a camada fica "sem dado". */
function validScores(doc) {
  return doc && typeof doc === 'object' && doc.categorias && typeof doc.categorias === 'object' ? doc : null;
}

/** Score de triagem (já calculado pelo módulo de ML) de um distrito em uma categoria. Ausente => null. */
export function mlScore(index, category, code) {
  const value = index?.mlScores?.categorias?.[category]?.scores?.[code]?.score;
  return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

/** Carrega e indexa os arquivos uma única vez. Em caso de erro, uma nova chamada tenta de novo. */
export function loadTerritory() {
  if (!cached) {
    cached = Promise.all([
      fetchJson('districts.json'),
      fetchJson('districts.geojson'),
      fetchJson('ml_scores.json').catch(() => null),
    ])
      .then(([doc, geojson, scores]) => {
        const index = buildIndex(doc, geojson);
        index.mlScores = validScores(scores);
        return index;
      })
      .catch((error) => {
        cached = null;
        throw error;
      });
  }
  return cached;
}
