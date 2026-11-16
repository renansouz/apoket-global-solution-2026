import demo from './demo.json' with { type: 'json' };

// Contrato único do frontend. Quando houver API, altere SOMENTE esta camada.
// Os números abaixo vêm dos arquivos CSV versionados pelo time de Engenharia de Dados.
export const dataset = demo;
export const demoDistricts = demo.districts;
export const demoPoints = demo.points;
export const demoSectors = demo.sectors || [];
export const demoMetadata = demo.metadata;

export const categories = [
  { id: 'pharmacy', label: 'Farmácias', singular: 'farmácia' },
  { id: 'gym', label: 'Academias', singular: 'academia' },
];

export function measures(district, category) {
  const prefix = category === 'pharmacy' ? 'pharmacy' : 'gym';
  return {
    // Não somar OSM e Overture: há duplicidades potenciais entre fontes.
    overtureHighConfidence: district[`${prefix}_count_ov75`],
    osmCount: district[`${prefix}_count_osm`],
    overturePer10k: district[`${prefix}_per_10k_ov75`],
    osmPer10k: district[`${prefix}_per_10k_osm`],
  };
}

export function formatNumber(value, digits = 0) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return 'Sem dados';
  return new Intl.NumberFormat('pt-BR', { maximumFractionDigits: digits, minimumFractionDigits: digits }).format(Number(value));
}
