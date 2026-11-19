const raw = (import.meta.env?.VITE_API_BASE_URL || 'http://127.0.0.1:8000').trim();

/** URL base do backend, sem barra final. */
export const API_BASE_URL = raw.replace(/\/+$/, '');

/** O LangGraph + Groq + ML pode levar dezenas de segundos. Ajustar após testes reais. */
export const LUPA_TIMEOUT_MS = 60_000;