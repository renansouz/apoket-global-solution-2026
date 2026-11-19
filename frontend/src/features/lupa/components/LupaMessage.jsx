import ReactMarkdown from 'react-markdown';
import LupaMascot from './LupaMascot.jsx';

const numberFormat = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });

const INDICATOR_GROUPS = [
  { kind: 'observed', title: 'Dados observados' },
  { kind: 'calculated', title: 'Valores calculados' },
  { kind: 'model_estimate', title: 'Estimativas do modelo (ML v2)' },
  { kind: 'unknown', title: 'Outros indicadores' },
];

const MODEL_NOTE =
  'Estimativas do modelo indicam prioridade de investigação territorial. Não são previsão de lucro, demanda ou sucesso.';

// Rótulos de exibição por chave. O backend ainda devolve alguns rótulos sem acento (ex.: "farmacia").
const CATEGORY_DISPLAY = Object.freeze({ pharmacy: 'farmácia', gym: 'academia' });

function categoryLabel(category) {
  if (!category) return null;
  if (Object.hasOwn(CATEGORY_DISPLAY, category.key)) return CATEGORY_DISPLAY[category.key];
  return category.label ?? category.key;
}

function Heading({ children }) {
  return <p className="lupa-msg__heading">{children}</p>;
}

function ExternalLink({ href, children }) {
  return (
    <a href={href} target="_blank" rel="noopener noreferrer">
      {children}
    </a>
  );
}

const MARKDOWN_COMPONENTS = {
  a: ExternalLink,
  h1: Heading,
  h2: Heading,
  h3: Heading,
  h4: Heading,
  h5: Heading,
  h6: Heading,
};

/** Formata só para exibição. Valor ausente continua ausente (nunca vira 0). */
function formatValue(indicator) {
  const base = indicator.valueNumber !== null ? numberFormat.format(indicator.valueNumber) : indicator.value;
  if (base === null || base === undefined || base === '') return null;
  if (indicator.unit && /^R\$\s*\/\s*m[eê]s$/i.test(String(indicator.unit).trim())) {
    return `R$ ${base} por mês`;
  }
  return indicator.unit ? `${base} ${indicator.unit}` : base;
}

function IndicatorGroup({ title, items, note }) {
  return (
    <section className="lupa-msg__group" aria-label={title}>
      <h4 className="lupa-msg__group-title">{title}</h4>
      <dl className="lupa-msg__list">
        {items.map((item, index) => {
          const value = formatValue(item);
          return (
            <div className="lupa-msg__row" key={`${item.name}-${index}`}>
              <dt>
                {item.name}
                {item.period ? <span className="lupa-msg__period"> ({item.period})</span> : null}
              </dt>
              <dd>{value ?? <span className="lupa-msg__nodata">Sem dado</span>}</dd>
            </div>
          );
        })}
      </dl>
      {note ? <p className="lupa-msg__note">{note}</p> : null}
    </section>
  );
}

/**
 * Resposta da Lupa: texto (Markdown seguro), dados estruturados, avisos, fontes e perguntas de acompanhamento.
 * A ação "Ver no mapa" só é oferecida para códigos que existem no índice territorial (canViewDistrict).
 *
 * @param {{
 *   message: { id: string, text: string, reply: any },
 *   requestedCategory?: string | null,
 *   requestedCategoryLabel?: string | null,
 *   showFollowUps?: boolean,
 *   onFollowUp?: (text: string) => void,
 *   canViewDistrict?: (code: string) => boolean,
 *   onViewDistrict?: (code: string) => void,
 * }} props
 */
