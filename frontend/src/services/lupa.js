import { categories, formatNumber, measures } from '../data/adapter.js';

// T06 - único ponto de integração da Lupa. Sem URL => demonstração explícita.
// Alterar a URL exige apenas configurar VITE_LUPA_API_URL no .env local.
export const LUPA_API_URL = (import.meta.env?.VITE_LUPA_API_URL || '').trim();
export const LUPA_MODE = LUPA_API_URL ? 'api' : 'demo';

export const DATA_WARNINGS = [
  'Estabelecimentos Overture e OpenStreetMap não foram deduplicados.',
  'A amostra de estabelecimentos não comprova que os locais estejam funcionando.',
  'Distâncias em linha reta não representam caminhada e podem divergir do acesso real.',
  'A ausência de registro não comprova ausência de estabelecimento.',
];

export function buildLupaPayload(message, district, category) {
  if (typeof message !== 'string' || !message.trim()) throw new Error('Pergunta vazia.');
  if (!district || !categories.some(c => c.id === category)) throw new Error('Contexto territorial inválido.');
  const m = measures(district, category);
  return {
    message: message.trim(),
    audience: 'empreendedor',
    context: {
      territory_id: district.district_code,
      territory_name: district.district_name,
      municipality: 'São Paulo',
      business_category: category,
      dataset_version: 'v0',
      is_sample: true,
    },
    source_indicators: {
      population: district.population ?? null,
      overture_count_confidence_075: m.overtureHighConfidence ?? null,
      overture_per_10000: m.overturePer10k ?? null,
      osm_count: m.osmCount ?? null,
    },
    warnings: DATA_WARNINGS,
  };
}

// Explicações offline, com dados do repositório; nunca se apresenta como IA.
export function demoLupaReply(message, district, category) {
  const q = message.toLocaleLowerCase('pt-BR');
  const m = measures(district, category);
  const cat = categories.find(c => c.id === category)?.label.toLowerCase() || 'serviços';
  let answer;
  let warnings = ['Resposta programada de demonstração; não é uma resposta de IA.'];

  if (/limita|confi|fonte|qualidade|dados ausentes|cobertura|subregistro/.test(q)) {
    answer = 'As fontes podem estar incompletas ou desatualizadas. Overture e OpenStreetMap são apresentadas separadamente para evitar dupla contagem. As distâncias do projeto são em linha reta, não percursos a pé. Também não temos dados suficientes para prever lucro, demanda ou sucesso de um negócio.';
    warnings = [...warnings, ...DATA_WARNINGS];
  } else if (/habitante|10 mil|densidade|indicador|oferta por/.test(q)) {
    answer = 'Oferta por 10 mil habitantes é a quantidade de estabelecimentos mapeados dividida pela população residente e multiplicada por 10.000. O indicador ajuda a comparar territórios, mas não comprova demanda nem rentabilidade.';
  } else if (/lucro|faturamento|rentabilidade|garant|retorno financeiro|certeza/.test(q)) {
    answer = 'O APOKET não prevê faturamento nem garante retorno financeiro. Os indicadores mostram acesso e oferta territorial mapeada, que são pontos de partida para uma pesquisa comercial mais ampla.';
  } else if (/recomend|abrir|melhor|onde|ranking|score|oportunidade/.test(q)) {
    answer = `Posso ajudar a interpretar os dados de ${district.district_name}, mas ainda não existe um ranking de oportunidade validado nesta versão. O índice de oportunidade dependerá do algoritmo do JV. Enquanto isso, explore a oferta registrada e as distâncias no mapa, sem tratá-las como previsão de sucesso.`;
  } else if (/\b(mooca|itaquera|tatuap[eé])\b|regi[aã]o|distrito|popula|farm[aá]cia|academia|quantas|mostr|fale|compar/.test(q)) {
    answer = `${district.district_name} tem população de ${formatNumber(district.population)} habitantes segundo o Censo 2022. Na categoria ${cat}, a amostra Overture (confiança ≥ 0,75) apresenta ${formatNumber(m.overtureHighConfidence)} registros, equivalentes a ${formatNumber(m.overturePer10k, 2)} por 10 mil habitantes. A fonte OpenStreetMap contém ${formatNumber(m.osmCount)} registros separados. Isso é uma descrição da oferta mapeada, não uma recomendação de abertura de negócio.`;
  } else {
    answer = 'Esta pergunta ainda não possui resposta programada na demonstração. Posso explicar oferta por 10 mil habitantes, população, limitações e indicadores da região selecionada. As respostas abertas dependem do serviço de IA do Kevin.';
  }
  return { message: answer, audience: 'empreendedor', context: buildLupaPayload(message,district,category).context, source_indicators: buildLupaPayload(message,district,category).source_indicators, warnings, status: 'demo' };
}

export function parseLupaResponse(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) throw new Error('A API retornou formato inválido.');
  if (data.status === 'unavailable' || data.status === 'error') {
    throw new Error(typeof data.message === 'string' && data.message.trim() ? data.message : 'O serviço da Lupa está indisponível.');
  }
  if (data.status !== 'ok' || typeof data.message !== 'string' || !data.message.trim()) {
    throw new Error('A resposta da API não segue o contrato combinado (status="ok", message).');
  }
  return {
    message: data.message.trim(),
    status: 'ok',
    warnings: Array.isArray(data.warnings) ? data.warnings.filter(w=>typeof w==='string').slice(0,6) : [],
    audience: data.audience || 'empreendedor',
    context: data.context ?? null,
    source_indicators: data.source_indicators ?? null,
  };
}

export async function requestLupaReply(message, district, category, {signal} = {}) {
  if (!LUPA_API_URL) return demoLupaReply(message,district,category);
  let response;
  try {
    response = await fetch(LUPA_API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(buildLupaPayload(message,district,category)),
      signal,
    });
  } catch (error) {
    if (error?.name === 'AbortError') throw error;
    throw new Error('Não foi possível conectar à API da Lupa. Verifique se o backend está ligado e se o CORS permite o frontend.');
  }
  if (!response.ok) throw new Error(`Serviço da Lupa retornou HTTP ${response.status}.`);
  let json;
  try { json = await response.json(); } catch { throw new Error('Serviço da Lupa retornou JSON inválido.'); }
  return parseLupaResponse(json);
}
