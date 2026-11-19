import Button from '../../../shared/ui/Button.jsx';
import { municipalReference, pickOferta, territoryCategories } from '../data/territoryData.js';
import './DistrictFicha.css';

const INT = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 });
const ONE = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 });
const TWO = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const BRL = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 });

/** Formata só para exibição. Ausente continua ausente (null), nunca vira 0. */
function fmt(value, formatter) {
  return typeof value === 'number' && Number.isFinite(value) ? formatter.format(value) : null;
}

function Row({ label, value, unit, source, period }) {
  const origin = [source, period].filter((item) => item !== null && item !== undefined && item !== '').join(', ');
  return (
    <div className="ficha__row">
      <dt>
        {label}
        {origin ? <span className="ficha__source">{origin}</span> : null}
      </dt>
      <dd>
        {value ?? <span className="ficha__nodata">Não informado</span>}
        {value && unit ? <span className="ficha__unit"> {unit}</span> : null}
      </dd>
    </div>
  );
}

function Section({ title, children, note, fold = false, defaultOpen = false }) {
  const body = (
    <>
      <dl className="ficha__list">{children}</dl>
      {note ? <p className="ficha__note">{note}</p> : null}
    </>
  );

  if (fold) {
    return (
      <section className="ficha__section" aria-label={title}>
        <details className="ficha__fold" open={defaultOpen}>
          <summary className="ficha__fold-summary">
            <h3 className="ficha__section-title">{title}</h3>
          </summary>
          <div className="ficha__fold-body">{body}</div>
        </details>
      </section>
    );
  }

  return (
    <section className="ficha__section" aria-label={title}>
      <h3 className="ficha__section-title">{title}</h3>
      {body}
    </section>
  );
}

/**
 * Ficha territorial de um distrito. Só apresenta os valores exportados (nada é calculado aqui).
 *
 * @param {{
 *   index: ReturnType<typeof import('../data/territoryData.js').buildIndex>,
 *   district: any,
 *   category: string | null,
 *   onCategoryChange?: (category: string) => void,
 *   onAskLupa?: () => void,
 * }} props
 */
