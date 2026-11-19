const KEY = 'apoket_lupa_session_v1';
// Mesmo padrão do backend (api.py): ^[A-Za-z0-9_\-]{8,64}$
const SESSION_RE = /^[A-Za-z0-9_-]{8,64}$/;

export function isValidSessionId(value) {
  return typeof value === 'string' && SESSION_RE.test(value);
}

function randomId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
}

/** @returns {string | null} */
export function getSessionId() {
  try {
    const stored = sessionStorage.getItem(KEY);
    return isValidSessionId(stored) ? stored : null;
  } catch {
    return null;
  }
}

/** Guarda o ID devolvido pelo backend (ele pode substituir um ID inválido). */
export function saveSessionId(id) {
  if (!isValidSessionId(id)) return false;
  try {
    sessionStorage.setItem(KEY, id);
    return true;
  } catch {
    return false;
  }
}

/** Retorna o ID existente ou cria um novo. */
export function ensureSessionId() {
  const existing = getSessionId();
  if (existing) return existing;
  const id = randomId();
  saveSessionId(id);
  return id;
}

export function clearSessionId() {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    /* ignora */
  }
}