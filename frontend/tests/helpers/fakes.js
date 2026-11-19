import { readFileSync } from 'node:fs';

/** Lê uma fixture de frontend/tests/fixtures/ e devolve o JSON (cópia nova a cada chamada). */
export function loadFixture(name) {
  return JSON.parse(readFileSync(new URL(`../fixtures/${name}`, import.meta.url), 'utf8'));
}

/** Resposta HTTP com corpo JSON (ou sem corpo, se `body` for undefined). */
export function jsonResponse(status, body) {
  return new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

/**
 * Substitui globalThis.fetch. O handler recebe { url, init, index } e devolve uma Response
 * (ou lança / devolve uma Promise que rejeita).
 */
export function installFetch(handler) {
  const original = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (url, init = {}) => {
    calls.push({ url: String(url), init });
    return handler({ url: String(url), init, index: calls.length - 1 });
  };
  return {
    calls,
    restore() {
      globalThis.fetch = original;
    },
  };
}

/** Promise que só termina quando o signal for abortado (simula servidor lento). */
export function hangUntilAborted(init) {
  return new Promise((_, reject) => {
    const fail = () => {
      const error = new Error('abortado');
      error.name = 'AbortError';
      reject(error);
    };
    if (init.signal?.aborted) fail();
    else init.signal?.addEventListener('abort', fail, { once: true });
  });
}

/** sessionStorage falso em memória (o Node não tem sessionStorage de navegador). */
export function installSessionStorage() {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'sessionStorage');
  const data = new Map();
  const fake = {
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem: (key, value) => {
      data.set(key, String(value));
    },
    removeItem: (key) => {
      data.delete(key);
    },
    clear: () => data.clear(),
  };
  Object.defineProperty(globalThis, 'sessionStorage', { value: fake, configurable: true, writable: true });
  return {
    data,
    restore() {
      if (descriptor) Object.defineProperty(globalThis, 'sessionStorage', descriptor);
      else delete globalThis.sessionStorage;
    },
  };
}

/** Promise controlável de fora, para testar envios em andamento. */
export function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}
