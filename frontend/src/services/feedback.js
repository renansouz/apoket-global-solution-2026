// T05: Registro de necessidades. Sem API: armazenado SOMENTE neste navegador.
// Nunca misturar os totais locais de teste com estatísticas representativas da população.
const STORAGE_KEY = 'apoket_feedback_local_v1';
const VALID_CATEGORIES = new Set(['pharmacy', 'gym']);
const VALID_IMPORTANCE = new Set(['baixa', 'media', 'alta']);
const districtCodePattern = /^\d{9}$/;
const MAX_RECORDS = 200;
const personalDataPattern = /[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}|(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}[- .]?\d{4}/i;

export function feedbackApiUrl() {
  return String(import.meta.env?.VITE_FEEDBACK_API_URL || '').trim().replace(/\/+$/, '');
}

export function validateFeedback(input) {
  const districtId = String(input?.district_id || '').trim();
  const businessCategory = String(input?.business_category || '').trim();
  const importance = String(input?.importance || '').trim();
  const comment = String(input?.comment || '').trim();
  if (!districtCodePattern.test(districtId)) throw new Error('Escolha uma região válida.');
  if (!VALID_CATEGORIES.has(businessCategory)) throw new Error('Selecione uma categoria disponível.');
  if (!VALID_IMPORTANCE.has(importance)) throw new Error('Selecione a importância da necessidade.');
  if (comment.length > 300) throw new Error('O comentário deve conter no máximo 300 caracteres.');
  if (personalDataPattern.test(comment)) throw new Error('Remova dados pessoais como e-mail ou telefone do comentário.');
  return { district_id: districtId, business_category: businessCategory, importance, comment };
}

export function readLocalFeedback(storage = globalThis.localStorage) {
  if (!storage) throw new Error('O armazenamento local do navegador está indisponível.');
  const raw = storage.getItem(STORAGE_KEY);
  if (!raw) return [];
  try {
    const records = JSON.parse(raw);
    if (!Array.isArray(records)) throw new Error('Formato inválido');
    return records.filter(row => row && districtCodePattern.test(String(row.district_id)) && VALID_CATEGORIES.has(row.business_category) && VALID_IMPORTANCE.has(row.importance)).slice(-MAX_RECORDS);
  } catch { throw new Error('Não foi possível ler os registros locais. Limpe-os nas configurações do site ou peça ajuda.'); }
}

export function summarizeFeedback(records) {
  const totals = new Map();
  for (const r of records) {
    if (!r || !districtCodePattern.test(String(r.district_id)) || !VALID_CATEGORIES.has(r.business_category) || !VALID_IMPORTANCE.has(r.importance)) continue;
    const key = `${r.district_id}::${r.business_category}`;
    if (!totals.has(key)) totals.set(key, { district_id: String(r.district_id), business_category: r.business_category, total: 0, alta: 0, media: 0, baixa: 0 });
    const item = totals.get(key);
    item.total += 1;
    item[r.importance] += 1;
  }
  return { total: [...totals.values()].reduce((sum, item) => sum + item.total, 0), items: [...totals.values()].sort((a,b) => b.total-a.total || a.district_id.localeCompare(b.district_id)) };
}

function storageAccess() {
  try { return globalThis.localStorage; } catch { throw new Error('O armazenamento local está bloqueado neste navegador.'); }
}

export async function submitResidentNeed(input) {
  const payload = validateFeedback(input);
  const api = feedbackApiUrl();
  if (api) {
    let response;
    try { response = await fetch(`${api}/api/feedback`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), signal: AbortSignal.timeout(10000) }); }
    catch { throw new Error('A API de participação não respondeu. Verifique o backend. Nenhum registro local foi criado.'); }
    if (!response.ok) throw new Error(`A API não confirmou o registro (HTTP ${response.status}).`);
    return { mode:'api' };
  }
  try {
    const storage = storageAccess();
    const previous = readLocalFeedback(storage);
    if (previous.length >= MAX_RECORDS) throw new Error('Limite de 200 registros de demonstração atingido. Limpe os registros locais para continuar.');
    // Comentário não é persistido no navegador. Ele só é enviado quando uma API estiver configurada.
    const record = { district_id: payload.district_id, business_category: payload.business_category, importance: payload.importance };
    storage.setItem(STORAGE_KEY, JSON.stringify([...previous,record]));
    return { mode:'local' };
  } catch (err) {
    if (err instanceof Error && /registros|armazenamento|ler os/.test(err.message)) throw err;
    throw new Error('Não foi possível salvar os dados no navegador. Verifique se o armazenamento está habilitado.');
  }
}

export async function getResidentSummary() {
  const api = feedbackApiUrl();
  if (api) {
    let response;
    try { response = await fetch(`${api}/api/feedback/summary`, { signal: AbortSignal.timeout(10000) }); }
    catch { throw new Error('Não foi possível consultar o resumo na API.'); }
    if (!response.ok) throw new Error(`Erro ao consultar os relatos da API (HTTP ${response.status}).`);
    const data = await response.json();
    if (!Array.isArray(data?.items)) throw new Error('Formato de resumo inválido na API.');
    // Exibir somente itens de categorias/distritos aceitos, sem interpolar dados pessoais.
    const items = data.items.filter(item => item && districtCodePattern.test(String(item.district_id)) && VALID_CATEGORIES.has(item.business_category))
      .map(item => ({ district_id: String(item.district_id), business_category: item.business_category, total: Math.max(0, Number(item.total)||0), alta: Math.max(0, Number(item.alta)||0), media: Math.max(0, Number(item.media)||0), baixa: Math.max(0, Number(item.baixa)||0) }));
    return { mode: 'api', summary: { total: items.reduce((n,item)=>n+item.total,0), items } };
  }
  return { mode: 'local', summary: summarizeFeedback(readLocalFeedback(storageAccess())) };
}

export function clearLocalResidentNeeds() {
  const storage = storageAccess();
  if (!storage) throw new Error('Armazenamento local indisponível.');
  storage.removeItem(STORAGE_KEY);
}
