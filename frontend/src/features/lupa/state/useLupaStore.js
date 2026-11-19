import { create } from 'zustand';
import { deleteLupaSession, sendLupaMessage } from '../services/lupaClient.js';
import { clearSessionId, getSessionId } from './session.js';

/**
 * Store da conversa com a Lupa.
 *
 * phase:   'idle' | 'sending' | 'error'
 * message: { id, role: 'user' | 'lupa', text, createdAt, status: 'pending' | 'sent' | 'failed',
 *            request?, error?, reply?, replyTo? }
 *   - mensagens do usuário guardam `request` (para o retry) e `error` quando falham;
 *   - mensagens da Lupa guardam `reply` (resposta normalizada) e `replyTo` (id da mensagem do usuário).
 */

function toErrorInfo(error) {
  if (error && typeof error === 'object' && typeof error.kind === 'string') {
    return {
      kind: error.kind,
      message: typeof error.message === 'string' && error.message ? error.message : 'Não foi possível concluir a consulta.',
      retryable: Boolean(error.retryable),
    };
  }
  return { kind: 'unknown', message: 'Algo inesperado aconteceu. Tente novamente.', retryable: true };
}

/**
 * @param {{
 *   sendMessage?: typeof sendLupaMessage,
 *   deleteSession?: typeof deleteLupaSession,
 *   getSessionId?: typeof getSessionId,
 *   clearSessionId?: typeof clearSessionId,
 * }} [deps]  injetáveis para testes (sem rede e sem Groq)
 */
export function createLupaStore(deps = {}) {
  const sendMessage = deps.sendMessage ?? sendLupaMessage;
  const deleteSession = deps.deleteSession ?? deleteLupaSession;
  const readSessionId = deps.getSessionId ?? getSessionId;
  const forgetSessionId = deps.clearSessionId ?? clearSessionId;

  let counter = 0;
  let requestSeq = 0;
  let controller = null;

  const newId = () => `m${Date.now().toString(36)}-${++counter}`;

  return create((set, get) => {
    const patchMessage = (id, patch) => (state) => ({
      messages: state.messages.map((m) => (m.id === id ? { ...m, ...patch } : m)),
    });

    /** Executa o envio de uma mensagem do usuário que já está no histórico. */
    async function run(messageId, request) {
      const seq = ++requestSeq;
      controller = new AbortController();
      const { signal } = controller;

      set((state) => ({
        phase: 'sending',
        error: null,
        ...patchMessage(messageId, { status: 'pending', error: null })(state),
      }));

      try {
        const reply = await sendMessage(request, { signal });
        if (seq !== requestSeq) return false; // resposta antiga (houve reset)
        controller = null;
        set((state) => ({
          phase: 'idle',
          error: null,
          messages: [
            ...patchMessage(messageId, { status: 'sent', error: null })(state).messages,
            {
              id: newId(),
              role: 'lupa',
              text: reply.text,
              createdAt: Date.now(),
              status: 'sent',
              reply,
              replyTo: messageId,
            },
          ],
        }));
        return true;
      } catch (caught) {
        if (seq !== requestSeq) return false;
        controller = null;
        const info = toErrorInfo(caught);
        set((state) => ({
          phase: 'error',
          error: info,
          ...patchMessage(messageId, { status: 'failed', error: info })(state),
        }));
        return false;
      }
    }

    return {
      messages: [],
      phase: 'idle',
      error: null,

      /**
       * Envia uma nova mensagem. Ignora se já houver envio em andamento ou texto vazio.
       * @param {Parameters<typeof sendLupaMessage>[0]} input  { message, ...contexto do workspace }
       * @returns {Promise<boolean>} true se a Lupa respondeu com sucesso
       */
      async send(input) {
        if (get().phase === 'sending') return false;
        const text = typeof input?.message === 'string' ? input.message.trim() : '';
        if (!text) return false;

        const request = { ...input, message: text };
        const id = newId();
        set((state) => ({
          messages: [
            ...state.messages,
            { id, role: 'user', text, createdAt: Date.now(), status: 'pending', request, error: null },
          ],
        }));
        return run(id, request);
      },

      /**
       * Reenvia uma mensagem que falhou, sem duplicá-la no histórico.
       * Sem `messageId`, usa a última mensagem do usuário com falha.
       * @returns {Promise<boolean>}
       */
      async retry(messageId) {
        if (get().phase === 'sending') return false;
        const { messages } = get();
        const target = messageId
          ? messages.find((m) => m.id === messageId)
          : [...messages].reverse().find((m) => m.role === 'user' && m.status === 'failed');
        if (!target || target.role !== 'user' || target.status !== 'failed' || !target.request) return false;
        return run(target.id, target.request);
      },

      /** Cancela o envio em andamento. A mensagem fica como falha e pode ser reenviada. */
      cancel() {
        if (controller) controller.abort();
      },

      /**
       * Reinicia a conversa: cancela envio pendente, limpa histórico e sessão local
       * e tenta apagar a sessão no backend (falha remota não bloqueia o reset local).
       * @returns {Promise<{ remoteDeleted: boolean, remoteError?: boolean }>}
       */
      async reset() {
        requestSeq += 1; // invalida respostas em voo
        if (controller) controller.abort();
        controller = null;

        const oldSessionId = readSessionId();
        forgetSessionId();
        set({ messages: [], phase: 'idle', error: null });

        if (!oldSessionId) return { remoteDeleted: false };
        try {
          const result = await deleteSession(oldSessionId);
          return { remoteDeleted: Boolean(result?.deleted) };
        } catch {
          return { remoteDeleted: false, remoteError: true };
        }
      },
    };
  });
}

/** Instância usada pela interface. */
export const useLupaStore = createLupaStore();
