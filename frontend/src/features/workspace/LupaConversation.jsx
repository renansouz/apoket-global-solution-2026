import { forwardRef, useEffect, useImperativeHandle, useMemo, useRef, useState } from 'react';
import Button from '../../shared/ui/Button.jsx';
import LupaMascot from '../lupa/components/LupaMascot.jsx';
import LupaMessage from '../lupa/components/LupaMessage.jsx';
import { MAX_MESSAGE_LENGTH } from '../lupa/services/requestAdapter.js';
import { useLupaStore } from '../lupa/state/useLupaStore.js';
import './WorkspacePage.css';

/** Só categorias VERIFICADAS contra /api/lupa/categorias entram aqui. */
const CATEGORY_OPTIONS = [
  { key: 'pharmacy', label: 'Farmácias' },
  { key: 'gym', label: 'Academias' },
];

const CATEGORY_LABELS = Object.fromEntries(CATEGORY_OPTIONS.map((c) => [c.key, c.label]));

// Evite "10 mil" nos exemplos: o backend ainda pode ler isso como valor de investimento.
const SUGGESTIONS = [
  { category: 'pharmacy', text: 'Onde há menos farmácias mapeadas em relação à população?' },
  { category: 'gym', text: 'Quais distritos têm menos academias mapeadas para a sua população?' },
];

const ERROR_TITLES = {
  busy: 'A Lupa ainda está respondendo',
  rate_limit: 'Muitas solicitações',
  timeout: 'A Lupa demorou para responder',
  network: 'Sem conexão com a Lupa',
  upstream: 'Falha no modelo de linguagem',
  server: 'Erro interno da Lupa',
  backend_error: 'Consulta não concluída',
  invalid_response: 'Resposta em formato inesperado',
  aborted: 'Consulta cancelada',
  validation: 'Mensagem não enviada',
  bad_request: 'Requisição inválida',
};

const MAX_TEXTAREA_HEIGHT = 200;

function prefersReducedMotion() {
  return typeof window !== 'undefined' && Boolean(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches);
}

function ErrorNotice({ error, onRetry, busy }) {
  const canRetry = error.retryable || error.kind === 'aborted';
  return (
    <div className="workspace__error" role="alert">
      <p className="workspace__error-title">{ERROR_TITLES[error.kind] ?? 'Não foi possível concluir a consulta'}</p>
      <p>{error.message}</p>
      {canRetry ? (
        <Button size="sm" variant="secondary" onClick={onRetry} disabled={busy}>
          Tentar novamente
        </Button>
      ) : null}
    </div>
  );
}

/**
 * Conversa com a Lupa (mensagens, campo de texto, categoria). Usada no início e dentro do painel do Explorer.
 * O distrito selecionado e a comparação chegam por código e viram contexto da requisição.
 * O nome do distrito vem do índice (pelo código), nunca de texto livre.
 * A ação "Ver no mapa" das respostas só aparece para códigos presentes no índice.
 *
 * @param {{
 *   index?: ReturnType<typeof import('../territory/data/territoryData.js').buildIndex> | null,
 *   selectedCode?: string | null,
 *   compareCode?: string | null,
 *   category?: string | null,
 *   onCategoryChange?: (category: string | null) => void,
 *   embedded?: boolean,
 *   onStartExplore?: () => void,
 *   onViewDistrict?: (code: string) => void,
 * }} props
 * @param {import('react').Ref<{ prefill: (text: string) => void }>} ref
 */
