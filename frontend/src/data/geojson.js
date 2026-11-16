// GeoJSON de distritos: códigos IBGE como texto, coordenadas obrigatoriamente WGS84 (lon,lat).
// Aceita GeoJSON gerado pelo Renan (CD_DIST) ou com propriedades padronizadas.
function firstPosition(coordinates) {
  if (!Array.isArray(coordinates)) return null;
  if (typeof coordinates[0] === 'number' && typeof coordinates[1] === 'number') return coordinates;
  for (const part of coordinates) { const candidate=firstPosition(part); if(candidate) return candidate; }
  return null;
}
function normalizeName(name) {
  return String(name||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase();
}
export function normalizeDistrictGeoJSON(input, districts) {
  if (!input || input.type !== 'FeatureCollection' || !Array.isArray(input.features)) {
    throw new Error('Formato inválido. É necessário um GeoJSON FeatureCollection.');
  }
  const known = new Map(districts.map(d=>[String(d.district_code),d.district_name]));
  const byName = new Map(districts.map(d=>[normalizeName(d.district_name),String(d.district_code)]));
  const used=new Set();
  const features=[];
  for (const feature of input.features) {
    if (!feature?.geometry || !['Polygon','MultiPolygon'].includes(feature.geometry.type)) continue;
    const props=feature.properties||{};
    let code=String(props.district_code ?? props.CD_DIST ?? props.cd_dist ?? props.codigo_distrito ?? '').trim();
    if(!known.has(code)) code=byName.get(normalizeName(props.district_name ?? props.NM_DIST ?? props.nm_dist ?? props.nome))||'';
    if (!known.has(code) || used.has(code)) continue;
    const coordinate=firstPosition(feature.geometry.coordinates);
    if(!coordinate || !Number.isFinite(coordinate[0]) || !Number.isFinite(coordinate[1])) continue;
    if(Math.abs(coordinate[0])>180 || Math.abs(coordinate[1])>90) {
      throw new Error('Coordenadas projetadas detectadas. Reprojete o GeoJSON para WGS84 / EPSG:4326.');
    }
    // Descarta geometrias cuja coordenada de amostra está fora da região da cidade.
    if(coordinate[0]<-47.2 || coordinate[0]>-46.0 || coordinate[1]<-24.2 || coordinate[1]>-22.8) {
      throw new Error('As coordenadas não parecem estar em São Paulo. Confira CRS e ordem lon/lat.');
    }
    used.add(code);
    features.push({...feature, properties:{...props,district_code:code,district_name:known.get(code)}});
  }
  if(!features.length) throw new Error('Nenhum polígono corresponde aos códigos de Itaquera, Mooca ou Tatuapé. Inclua CD_DIST ou NM_DIST.');
  return {type:'FeatureCollection',features};
}