export default function LupaMessage({
  message,
  requestedCategory = null,
  requestedCategoryLabel = null,
  showFollowUps = false,
  onFollowUp,
  canViewDistrict,
  onViewDistrict,
}) {
  const { reply } = message;
  const recommendation = reply.recommendation;
  const warnings = reply.warnings ?? [];

  const responseCategoryKey = recommendation?.category?.key ?? null;
  const categoryMismatch = Boolean(
    requestedCategory && responseCategoryKey && requestedCategory !== responseCategoryKey,
  );

  const groups = INDICATOR_GROUPS.map((group) => ({
    ...group,
    items: recommendation ? recommendation.indicators.filter((i) => i.kind === group.kind) : [],
  })).filter((group) => group.items.length > 0);

  const usedTemplate = reply.meta.textSource === 'template';
  const usedLlm = reply.meta.textSource === 'llm';
  const hasStructuredData = Boolean(recommendation) || reply.ranking.length > 0;
  const hasIssues = reply.issues.length > 0;

  const viewable = (code) => Boolean(code && onViewDistrict && canViewDistrict?.(String(code)));
  const recommendationCode = recommendation?.districtCode ?? null;

  return (
    <article className="lupa-msg" aria-label="Resposta da Lupa">
      <span className="lupa-msg__avatar">
        <LupaMascot state={recommendation ? 'success' : 'speaking'} size={44} />
      </span>

      <div className="lupa-msg__body">
        <div className="lupa-msg__text">
          <ReactMarkdown skipHtml disallowedElements={['img']} unwrapDisallowed components={MARKDOWN_COMPONENTS}>
            {message.text}
          </ReactMarkdown>
        </div>

        {usedLlm && hasStructuredData ? (
          <p className="lupa-msg__note">
            Texto redigido por um modelo de linguagem. Em caso de divergência, vale o que está nos dados estruturados.
          </p>
        ) : null}

        {warnings.map((warning, index) => (
          <p className="lupa-msg__notice" role="note" key={`${index}-${warning}`}>
            {warning}
          </p>
        ))}

        {categoryMismatch ? (
          <p className="lupa-msg__notice" role="note">
            Você selecionou {requestedCategoryLabel ?? requestedCategory}, mas esta resposta trata de{' '}
            {categoryLabel(recommendation.category)}. Confira antes de usar os dados.
          </p>
        ) : null}

        {usedTemplate ? (
          <p className="lupa-msg__notice" role="note">
            Texto-modelo: o modelo de linguagem não foi usado nesta resposta.
          </p>
        ) : null}

        {hasIssues ? (
          <p className="lupa-msg__notice" role="note">
            Parte dos dados desta resposta não pôde ser exibida.
          </p>
        ) : null}

        {recommendation ? (
          <section className="lupa-msg__card" aria-label={`Dados de ${recommendation.districtName}`}>
            <header>
              <h3 className="lupa-msg__card-title">{recommendation.districtName}</h3>
              <p className="lupa-msg__meta">
                {[recommendation.zone, categoryLabel(recommendation.category)].filter(Boolean).join(' · ')}
              </p>
              {viewable(recommendationCode) ? (
                <button
                  type="button"
                  className="workspace__chip"
                  onClick={() => onViewDistrict(String(recommendationCode))}
                >
                  Ver {recommendation.districtName} no mapa
                </button>
              ) : null}
            </header>
            {groups.map((group) => (
              <IndicatorGroup
                key={group.kind}
                title={group.title}
                items={group.items}
                note={group.kind === 'model_estimate' ? MODEL_NOTE : null}
              />
            ))}
            {groups.length === 0 ? <p className="lupa-msg__note">Sem indicadores nesta resposta.</p> : null}
          </section>
        ) : null}

        {reply.ranking.length > 0 ? (
          <details className="lupa-msg__details">
            <summary>Distritos considerados ({reply.ranking.length})</summary>
            <ul className="lupa-msg__ranking">
              {reply.ranking.map((item) => (
                <li key={item.districtCode}>
                  <strong>{item.districtName}</strong>
                  {item.zone ? <span className="lupa-msg__period"> · {item.zone}</span> : null}
                  <span className="lupa-msg__ranking-data">
                    {item.points !== null
                      ? `${numberFormat.format(item.points)} estabelecimentos mapeados`
                      : 'Sem contagem de estabelecimentos'}
                    {item.per10k !== null ? ` · ${numberFormat.format(item.per10k)} por 10 mil hab.` : ''}
                  </span>
                  {viewable(item.districtCode) ? (
                    <button
                      type="button"
                      className="workspace__chip"
                      onClick={() => onViewDistrict(String(item.districtCode))}
                      aria-label={`Ver ${item.districtName} no mapa`}
                    >
                      Ver no mapa
                    </button>
                  ) : null}
                </li>
              ))}
            </ul>
          </details>
        ) : null}

        {reply.sources.length > 0 ? (
          <details className="lupa-msg__details">
            <summary>Fontes ({reply.sources.length})</summary>
            <ul className="lupa-msg__sources">
              {reply.sources.map((source, index) => (
                <li key={`${source.name}-${index}`}>
                  {source.name}
                  {source.reference ? ` — ${source.reference}` : ''}
                  {source.period ? ` (${source.period})` : ''}
                </li>
              ))}
            </ul>
          </details>
        ) : null}

        {showFollowUps && reply.followUps.length > 0 && onFollowUp ? (
          <div className="lupa-msg__followups" role="group" aria-label="Perguntas sugeridas">
            {reply.followUps.map((question) => (
              <button type="button" className="workspace__chip" key={question} onClick={() => onFollowUp(question)}>
                {question}
              </button>
            ))}
          </div>
        ) : null}
      </div>
    </article>
  );
}
