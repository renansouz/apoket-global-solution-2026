import { afterEach, beforeEach, test } from 'node:test';
import assert from 'node:assert/strict';
import { ApiError } from '../src/shared/api/http.js';
import { readWirePayload } from '../src/features/lupa/services/wireFormat.js';
import { sendLupaMessage } from '../src/features/lupa/services/lupaClient.js';
import { getSessionId } from '../src/features/lupa/state/session.js';
import { installFetch, installSessionStorage, jsonResponse, loadFixture } from './helpers/fakes.js';

const WRAPPED_SESSION = '00af4897-bb27-49a3-9497-83db070ae25e';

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

/* ---------- readWirePayload ---------- */

test('formato canônico passa sem alteração', () => {
  const raw = loadFixture('lupa-chat-pharmacy.json');
  const { payload, warnings, rejected } = readWirePayload(raw);
  assert.equal(payload, raw);
  assert.deepEqual(warnings, []);
  assert.equal(rejected, false);
});

test('formato embrulhado sobe message e detalhes para o formato canônico', () => {
  const raw = loadFixture('lupa-chat-wrapped.json');
  const { payload, warnings, rejected } = readWirePayload(raw);
  assert.equal(rejected, false);
  assert.equal(payload.resposta_texto, raw.message);
  assert.equal(payload.session_id, raw.session_id);
  assert.equal(payload.recomendacao, raw.detalhes.recomendacao);
  assert.equal(payload.ranking, raw.detalhes.ranking);
  assert.equal(payload.slots, raw.detalhes.slots);
  assert.equal(payload.metadados, raw.detalhes.metadados);
  assert.equal(warnings.length, 2);
});

test('formato embrulhado com status diferente de ok é marcado como rejeitado', () => {
  const raw = loadFixture('lupa-chat-wrapped.json');
  raw.status = 'erro';
  assert.equal(readWirePayload(raw).rejected, true);
});

test('warnings inválidos são descartados (só strings não vazias)', () => {
  const raw = loadFixture('lupa-chat-wrapped.json');
  raw.warnings = ['  aviso  ', '', 3, null, { a: 1 }];
  assert.deepEqual(readWirePayload(raw).warnings, ['aviso']);
});

test('entrada que não é objeto é devolvida como está', () => {
  assert.equal(readWirePayload(null).payload, null);
  assert.equal(readWirePayload('x').payload, 'x');
  assert.deepEqual(readWirePayload([1]).payload, [1]);
});

/* ---------- sendLupaMessage com o formato embrulhado ---------- */

test('resposta embrulhada real é lida sem avisos de schema', async () => {
  net = installFetch(() => jsonResponse(200, loadFixture('lupa-chat-wrapped.json')));
  const reply = await sendLupaMessage({ message: 'farmacia em zona leste', category: 'pharmacy' });

  assert.deepEqual(reply.issues, []);
  assert.equal(reply.recommendation.districtName, 'Grajaú');
  assert.equal(reply.recommendation.districtCode, '355030830');
  assert.equal(reply.recommendation.indicators.length, 8);
  assert.equal(reply.ranking.length, 5);
  assert.equal(reply.alternatives.length, 2);
  assert.equal(reply.followUps.length, 3);
  assert.equal(reply.warnings.length, 2);
  assert.equal(reply.meta.textSource, 'llm');
  assert.equal(reply.slots.investment, 10000);
  assert.equal(getSessionId(), WRAPPED_SESSION);
});

test('score de triagem (ML) fica como estimativa_modelo e o ranking separa score de final', async () => {
  net = installFetch(() => jsonResponse(200, loadFixture('lupa-chat-wrapped.json')));
  const reply = await sendLupaMessage({ message: 'oi' });

  const score = reply.recommendation.indicators.find((i) => i.name.startsWith('Score de triagem'));
  assert.equal(score.kind, 'model_estimate');
  assert.equal(score.valueNumber, 76.7);
  assert.equal(reply.ranking[0].triageScore, 76.7);
  assert.equal(reply.ranking[0].finalScore, 92.5);
});

test('formato embrulhado com status de erro vira backend_error e preserva a sessão', async () => {
  net = installFetch(() => {
    const raw = loadFixture('lupa-chat-wrapped.json');
    raw.status = 'erro';
    return jsonResponse(200, raw);
  });
  await assert.rejects(sendLupaMessage({ message: 'oi' }), (error) => {
    assert.ok(error instanceof ApiError);
    assert.equal(error.kind, 'backend_error');
    return true;
  });
  assert.equal(getSessionId(), WRAPPED_SESSION);
});

test('formato embrulhado sem message continua sendo invalid_response', async () => {
  net = installFetch(() => jsonResponse(200, { status: 'ok', detalhes: {} }));
  await assert.rejects(sendLupaMessage({ message: 'oi' }), (error) => {
    assert.ok(error instanceof ApiError);
    assert.equal(error.kind, 'invalid_response');
    return true;
  });
});

test('formato canônico continua devolvendo warnings vazios', async () => {
  net = installFetch(() => jsonResponse(200, loadFixture('lupa-chat-pharmacy.json')));
  const reply = await sendLupaMessage({ message: 'oi' });
  assert.deepEqual(reply.warnings, []);
});
