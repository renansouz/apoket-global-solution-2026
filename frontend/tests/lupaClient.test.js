import { afterEach, beforeEach, test } from 'node:test';
import assert from 'node:assert/strict';
import { ApiError, postJson } from '../src/shared/api/http.js';
import { deleteLupaSession, sendLupaMessage } from '../src/features/lupa/services/lupaClient.js';
import { getSessionId } from '../src/features/lupa/state/session.js';
import { hangUntilAborted, installFetch, installSessionStorage, jsonResponse, loadFixture } from './helpers/fakes.js';

const BACKEND_SESSION = 'sessao-do-backend-123';

/** Corpo de resposta baseado na fixture real, com session_id válido e mutação opcional. */
function chatBody(mutate) {
  const body = loadFixture('lupa-chat-pharmacy.json');
  body.session_id = BACKEND_SESSION;
  if (mutate) mutate(body);
  return body;
}

let storage;
let net = null;

beforeEach(() => {
  storage = installSessionStorage();
});

afterEach(() => {
  net?.restore();
  net = null;
  storage.restore();
});

function mockFetch(handler) {
  net = installFetch(handler);
  return net;
}

async function expectApiError(promise, kind, extra = {}) {
  await assert.rejects(promise, (error) => {
    assert.ok(error instanceof ApiError, 'deveria ser ApiError');
    assert.equal(error.kind, kind);
    for (const [key, value] of Object.entries(extra)) assert.equal(error[key], value);
    return true;
  });
}

/* ---------- envio, sessão e request ---------- */

test('envia POST /api/lupa/chat com mensagem, session_id e cabeçalho JSON', async () => {
  const { calls } = mockFetch(() => jsonResponse(200, chatBody()));
  const reply = await sendLupaMessage({ message: '  Onde abrir uma farmácia?  ' });

  assert.equal(calls.length, 1);
  assert.ok(calls[0].url.endsWith('/api/lupa/chat'));
  assert.equal(calls[0].init.method, 'POST');
  assert.equal(calls[0].init.headers['Content-Type'], 'application/json');

  const body = JSON.parse(calls[0].init.body);
  assert.equal(body.mensagem, 'Onde abrir uma farmácia?');
  assert.match(body.session_id, /^[A-Za-z0-9_-]{8,64}$/);
  assert.equal(typeof reply.text, 'string');
});

test('guarda o session_id devolvido pelo backend e o reutiliza na mensagem seguinte', async () => {
  const { calls } = mockFetch(() => jsonResponse(200, chatBody()));

  await sendLupaMessage({ message: 'primeira' });
  assert.equal(getSessionId(), BACKEND_SESSION);

  await sendLupaMessage({ message: 'segunda' });
  assert.equal(JSON.parse(calls[1].init.body).session_id, BACKEND_SESSION);
});

test('converte categoria e distrito selecionado no payload do backend', async () => {
  const { calls } = mockFetch(() => jsonResponse(200, chatBody()));
  await sendLupaMessage({
    message: 'Compare com este distrito',
    audience: 'empreendedor',
    category: 'pharmacy',
    selectedDistrictCode: '355030825',
    selectedDistrictName: 'Cidade Tiradentes',
  });

  const body = JSON.parse(calls[0].init.body);
  assert.equal(body.categoria, 'farmácia');
  assert.equal(body.contexto.objetivo, 'empreender');
  assert.equal(body.contexto.distrito_cd, '355030825');
  assert.equal(body.contexto.distrito_nome, 'Cidade Tiradentes');
});

test('categoria sem suporte verificado é recusada antes de chamar a rede', async () => {
  const { calls } = mockFetch(() => jsonResponse(200, chatBody()));
  await expectApiError(sendLupaMessage({ message: 'oi', category: 'restaurant' }), 'validation');
  assert.equal(calls.length, 0);
});

test('mensagem vazia é recusada antes de chamar a rede', async () => {
  const { calls } = mockFetch(() => jsonResponse(200, chatBody()));
  await expectApiError(sendLupaMessage({ message: '   ' }), 'validation');
  assert.equal(calls.length, 0);
});

/* ---------- erros HTTP ---------- */

const HTTP_CASES = [
  { name: 'HTTP 400 vira bad_request', status: 400, body: { detail: 'Requisição inválida.' }, kind: 'bad_request', retryable: false },
  { name: 'HTTP 404 vira not_found', status: 404, body: { detail: 'Not Found' }, kind: 'not_found', retryable: false },
  { name: 'HTTP 422 vira validation', status: 422, body: { detail: [{ msg: 'x' }] }, kind: 'validation', retryable: false },
  { name: 'HTTP 429 de sessão ocupada vira busy', status: 429, body: { detail: 'A Lupa ainda está respondendo à mensagem anterior.' }, kind: 'busy', retryable: true },
  { name: 'HTTP 429 de limite do provedor vira rate_limit', status: 429, body: { detail: 'Limite do provedor atingido.' }, kind: 'rate_limit', retryable: true },
  { name: 'HTTP 429 sem detalhe vira rate_limit', status: 429, body: {}, kind: 'rate_limit', retryable: true },
  { name: 'HTTP 500 vira server e não expõe o detalhe técnico', status: 500, body: { detail: 'Traceback secreto' }, kind: 'server', retryable: true },
  { name: 'HTTP 502 vira upstream', status: 502, body: { detail: 'Falha no modelo.' }, kind: 'upstream', retryable: true },
];

