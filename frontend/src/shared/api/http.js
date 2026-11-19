import { API_BASE_URL } from './config.js';

/**
 * kind: 'timeout' | 'aborted' | 'network' | 'busy' | 'rate_limit' | 'validation'
 *     | 'upstream' | 'server' | 'bad_request' | 'not_found' | 'invalid_json'
 *     | 'invalid_response' | 'backend_error' | 'http'
 */
export class ApiError extends Error {
  constructor(kind, message, { status = null, retryable = false } = {}) {
    super(message);
    this.name = 'ApiError';
    this.kind = kind;
    this.status = status;
    this.retryable = retryable;
  }
}

function detailText(body) {
  const d = body?.detail;
  return typeof d === 'string' && d.trim() ? d.trim() : null;
}

function errorFromResponse(status, body) {
  const detail = detailText(body);

  if (status === 429) {
    // O backend usa 429 para "sessão ocupada" e para "limite do provedor".
    const busy = detail ? /respondendo/i.test(detail) : false;
    return new ApiError(
      busy ? 'busy' : 'rate_limit',
      detail || 'Muitas solicitações no momento. Tente novamente em instantes.',
      { status, retryable: true },
    );
  }
  if (status === 422) {
    return new ApiError('validation', 'Não consegui enviar esta mensagem. Revise o texto e o contexto selecionado.', {
      status,
    });
  }
  if (status === 404) {
    return new ApiError('not_found', 'Recurso não encontrado.', { status });
  }
  if (status === 400) {
    return new ApiError('bad_request', detail || 'Requisição inválida.', { status });
  }
  if (status === 502) {
    return new ApiError('upstream', detail || 'Não foi possível falar com o modelo de linguagem.', {
      status,
      retryable: true,
    });
  }
  if (status >= 500) {
    // Não exibimos o detalhe técnico do servidor.
    return new ApiError('server', 'A Lupa encontrou um erro interno. Tente novamente em instantes.', {
      status,
      retryable: true,
    });
  }
  return new ApiError('http', `O serviço respondeu com HTTP ${status}.`, { status });
}

/**
 * Requisição JSON com timeout e cancelamento.
 * @param {'POST' | 'DELETE'} method
 * @param {string} path  ex.: '/api/lupa/chat'
 * @param {{ body?: unknown, timeoutMs?: number, signal?: AbortSignal, allowEmpty?: boolean }} [options]
 * @returns {Promise<unknown>} JSON da resposta (null se vazio e allowEmpty)
 */
async function requestJson(method, path, { body, timeoutMs = 30_000, signal, allowEmpty = false } = {}) {
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  const onExternalAbort = () => controller.abort();
  if (signal) {
    if (signal.aborted) controller.abort();
    else signal.addEventListener('abort', onExternalAbort, { once: true });
  }

  const hasBody = body !== undefined;

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: hasBody ? { 'Content-Type': 'application/json' } : undefined,
      body: hasBody ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
  } catch (error) {
    if (error?.name === 'AbortError') {
      throw timedOut
        ? new ApiError('timeout', 'A Lupa demorou mais do que o esperado para responder.', { retryable: true })
        : new ApiError('aborted', 'Consulta cancelada.');
    }
    throw new ApiError(
      'network',
      'Não consegui conectar ao serviço da Lupa. Verifique se o backend está ligado.',
      { retryable: true },
    );
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener('abort', onExternalAbort);
  }

  let json = null;
  let jsonOk = true;
  try {
    const text = await response.text();
    if (text.trim() === '') {
      jsonOk = allowEmpty;
    } else {
      json = JSON.parse(text);
    }
  } catch {
    jsonOk = false;
  }

  if (!response.ok) throw errorFromResponse(response.status, jsonOk ? json : null);
  if (!jsonOk) throw new ApiError('invalid_json', 'O serviço respondeu em um formato inesperado.');
  return json;
}

/**
 * POST JSON com timeout e cancelamento.
 * @param {string} path  ex.: '/api/lupa/chat'
 * @param {unknown} body
 * @param {{ timeoutMs?: number, signal?: AbortSignal }} [options]
 * @returns {Promise<unknown>} JSON da resposta
 */
export function postJson(path, body, { timeoutMs = 30_000, signal } = {}) {
  return requestJson('POST', path, { body, timeoutMs, signal });
}

/**
 * DELETE com timeout e cancelamento. Aceita resposta sem corpo (ex.: 204).
 * @param {string} path  ex.: '/api/lupa/sessions/abc'
 * @param {{ timeoutMs?: number, signal?: AbortSignal }} [options]
 * @returns {Promise<unknown>} JSON da resposta, ou null se vazia
 */
export function deleteJson(path, { timeoutMs = 10_000, signal } = {}) {
  return requestJson('DELETE', path, { timeoutMs, signal, allowEmpty: true });
}