export default function DistrictFicha({ index, district, category, onCategoryChange, onAskLupa, onCompare }) {
  if (!district) return null;

  const meta = index.meta ?? {};
  const catalog = new Map((meta.catalogo_indicadores ?? []).map((item) => [item.chave, item]));
  const info = (key) => catalog.get(key) ?? {};

  const categories = territoryCategories(index);
  const activeCategory = categories.some((c) => c.key === category) ? category : categories[0]?.key ?? null;
  const activeLabel = categories.find((c) => c.key === activeCategory)?.label ?? null;
  const offer = activeCategory ? pickOferta(district, activeCategory) : null;
  const reference = offer ? municipalReference(index, activeCategory, offer.level) : null;
  const entry = offer?.entry ?? null;

  const formal = district.formal ?? {};
  const formalRows = [
    ['Estabelecimentos formais (total)', formal.estabelecimentos_total],
    ['Estabelecimentos formais (comércio)', formal.estabelecimentos_comercio],
    ['Empregos formais (comércio)', formal.empregos_comercio],
    ['Empregos formais (total)', formal.empregos_total],
  ];

  const clusterId = district.cluster?.id ?? null;
  const scoresExported = index.mlScores != null;
  const scoreEntry = activeCategory ? (index.mlScores?.categorias?.[activeCategory]?.scores?.[district.cd_dist] ?? null) : null;
  const limitations = Array.isArray(meta.avisos) ? meta.avisos : [];

  return (
    <article className="ficha" aria-labelledby="ficha-title">
      <header className="ficha__header">
        <h2 id="ficha-title" className="ficha__title">
          {district.nm_dist}
        </h2>
        <p className="ficha__code">Código {district.cd_dist}</p>
        {onAskLupa ? (
          <Button size="sm" variant="secondary" onClick={onAskLupa}>
            Perguntar à Lupa sobre este distrito
          </Button>
        ) : null}
        {onCompare ? (
          <Button size="sm" variant="secondary" onClick={onCompare}>
            Comparar com outro distrito
          </Button>
        ) : null}
      </header>

      <Section title="Visão geral">
        <Row
          label={info('populacao').rotulo ?? 'População'}
          value={fmt(district.populacao, INT)}
          unit={info('populacao').unidade}
          source={info('populacao').fonte}
        />
        <Row
          label={info('domicilios').rotulo ?? 'Domicílios'}
          value={fmt(district.domicilios, INT)}
          unit={info('domicilios').unidade}
          source={info('domicilios').fonte}
        />
      </Section>

      <Section title="Contexto social" fold defaultOpen>
        <Row
          label={info('renda_media_responsavel').rotulo ?? 'Rendimento médio do responsável'}
          value={fmt(district.renda_media_responsavel, BRL)}
          unit="por mês"
          source={info('renda_media_responsavel').fonte}
        />
        <Row
          label={info('ipvs.pct_alta_muito_alta').rotulo ?? 'Vulnerabilidade alta ou muito alta (IPVS)'}
          value={fmt(district.ipvs?.pct_alta_muito_alta, ONE)}
          unit={info('ipvs.pct_alta_muito_alta').unidade ?? '% da população'}
          source={info('ipvs.pct_alta_muito_alta').fonte}
        />
        <Row
          label="População em vulnerabilidade média, alta ou muito alta (IPVS)"
          value={fmt(district.ipvs?.pct_media_alta_muito_alta, ONE)}
          unit="% da população"
          source={info('ipvs.pct_alta_muito_alta').fonte}
        />
      </Section>

      <section className="ficha__section" aria-label="Oferta comercial mapeada">
        <h3 className="ficha__section-title">Oferta comercial mapeada</h3>
        {categories.length > 1 && onCategoryChange ? (
          <div className="ficha__tabs" role="group" aria-label="Categoria">
            {categories.map((item) => (
              <button
                type="button"
                key={item.key}
                className="ficha__tab"
                aria-pressed={item.key === activeCategory}
                onClick={() => onCategoryChange(item.key)}
              >
                {item.label}
              </button>
            ))}
          </div>
        ) : null}

        {entry ? (
          <dl className="ficha__list">
            <Row
              label={`Pontos mapeados de ${activeLabel?.toLowerCase()}`}
              value={fmt(entry.pontos_mapeados, INT)}
              unit="pontos"
              source={info('comercial.pontos_mapeados').fonte}
            />
            <Row
              label="Pontos por 10 mil habitantes"
              value={fmt(entry.por_10mil, TWO)}
              unit={info('oferta.por_10mil').unidade}
              source={info('oferta.por_10mil').fonte}
            />
            <Row
              label="Referência municipal"
              value={fmt(reference?.por_10mil, TWO)}
              unit={info('oferta.por_10mil').unidade}
              source={info('oferta.por_10mil').fonte}
            />
            <Row
              label="Posição na oferta por 10 mil hab. (1º = menor oferta)"
              value={
                entry.posicao_por_10mil_crescente != null && entry.total_com_dado != null
                  ? `${entry.posicao_por_10mil_crescente}º de ${entry.total_com_dado}`
                  : null
              }
              source="calculado na exportação"
            />
            <Row
              label="Pontos com confiança alta"
              value={fmt(entry.pontos_confianca_alta, INT)}
              unit="pontos"
              source={info('comercial.pontos_mapeados').fonte}
            />
          </dl>
        ) : (
          <p className="ficha__note">Sem dados de oferta para esta categoria.</p>
        )}

        <dl className="ficha__list">
          <Row
            label="Pontos comerciais mapeados (todas as categorias)"
            value={fmt(district.comercial?.pontos_mapeados, INT)}
            unit="pontos"
            source={info('comercial.pontos_mapeados').fonte}
          />
        </dl>
        <p className="ficha__note">
          Pontos mapeados não equivalem a estabelecimentos em funcionamento. Zero pontos mapeados não prova ausência de
          concorrência.
        </p>
      </section>

      <section className="ficha__section" aria-label="Machine Learning">
        <details className="ficha__fold" open>
        <summary className="ficha__fold-summary">
          <h3 className="ficha__section-title">Machine Learning</h3>
        </summary>
        <div className="ficha__fold-body">
        <dl className="ficha__list">
          <Row
            label={`Score de triagem (${activeLabel ?? 'categoria'})`}
            value={scoreEntry ? fmt(scoreEntry.score, ONE) : null}
            unit="de 100"
            source="ML v2"
          />
          <Row
            label="Posição no score (1º = maior prioridade)"
            value={scoreEntry?.posicao_score_decrescente != null ? `${scoreEntry.posicao_score_decrescente}º de 96` : null}
            source="ML v2"
          />
          <Row label="Grupo (K-Means)" value={clusterId !== null ? `Grupo ${clusterId}` : null} source={meta.ml?.modelo} />
        </dl>
        <p className="ficha__note">
          Os grupos descrevem semelhanças territoriais, e não indicam território melhor ou pior. O modelo é um candidato
          ainda pendente de revisão humana.
        </p>
        {!scoresExported ? (
          <p className="ficha__note">
            O score de triagem por categoria ainda não foi exportado para os 96 distritos. Ele aparece nas respostas da
            Lupa e indica prioridade de investigação, não lucro nem demanda.
          </p>
        ) : null}
        </div>
        </details>
      </section>

      <Section title="Economia formal (ObservaSampa)" fold>
        {formalRows.map(([label, item]) => (
          <Row
            key={label}
            label={label}
            value={fmt(item?.valor, INT)}
            period={item?.ano ?? undefined}
            source="ObservaSampa"
          />
        ))}
      </Section>

      {limitations.length > 0 ? (
        <details className="ficha__details">
          <summary>Limitações dos dados</summary>
          <ul>
            {limitations.map((text) => (
              <li key={text}>{text}</li>
            ))}
          </ul>
        </details>
      ) : null}
    </article>
  );
}
