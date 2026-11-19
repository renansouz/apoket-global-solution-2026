import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createLupaStore } from '../src/features/lupa/state/useLupaStore.js';
import { deferred } from './helpers/fakes.js';

const SESSION = 'sessao-de-teste-1';

function makeStore(overrides = {}) {
  const calls = { send: [], delete: [], cleared: 0 };
  const store = createLupaStore({
    sendMessage: async (request) => {
      calls.send.push(request);
      return { text: `resposta a ${request.message}`, sessionId: null };
    },
    deleteSession: async (id) => {
      calls.delete.push(id);
      return { deleted: true };
    },
    getSessionId: () => SESSION,
    clearSessionId: () => {
      calls.cleared += 1;
    },
    ...overrides,
  });
  return { store, calls };
}

const state = (store) => store.getState();
const shape = (store) => state(store).messages.map((m) => `${m.role}:${m.status}`);

function apiError(kind, retryable = true) {
  return Object.assign(new Error(`erro ${kind}`), { kind, retryable });
}

test('envio com sucesso: mensagem do usuário e resposta da Lupa', async () => {
  const { store, calls } = makeStore();
  assert.equal(await state(store).send({ message: '  olá  ' }), true);

  assert.equal(state(store).phase, 'idle');
  assert.equal(state(store).error, null);
  assert.deepEqual(shape(store), ['user:sent', 'lupa:sent']);
  assert.equal(state(store).messages[0].text, 'olá');
  assert.equal(state(store).messages[1].text, 'resposta a olá');
  assert.equal(state(store).messages[1].replyTo, state(store).messages[0].id);
  assert.equal(calls.send.length, 1);
});

test('texto vazio é ignorado', async () => {
  const { store, calls } = makeStore();
  assert.equal(await state(store).send({ message: '   ' }), false);
  assert.equal(await state(store).send({}), false);
  assert.equal(state(store).messages.length, 0);
  assert.equal(calls.send.length, 0);
});

test('bloqueia envio duplicado enquanto uma consulta está em andamento', async () => {
  const gate = deferred();
  let sends = 0;
  const { store } = makeStore({
    sendMessage: () => {
      sends += 1;
      return gate.promise;
    },
  });

  const first = state(store).send({ message: 'um' });
  assert.equal(state(store).phase, 'sending');
  assert.equal(await state(store).send({ message: 'dois' }), false);
  assert.equal(sends, 1);
  assert.equal(state(store).messages.length, 1);
  assert.equal(state(store).messages[0].status, 'pending');

  gate.resolve({ text: 'ok', sessionId: null });
  assert.equal(await first, true);
  assert.deepEqual(shape(store), ['user:sent', 'lupa:sent']);
});

test('falha preserva a mensagem e o retry não a duplica', async () => {
  let attempts = 0;
  const { store } = makeStore({
    sendMessage: async () => {
      attempts += 1;
      if (attempts === 1) throw apiError('network');
      return { text: 'voltou', sessionId: null };
    },
  });

  assert.equal(await state(store).send({ message: 'olá' }), false);
  assert.equal(state(store).phase, 'error');
  assert.equal(state(store).error.kind, 'network');
  assert.equal(state(store).error.retryable, true);
  assert.deepEqual(shape(store), ['user:failed']);
  assert.equal(state(store).messages[0].text, 'olá');
  assert.equal(state(store).messages[0].error.kind, 'network');

  assert.equal(await state(store).retry(), true);
  assert.equal(state(store).phase, 'idle');
  assert.equal(state(store).error, null);
  assert.deepEqual(shape(store), ['user:sent', 'lupa:sent']);
  assert.equal(state(store).messages.length, 2);
  assert.equal(attempts, 2);
});

test('retry sem mensagem com falha não faz nada', async () => {
  const { store, calls } = makeStore();
  assert.equal(await state(store).retry(), false);
  await state(store).send({ message: 'olá' });
  assert.equal(await state(store).retry(), false);
  assert.equal(calls.send.length, 1);
});

test('retry é bloqueado durante um envio em andamento', async () => {
  let attempts = 0;
  const gate = deferred();
  const { store } = makeStore({
    sendMessage: () => {
      attempts += 1;
      if (attempts === 1) return Promise.reject(apiError('timeout'));
      return gate.promise;
    },
  });

  await state(store).send({ message: 'olá' });
  const retrying = state(store).retry();
  assert.equal(state(store).phase, 'sending');
  assert.equal(await state(store).retry(), false);
  assert.equal(attempts, 2);

  gate.resolve({ text: 'ok', sessionId: null });
  assert.equal(await retrying, true);
});

test('cancel interrompe o envio, mantém a mensagem e permite reenviar', async () => {
  let attempts = 0;
  const { store } = makeStore({
    sendMessage: (request, { signal }) => {
      attempts += 1;
      if (attempts === 1) {
        return new Promise((_, reject) => {
          signal.addEventListener('abort', () => reject(apiError('aborted', false)), { once: true });
        });
      }
      return Promise.resolve({ text: 'ok', sessionId: null });
    },
  });

  const pending = state(store).send({ message: 'olá' });
  state(store).cancel();
  assert.equal(await pending, false);
  assert.equal(state(store).phase, 'error');
  assert.equal(state(store).error.kind, 'aborted');
  assert.deepEqual(shape(store), ['user:failed']);

  assert.equal(await state(store).retry(), true);
  assert.deepEqual(shape(store), ['user:sent', 'lupa:sent']);
});

test('erro que não é ApiError vira kind unknown', async () => {
  const { store } = makeStore({
    sendMessage: async () => {
      throw new Error('algo estranho');
    },
  });
  assert.equal(await state(store).send({ message: 'olá' }), false);
  assert.equal(state(store).error.kind, 'unknown');
  assert.equal(state(store).error.retryable, true);
  assert.doesNotMatch(state(store).error.message, /estranho/);
});

test('reset limpa histórico e sessão local e apaga a sessão no backend', async () => {
  const { store, calls } = makeStore();
  await state(store).send({ message: 'olá' });

  const result = await state(store).reset();
  assert.deepEqual(result, { remoteDeleted: true });
  assert.deepEqual(calls.delete, [SESSION]);
  assert.equal(calls.cleared, 1);
  assert.equal(state(store).messages.length, 0);
  assert.equal(state(store).phase, 'idle');
  assert.equal(state(store).error, null);
});

test('reset durante um envio descarta a resposta que chegar depois', async () => {
  const gate = deferred();
  const { store } = makeStore({ sendMessage: () => gate.promise });

  const pending = state(store).send({ message: 'olá' });
  await state(store).reset();
  assert.equal(state(store).messages.length, 0);

  gate.resolve({ text: 'resposta tardia', sessionId: null });
  assert.equal(await pending, false);
  assert.equal(state(store).messages.length, 0);
  assert.equal(state(store).phase, 'idle');
});

test('reset conclui localmente mesmo se o DELETE remoto falhar', async () => {
  const { store, calls } = makeStore({
    deleteSession: async () => {
      throw apiError('network');
    },
  });
  await state(store).send({ message: 'olá' });

  const result = await state(store).reset();
  assert.deepEqual(result, { remoteDeleted: false, remoteError: true });
  assert.equal(calls.cleared, 1);
  assert.equal(state(store).messages.length, 0);
});

test('reset sem sessão não chama o backend', async () => {
  const { store, calls } = makeStore({ getSessionId: () => null });
  const result = await state(store).reset();
  assert.deepEqual(result, { remoteDeleted: false });
  assert.equal(calls.delete.length, 0);
});
