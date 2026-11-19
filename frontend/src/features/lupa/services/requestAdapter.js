import { ApiError } from '../../../shared/api/http.js';
import { isValidSessionId } from '../state/session.js';

export const MAX_MESSAGE_LENGTH = 2000;

/**
 * Categoria interna do workspace -> termo que o backend resolve no catálogo.
 * Só entram aqui categorias VERIFICADAS contra /api/lupa/categorias.
 */
export const BACKEND_CATEGORY_TERMS = Object.freeze({
  pharmacy: 'farmácia',
  gym: 'academia',
});

/** Público interno -> `contexto.objetivo` do backend. */
const OBJETIVO_BY_AUDIENCE = Object.freeze({
  empreendedor: 'empreender',
  morador: 'morador',
});

// Espelham as validações do api.py. Se o texto não passar, omitimos o campo (o backend daria 422).
const TEXT_RE = /^[A-Za-z0-9_\s\-/&,.()À-ÿ]{1,80}$/;
const DISTRICT_CODE_RE = /^\d{1,12}$/;

function cleanText(value) {
  if (typeof value !== 'string') return null;
  const v = value.trim();
  return v && TEXT_RE.test(v) ? v : null;
}

function cleanCode(value) {
  if (value === null || value === undefined) return null;
  const v = String(value).trim();
  return DISTRICT_CODE_RE.test(v) ? v : null;
}

/**
 * Converte o estado canônico do workspace no corpo do POST /api/lupa/chat.
 * - `categoria` vai SÓ na raiz (no backend, a raiz sobrescreve `contexto`).
 * - latitude/longitude nunca são enviadas por aqui.
 *
 * @param {{
 *   message: string, sessionId?: string|null,
 *   audience?: 'empreendedor'|'morador', category?: string|null,
 *   selectedDistrictCode?: string|null, selectedDistrictName?: string|null,
 *   comparisonDistrictCode?: string|null, comparisonDistrictName?: string|null,
 *   region?: string|null, investment?: number|string|null
 * }} input
 */
export function buildChatRequest(input) {
  const {
    message,
    sessionId = null,
    audience = 'empreendedor',
    category = null,
    selectedDistrictCode = null,
    selectedDistrictName = null,
    comparisonDistrictCode = null,
    comparisonDistrictName = null,
    region = null,
    investment = null,
  } = input ?? {};

  const text = typeof message === 'string' ? message.trim() : '';
  if (!text) throw new ApiError('validation', 'Escreva uma mensagem para a Lupa.');
  if (text.length > MAX_MESSAGE_LENGTH) {
    throw new ApiError('validation', `A mensagem pode ter até ${MAX_MESSAGE_LENGTH} caracteres.`);
  }

  const body = { mensagem: text };

  if (isValidSessionId(sessionId)) body.session_id = sessionId;

  if (category) {
    if (!Object.hasOwn(BACKEND_CATEGORY_TERMS, category)) {
      throw new ApiError('validation', 'Esta categoria ainda não está disponível.');
    }
    body.categoria = BACKEND_CATEGORY_TERMS[category];
  }

  const regionText = cleanText(region);
  if (regionText) body.regiao_desejada = regionText;

  if (investment !== null && investment !== undefined && investment !== '') {
    const n = Number(investment);
    if (!Number.isFinite(n) || n < 0 || n > 1e9) {
      throw new ApiError('validation', 'Informe um valor de investimento entre R$ 0 e R$ 1 bilhão.');
    }
    body.valor_investimento = n;
  }

  const contexto = {};
  if (Object.hasOwn(OBJETIVO_BY_AUDIENCE, audience)) contexto.objetivo = OBJETIVO_BY_AUDIENCE[audience];

  const selCode = cleanCode(selectedDistrictCode);
  if (selCode) {
    contexto.distrito_cd = selCode;
    const selName = cleanText(selectedDistrictName);
    if (selName) contexto.distrito_nome = selName;
  }

  const cmpCode = cleanCode(comparisonDistrictCode);
  if (cmpCode) {
    contexto.distrito_comparacao_cd = cmpCode;
    const cmpName = cleanText(comparisonDistrictName);
    if (cmpName) contexto.distrito_comparacao_nome = cmpName;
  }

  if (Object.keys(contexto).length > 0) body.contexto = contexto;

  return body;
}
