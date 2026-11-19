/**
 * Adaptador do formato "de rede" da Lupa para o formato que parseLupaResponse espera.
 *
 * Formato canônico (usado pela UI):
 *   { session_id, pergunta, resposta_texto, recomendacao, alternativas, ranking,
 *     perguntas_de_acompanhamento, fontes, slots, metadados }
 *
 * Formato "embrulhado" (observado em api.py modificado):
 *   { status, message, warnings, audience, context, source_indicators, session_id,
 *     detalhes: { recomendacao, alternativas, ranking, perguntas_de_acompanhamento, slots, metadados } }
 *
 * Qualquer um dos dois chega à UI como o canônico. Nada é calculado aqui.
 */

function isPlainObject(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function cleanWarnings(value) {
  if (!Array.isArray(value)) return [];
  return value
    .filter((item) => typeof item === 'string')
    .map((item) => item.trim())
    .filter(Boolean);
}

/**
 * @param {unknown} raw  JSON de POST /api/lupa/chat
 * @returns {{ payload: unknown, warnings: string[], rejected: boolean }}
 *   payload  — no formato canônico (ou o próprio `raw`, se não for reconhecível)
 *   warnings — avisos textuais enviados pelo backend
 *   rejected — true se o formato embrulhado traz `status` diferente de "ok"
 */
export function readWirePayload(raw) {
  if (!isPlainObject(raw)) return { payload: raw, warnings: [], rejected: false };

  const warnings = cleanWarnings(raw.warnings);
  const canonical = Object.hasOwn(raw, 'resposta_texto');
  const wrapped = !canonical && typeof raw.message === 'string';

  if (!wrapped) return { payload: raw, warnings, rejected: false };

  const details = isPlainObject(raw.detalhes) ? raw.detalhes : {};
  const status = typeof raw.status === 'string' ? raw.status.trim().toLowerCase() : null;

  return {
    payload: {
      session_id: raw.session_id,
      pergunta: details.pergunta,
      resposta_texto: raw.message,
      recomendacao: details.recomendacao,
      alternativas: details.alternativas,
      ranking: details.ranking,
      perguntas_de_acompanhamento: details.perguntas_de_acompanhamento,
      fontes: details.fontes,
      slots: details.slots,
      metadados: details.metadados,
    },
    warnings,
    rejected: status !== null && status !== 'ok',
  };
}
