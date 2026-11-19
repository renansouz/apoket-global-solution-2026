import { ApiError, deleteJson, postJson } from '../../../shared/api/http.js';
import { LUPA_TIMEOUT_MS } from '../../../shared/api/config.js';
import { ensureSessionId, isValidSessionId, saveSessionId } from '../state/session.js';
import { buildChatRequest } from './requestAdapter.js';
import { readWirePayload } from './wireFormat.js';
import { parseLupaResponse } from '../schemas/lupaResponse.js';

function backendError() {
  return new ApiError(
    'backend_error',
    'A Lupa não conseguiu concluir esta consulta. Tente novamente em instantes.',
    { retryable: true },
  );
}

/**
 * Envia uma mensagem à Lupa e devolve a resposta validada e normalizada,
 * com `warnings` (avisos textuais do backend, quando existirem).
 * Erros chegam como ApiError (kind: timeout, network, busy, rate_limit, validation,
 * upstream, server, invalid_json, invalid_response, backend_error, aborted...).
 *
 * @param {Parameters<typeof buildChatRequest>[0]} input  estado do workspace + mensagem
 * @param {{ signal?: AbortSignal }} [options]
 */
export async function sendLupaMessage(input, { signal } = {}) {
  const sessionId = ensureSessionId();
  const body = buildChatRequest({ ...input, sessionId });
  const raw = await postJson('/api/lupa/chat', body, { timeoutMs: LUPA_TIMEOUT_MS, signal });

  // Aceita o formato canônico e o formato embrulhado (status/message/detalhes).
  const { payload, warnings, rejected } = readWirePayload(raw);

  // Resposta marcada com status diferente de "ok": não é sucesso, mas a sessão é preservada.
  if (rejected) {
    if (isValidSessionId(payload?.session_id)) saveSessionId(payload.session_id);
    throw backendError();
  }

  const parsed = parseLupaResponse(payload);

  // O backend pode substituir um ID inválido: guardamos sempre o que ele devolveu.
  if (parsed.sessionId) saveSessionId(parsed.sessionId);

  // O backend pode responder HTTP 200 com `metadados.erro` preenchido.
  // Isso não é uma resposta de sucesso e não deve ser exibido como recomendação.
  if (parsed.meta.hasError) throw backendError();

  return { ...parsed, warnings };
}

/**
 * Apaga o histórico da sessão no backend (DELETE /api/lupa/sessions/{id}).
 * Sessão inexistente (404) não é falha: devolve { deleted: false, reason: 'not_found' }.
 * Outros erros são lançados como ApiError.
 *
 * @param {string | null} sessionId
 * @param {{ signal?: AbortSignal }} [options]
 * @returns {Promise<{ deleted: boolean, reason?: 'invalid_id' | 'not_found' }>}
 */
export async function deleteLupaSession(sessionId, { signal } = {}) {
  if (!isValidSessionId(sessionId)) return { deleted: false, reason: 'invalid_id' };
  try {
    await deleteJson(`/api/lupa/sessions/${encodeURIComponent(sessionId)}`, { signal });
    return { deleted: true };
  } catch (error) {
    if (error instanceof ApiError && error.kind === 'not_found') {
      return { deleted: false, reason: 'not_found' };
    }
    throw error;
  }
}
