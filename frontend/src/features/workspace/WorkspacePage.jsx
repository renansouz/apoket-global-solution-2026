import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { useSearchParams } from 'react-router-dom';
import Button from '../../shared/ui/Button.jsx';
import { CATEGORY_LABELS } from '../territory/data/territoryData.js';
import { useTerritoryIndex } from '../territory/hooks/useTerritoryIndex.js';
import { useTerritoryParams } from '../territory/hooks/useTerritoryParams.js';
import ExplorerView from './ExplorerView.jsx';
import LupaConversation from './LupaConversation.jsx';
import './WorkspaceShell.css';

const VIEW_PARAM = 'view';
const VIEW_MAP = 'map';

/**
 * Ponto de encaixe da conversa. O elemento `host` é persistente: aqui ele só é movido de lugar,
 * então o LupaConversation (rascunho, scroll, estado) nunca é remontado ao trocar de modo.
 */
function ConversationSlot({ host }) {
  const ref = useRef(null);

  useLayoutEffect(() => {
    const slot = ref.current;
    if (!slot) return undefined;
    slot.appendChild(host);
    return () => {
      if (host.parentNode === slot) slot.removeChild(host);
    };
  }, [host]);

  return <div ref={ref} className="wshell__slot" />;
}

/**
 * Orquestrador do workspace: carrega os dados territoriais, lê a URL e alterna entre
 * o início (Lupa ao centro) e o Explorer (mapa + painel). O mapa vive só no Explorer.
 */
export default function WorkspacePage() {
  const { status, index, retry } = useTerritoryIndex();
  const params = useTerritoryParams(index);
  const [searchParams, setSearchParams] = useSearchParams();
  const conversationRef = useRef(null);

  const [host] = useState(() => {
    const element = document.createElement('div');
    element.className = 'wshell__host';
    return element;
  });

  const mode = searchParams.get(VIEW_PARAM) === VIEW_MAP || params.district ? 'explorer' : 'start';

  // Troca de modo: o botão clicado some, então o foco vai para o conteúdo principal.
  const previousMode = useRef(mode);
  useEffect(() => {
    if (previousMode.current === mode) return;
    previousMode.current = mode;
    document.getElementById('conteudo')?.focus({ preventScroll: true });
  }, [mode]);

  const startExplore = useCallback(() => {
    setSearchParams((previous) => {
      const next = new URLSearchParams(previous);
      next.set(VIEW_PARAM, VIEW_MAP);
      return next;
    });
  }, [setSearchParams]);

  const exitExplorer = useCallback(() => {
    setSearchParams((previous) => {
      const next = new URLSearchParams(previous);
      next.delete(VIEW_PARAM);
      next.delete('district');
      next.delete('compare');
      return next;
    });
  }, [setSearchParams]);

  // Ação explícita vinda de uma resposta da Lupa: seleciona o distrito pelo CÓDIGO (push, o Voltar funciona).
  // O código só chega aqui depois de validado contra o índice dos 96 distritos.
  const viewDistrict = useCallback(
    (code) => {
      if (!code || !index?.byCode.has(code)) return;
      setSearchParams((previous) => {
        const next = new URLSearchParams(previous);
        next.set(VIEW_PARAM, VIEW_MAP);
        next.set('district', code);
        return next;
      });
    },
    [index, setSearchParams],
  );

  // Só preenche o campo: a pessoa revisa e envia.
  const askAboutDistrict = useCallback(
    (district, other = null) => {
      if (!district) return;
      const label = params.category ? CATEGORY_LABELS[params.category]?.toLowerCase() : null;
      const text = other
        ? `Quais são as principais diferenças entre ${district.nm_dist} e ${other.nm_dist}${label ? ` na oferta de ${label} mapeadas` : ''}?`
        : label
        ? `Como está a oferta de ${label} mapeadas em ${district.nm_dist} em relação ao município?`
        : `Quais dados territoriais você tem sobre ${district.nm_dist}?`;
      requestAnimationFrame(() => conversationRef.current?.prefill(text));
    },
    [params.category],
  );

  const conversation = createPortal(
    <LupaConversation
      ref={conversationRef}
      index={index}
      selectedCode={params.district}
      compareCode={params.compare}
      category={params.category}
      onCategoryChange={params.selectCategory}
      embedded={mode === 'explorer'}
      onStartExplore={mode === 'start' ? startExplore : undefined}
      onViewDistrict={viewDistrict}
      onClearDistrict={params.clearDistrict}
      onClearCompare={params.clearCompare}
    />,
    host,
  );

  let body;
  if (mode === 'start') {
    body = (
      <div className="wshell__start">
        <ConversationSlot host={host} />
      </div>
    );
  } else if (status === 'ready' && index) {
    body = (
      <ExplorerView
        index={index}
        params={params}
        conversation={<ConversationSlot host={host} />}
        onAskLupa={askAboutDistrict}
        onExit={exitExplorer}
      />
    );
  } else if (status === 'error') {
    body = (
      <div className="wshell__state" role="alert">
        <p>Não foi possível carregar os dados territoriais. Verifique a conexão e tente novamente.</p>
        <div className="wshell__actions">
          <Button variant="secondary" onClick={retry}>
            Tentar novamente
          </Button>
          <Button variant="ghost" onClick={exitExplorer}>
            Voltar ao início
          </Button>
        </div>
      </div>
    );
  } else {
    body = (
      <div className="wshell__state" role="status">
        <p>Carregando dados dos distritos…</p>
      </div>
    );
  }

  return (
    <>
      {body}
      {conversation}
    </>
  );
}