const LupaConversation = forwardRef(function LupaConversation(
  {
    index = null,
    selectedCode = null,
    compareCode = null,
    category: controlledCategory,
    onCategoryChange,
    embedded = false,
    onStartExplore,
    onViewDistrict,
    onClearDistrict,
    onClearCompare,
  },
  ref,
) {
  const messages = useLupaStore((s) => s.messages);
  const phase = useLupaStore((s) => s.phase);
  const send = useLupaStore((s) => s.send);
  const retry = useLupaStore((s) => s.retry);
  const cancel = useLupaStore((s) => s.cancel);
  const reset = useLupaStore((s) => s.reset);

  const [text, setText] = useState('');
  const [ownCategory, setOwnCategory] = useState(null);
  const textareaRef = useRef(null);
  const endRef = useRef(null);

  const isControlled = controlledCategory !== undefined;
  const category = isControlled ? controlledCategory : ownCategory;
  const setCategory = (next) => {
    if (!isControlled) setOwnCategory(next);
    onCategoryChange?.(next);
  };

  const busy = phase === 'sending';
  const hasMessages = messages.length > 0;

  const selectedName = selectedCode ? (index?.byCode.get(selectedCode)?.nm_dist ?? null) : null;
  const compareName = compareCode ? (index?.byCode.get(compareCode)?.nm_dist ?? null) : null;

  const lastLupaId = useMemo(() => [...messages].reverse().find((m) => m.role === 'lupa')?.id ?? null, [messages]);
  const userById = useMemo(
    () => new Map(messages.filter((m) => m.role === 'user').map((m) => [m.id, m])),
    [messages],
  );
  const lastMessage = messages[messages.length - 1];

  useImperativeHandle(
    ref,
    () => ({
      prefill(value) {
        setText(value);
        textareaRef.current?.focus();
      },
    }),
    [],
  );

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = 'auto';
    const full = el.scrollHeight;
    el.style.height = `${Math.min(full, MAX_TEXTAREA_HEIGHT)}px`;
    el.style.overflowY = full > MAX_TEXTAREA_HEIGHT ? 'auto' : 'hidden';
  }, [text]);

  useEffect(() => {
    if (messages.length === 0) return;
    endRef.current?.scrollIntoView({ block: 'end', behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
  }, [messages.length, phase]);

  function submit() {
    const value = text.trim();
    if (!value || busy) return;
    setText('');
    send({
      message: value,
      category,
      selectedDistrictCode: selectedCode,
      selectedDistrictName: selectedName,
      comparisonDistrictCode: compareCode,
      comparisonDistrictName: compareName,
    });
  }

  function onSubmit(event) {
    event.preventDefault();
    submit();
  }

  function onKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submit();
    }
  }

  function fillComposer(value) {
    setText(value);
    textareaRef.current?.focus();
  }

  function pickSuggestion(suggestion) {
    setCategory(suggestion.category);
    fillComposer(suggestion.text);
  }

  async function startOver() {
    await reset();
    setText('');
    setCategory(null);
    textareaRef.current?.focus();
  }

  const canViewDistrict = (code) => Boolean(index?.byCode.has(code));

  let liveStatus = '';
  if (busy) liveStatus = 'Aguardando resposta da Lupa.';
  else if (lastMessage?.role === 'lupa') liveStatus = 'A Lupa respondeu.';

  return (
    <div className={embedded ? 'workspace workspace--embedded' : 'workspace'}>
      <p className="workspace__sr" role="status">
        {liveStatus}
      </p>

      {hasMessages ? (
        <div className="workspace__toolbar">
          <Button variant="ghost" size="sm" onClick={startOver}>
            Nova conversa
          </Button>
        </div>
      ) : (
        <section className="workspace__hero fade-in" aria-labelledby="workspace-title">
          <LupaMascot state={text.trim() ? 'listening' : 'greeting'} size={embedded ? 96 : 144} autoBlink />
          <h1 id="workspace-title">{embedded ? 'Pergunte à Lupa' : 'Olá, eu sou a Lupa.'}</h1>
          <p>
            {embedded
              ? 'Faça perguntas sobre o território. Se houver um distrito selecionado, a Lupa recebe esse contexto.'
              : 'Converso sobre onde abrir um negócio nos 96 distritos de São Paulo, com dados públicos e estimativas de um modelo. Escolha uma categoria ou escreva sua pergunta.'}
          </p>
          <div className="workspace__suggestions" role="group" aria-label="Perguntas de exemplo">
            {SUGGESTIONS.map((suggestion) => (
              <button
                type="button"
                className="workspace__chip workspace__chip--suggestion"
                key={suggestion.text}
                onClick={() => pickSuggestion(suggestion)}
              >
                {suggestion.text}
              </button>
            ))}
          </div>
          {onStartExplore ? (
            <Button variant="secondary" onClick={onStartExplore}>
              Explorar o mapa sem conversar
            </Button>
          ) : null}
        </section>
      )}

      {hasMessages ? (
        <ol className="workspace__thread" aria-label="Conversa com a Lupa">
          {messages.map((message) => {
            if (message.role === 'user') {
              return (
                <li className="workspace__item workspace__item--user" key={message.id}>
                  <p className="workspace__bubble">{message.text}</p>
                  {message.status === 'failed' && message.error ? (
                    <ErrorNotice error={message.error} busy={busy} onRetry={() => retry(message.id)} />
                  ) : null}
                </li>
              );
            }
            const requestedCategory = userById.get(message.replyTo)?.request?.category ?? null;
            return (
              <li className="workspace__item" key={message.id}>
                <LupaMessage
                  message={message}
                  requestedCategory={requestedCategory}
                  requestedCategoryLabel={requestedCategory ? (CATEGORY_LABELS[requestedCategory] ?? null) : null}
                  showFollowUps={message.id === lastLupaId && !busy}
                  onFollowUp={fillComposer}
                  canViewDistrict={canViewDistrict}
                  onViewDistrict={onViewDistrict}
                />
              </li>
            );
          })}
          {busy ? (
            <li className="workspace__item workspace__pending">
              <span className="workspace__avatar">
                <LupaMascot state="thinking" size={44} />
              </span>
              <span>Aguardando resposta da Lupa…</span>
              <Button variant="ghost" size="sm" onClick={cancel}>
                Cancelar
              </Button>
            </li>
          ) : null}
        </ol>
      ) : null}

      <div className="workspace__end" ref={endRef} aria-hidden="true" />

      <form className="workspace__composer" onSubmit={onSubmit}>
        {selectedName || compareName ? (
          <div className="workspace__context" role="group" aria-label="Contexto enviado à Lupa">
            <span className="workspace__hint">Contexto:</span>
            {selectedName ? (
              <span className="workspace__ctx-chip">
                Distrito {selectedName}
                {onClearDistrict ? (
                  <button type="button" aria-label={`Remover o distrito ${selectedName} do contexto`} onClick={onClearDistrict}>
                    ×
                  </button>
                ) : null}
              </span>
            ) : null}
            {compareName ? (
              <span className="workspace__ctx-chip">
                Comparação com {compareName}
                {onClearCompare ? (
                  <button type="button" aria-label={`Remover a comparação com ${compareName}`} onClick={onClearCompare}>
                    ×
                  </button>
                ) : null}
              </span>
            ) : null}
          </div>
        ) : null}

        <div className="workspace__chips" role="group" aria-label="Categoria">
          {CATEGORY_OPTIONS.map((option) => (
            <button
              type="button"
              key={option.key}
              className="workspace__chip"
              aria-pressed={category === option.key}
              onClick={() => setCategory(category === option.key ? null : option.key)}
            >
              {option.label}
            </button>
          ))}
        </div>

        <div className="workspace__field">
          <label className="workspace__sr" htmlFor="lupa-input">
            Pergunte à Lupa
          </label>
          <textarea
            id="lupa-input"
            ref={textareaRef}
            className="workspace__textarea"
            value={text}
            rows={1}
            maxLength={MAX_MESSAGE_LENGTH}
            enterKeyHint="send"
            placeholder="Pergunte à Lupa…"
            onChange={(event) => setText(event.target.value)}
            onKeyDown={onKeyDown}
          />
          <Button type="submit" size="sm" disabled={busy || !text.trim()}>
            Enviar
          </Button>
        </div>

        <p className="workspace__hint">
          A Lupa usa dados públicos e estimativas de um modelo. Scores indicam prioridade de investigação, não lucro nem
          demanda. Não compartilhe informações pessoais ou sensíveis: suas mensagens são processadas por um provedor
          externo de inteligência artificial.
          {text.length >= 1800 ? (
            <span className="workspace__count">
              {' '}
              {text.length}/{MAX_MESSAGE_LENGTH}
            </span>
          ) : null}
        </p>
      </form>
    </div>
  );
});

export default LupaConversation;