for (const item of HTTP_CASES) {
  test(item.name, async () => {
    mockFetch(() => jsonResponse(item.status, item.body));
    await assert.rejects(sendLupaMessage({ message: 'oi' }), (error) => {
      assert.ok(error instanceof ApiError);
      assert.equal(error.kind, item.kind);
      assert.equal(error.status, item.status);
      assert.equal(error.retryable, item.retryable);
      assert.doesNotMatch(error.message, /Traceback/);
      return true;
    });
  });
}

/* ---------- rede, JSON e contrato ---------- */

test('falha de rede vira network (retryable)', async () => {
  mockFetch(() => {
    throw new TypeError('fetch failed');
  });
  await expectApiError(sendLupaMessage({ message: 'oi' }), 'network', { retryable: true });
});

test('corpo que não é JSON vira invalid_json', async () => {
  mockFetch(() => new Response('<html>oops</html>', { status: 200 }));
  await expectApiError(sendLupaMessage({ message: 'oi' }), 'invalid_json');
});

test('JSON sem resposta_texto vira invalid_response', async () => {
  mockFetch(() => jsonResponse(200, { session_id: BACKEND_SESSION }));
  await expectApiError(sendLupaMessage({ message: 'oi' }), 'invalid_response');
});

test('HTTP 200 com metadados.erro vira backend_error, mas o session_id é preservado', async () => {
  mockFetch(() =>
    jsonResponse(
      200,
      chatBody((b) => {
        b.metadados.erro = true;
      }),
    ),
  );
  await expectApiError(sendLupaMessage({ message: 'oi' }), 'backend_error', { retryable: true });
  assert.equal(getSessionId(), BACKEND_SESSION);
});

test('recomendacao null é aceita (resposta sem recomendação territorial)', async () => {
  mockFetch(() =>
    jsonResponse(
      200,
      chatBody((b) => {
        b.recomendacao = null;
      }),
    ),
  );
  const reply = await sendLupaMessage({ message: 'oi' });
  assert.equal(reply.recommendation, null);
  assert.equal(typeof reply.text, 'string');
});

test('indicador sem valor continua null (nunca vira 0)', async () => {
  mockFetch(() =>
    jsonResponse(
      200,
      chatBody((b) => {
        b.recomendacao.indicadores[0].valor = null;
      }),
    ),
  );
  const reply = await sendLupaMessage({ message: 'oi' });
  const first = reply.recommendation.indicators[0];
  assert.equal(first.value, null);
  assert.equal(first.valueNumber, null);
});

test('fixture real: sem avisos de schema, ranking com 3 itens e indicadores presentes', async () => {
  mockFetch(() => jsonResponse(200, chatBody()));
  const reply = await sendLupaMessage({ message: 'Onde abrir uma farmácia?' });
  assert.deepEqual(reply.issues, []);
  assert.equal(reply.ranking.length, 3);
  assert.notEqual(reply.recommendation, null);
  assert.ok(reply.recommendation.indicators.length > 0);
  assert.ok(reply.text.length > 0);
});

/* ---------- timeout e cancelamento ---------- */

test('timeout vira timeout (retryable)', async () => {
  mockFetch(({ init }) => hangUntilAborted(init));
  await expectApiError(postJson('/api/lupa/chat', {}, { timeoutMs: 20 }), 'timeout', { retryable: true });
});

test('cancelamento externo vira aborted (não retryable)', async () => {
  mockFetch(({ init }) => hangUntilAborted(init));
  const controller = new AbortController();
  const pending = postJson('/api/lupa/chat', {}, { timeoutMs: 5000, signal: controller.signal });
  controller.abort();
  await expectApiError(pending, 'aborted', { retryable: false });
});

/* ---------- DELETE de sessão ---------- */

test('deleteLupaSession chama DELETE /api/lupa/sessions/{id}', async () => {
  const { calls } = mockFetch(() => jsonResponse(200, { ok: true }));
  const result = await deleteLupaSession(BACKEND_SESSION);
  assert.deepEqual(result, { deleted: true });
  assert.equal(calls[0].init.method, 'DELETE');
  assert.ok(calls[0].url.endsWith(`/api/lupa/sessions/${BACKEND_SESSION}`));
});

test('deleteLupaSession aceita resposta 204 sem corpo', async () => {
  mockFetch(() => new Response(null, { status: 204 }));
  assert.deepEqual(await deleteLupaSession(BACKEND_SESSION), { deleted: true });
});

test('deleteLupaSession trata 404 como sessão inexistente, sem erro', async () => {
  mockFetch(() => jsonResponse(404, { detail: 'Not Found' }));
  assert.deepEqual(await deleteLupaSession(BACKEND_SESSION), { deleted: false, reason: 'not_found' });
});

test('deleteLupaSession propaga erro 500', async () => {
  mockFetch(() => jsonResponse(500, { detail: 'boom' }));
  await expectApiError(deleteLupaSession(BACKEND_SESSION), 'server');
});

test('deleteLupaSession ignora ID inválido sem chamar a rede', async () => {
  const { calls } = mockFetch(() => jsonResponse(200, {}));
  assert.deepEqual(await deleteLupaSession('x'), { deleted: false, reason: 'invalid_id' });
  assert.deepEqual(await deleteLupaSession(null), { deleted: false, reason: 'invalid_id' });
  assert.equal(calls.length, 0);
});
