import { useEffect, useId, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import Button from '../../shared/ui/Button.jsx';
import LupaMascot from '../lupa/components/LupaMascot.jsx';
import DistrictSearch from '../territory/components/DistrictSearch.jsx';
import { CATEGORY_LABELS, pickOferta, territoryCategories } from '../territory/data/territoryData.js';
import { useTerritoryIndex } from '../territory/hooks/useTerritoryIndex.js';
import {
  clearLocalResidentNeeds,
  getResidentSummary,
  submitResidentNeed,
} from '../../services/feedback.js';
import './CitizenPage.css';

const INT = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 0 });
const BRL = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 });
const MAX_COMMENT = 300;

const IMPORTANCE = [
  { key: 'baixa', label: 'Baixa' },
  { key: 'media', label: 'Média' },
  { key: 'alta', label: 'Alta' },
];

function fmt(value, formatter) {
  return typeof value === 'number' && Number.isFinite(value) ? formatter.format(value) : null;
}

function Fact({ label, value, unit }) {
  return (
    <div className="citizen__fact">
      <dt>{label}</dt>
      <dd>
        {value ?? <span className="citizen__nodata">Não informado</span>}
        {value && unit ? <span className="citizen__unit"> {unit}</span> : null}
      </dd>
    </div>
  );
}

function SavedMessage({ mode }) {
  if (mode === 'api') {
    return <>Sua contribuição foi enviada à API de participação configurada neste ambiente.</>;
  }
  return <>Sua contribuição está salva neste dispositivo.</>;
}

export default function CitizenPage() {
  const { status, index, retry } = useTerritoryIndex();
  const [searchParams, setSearchParams] = useSearchParams();
  const code = searchParams.get('district');
  function setCode(next) {
    setSearchParams(
      (previous) => {
        const params = new URLSearchParams(previous);
        if (next) params.set('district', next);
        else params.delete('district');
        return params;
      },
      { replace: true },
    );
  }
  const [category, setCategory] = useState('pharmacy');
  const [importance, setImportance] = useState('media');
  const [comment, setComment] = useState('');
  const [error, setError] = useState(null);
  const [saved, setSaved] = useState(null);
  const [summary, setSummary] = useState(null);
  const [summaryError, setSummaryError] = useState(null);
  const baseId = useId();

  const district = code && index ? (index.byCode.get(code) ?? null) : null;
  const categories = index ? territoryCategories(index) : [];

  async function refreshSummary() {
    try {
      setSummary(await getResidentSummary());
      setSummaryError(null);
    } catch (err) {
      setSummary(null);
      setSummaryError(err instanceof Error ? err.message : 'Não foi possível ler o resumo.');
    }
  }

  useEffect(() => {
    refreshSummary();
  }, []);

  async function onSubmit(event) {
    event.preventDefault();
    setError(null);
    setSaved(null);
    try {
      const result = await submitResidentNeed({
        district_id: code,
        business_category: category,
        importance,
        comment,
      });
      setSaved(result.mode);
      setComment('');
      refreshSummary();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível registrar.');
    }
  }

  function onClear() {
    try {
      clearLocalResidentNeeds();
      setSaved(null);
      refreshSummary();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Não foi possível limpar.');
    }
  }

  if (status === 'error') {
    return (
      <div className="citizen citizen--state" role="alert">
        <LupaMascot state="uncertain" size={96} />
        <p>Não foi possível carregar os dados dos distritos.</p>
        <Button variant="secondary" onClick={retry}>
          Tentar novamente
        </Button>
      </div>
    );
  }

  if (status !== 'ready' || !index) {
    return (
      <div className="citizen citizen--state" role="status">
        <p>Carregando dados dos distritos…</p>
      </div>
    );
  }

  const offer = district && category ? pickOferta(district, category)?.entry : null;
  const label = (CATEGORY_LABELS[category] ?? category).toLowerCase();
  const summaryItems = summary?.summary?.items ?? [];

  return (
    <div className="citizen">
      <header className="citizen__hero">
        <LupaMascot state="greeting" size={96} autoBlink />
        <h1>Conheça seu território e registre o que falta</h1>
        <p>
          Escolha o distrito onde você mora ou circula, veja o que os dados públicos mostram e registre uma necessidade.
          Você não precisa se identificar.
        </p>
      </header>

      <section className="citizen__block" aria-labelledby={`${baseId}-pick`}>
        <h2 id={`${baseId}-pick`}>1. Escolha o distrito</h2>
        <DistrictSearch index={index} selected={code} onSelect={setCode} label="Buscar distrito" className="citizen__search" />
      </section>

      {district ? (
        <section className="citizen__block" aria-labelledby={`${baseId}-facts`}>
          <h2 id={`${baseId}-facts`}>2. O que os dados mostram em {district.nm_dist}</h2>
          <dl className="citizen__facts">
            <Fact label="Moradores (Censo 2022)" value={fmt(district.populacao, INT)} unit="pessoas" />
            <Fact label="Rendimento médio do responsável" value={fmt(district.renda_media_responsavel, BRL)} unit="por mês" />
            {categories.map((item) => {
              const entry = pickOferta(district, item.key)?.entry;
              return (
                <Fact
                  key={item.key}
                  label={`Pontos mapeados de ${item.label.toLowerCase()}`}
                  value={fmt(entry?.pontos_mapeados, INT)}
                  unit="pontos"
                />
              );
            })}
          </dl>
          <p className="citizen__note">
            Pontos mapeados vêm de uma base pública (Overture Maps) e não equivalem a estabelecimentos em funcionamento.
            Poucos pontos não significam que falte um serviço, e nós não afirmamos que falta.
          </p>
          <p>
            <Link to={`/workspace?view=map&district=${district.cd_dist}`}>Ver {district.nm_dist} no mapa</Link>
          </p>
        </section>
      ) : null}

      {district ? (
        <section className="citizen__block" aria-labelledby={`${baseId}-form`}>
          <h2 id={`${baseId}-form`}>3. Registre uma necessidade</h2>
          <form className="citizen__form" onSubmit={onSubmit} noValidate>
            <fieldset>
              <legend>Qual serviço faz falta?</legend>
              <div className="citizen__choices" role="radiogroup">
                {categories.map((item) => (
                  <label key={item.key} className="citizen__choice">
                    <input
                      type="radio"
                      name={`${baseId}-category`}
                      checked={category === item.key}
                      onChange={() => setCategory(item.key)}
                    />
                    <span>{item.label}</span>
                  </label>
                ))}
              </div>
            </fieldset>

            <fieldset>
              <legend>Qual a importância disso para você?</legend>
              <div className="citizen__choices" role="radiogroup">
                {IMPORTANCE.map((item) => (
                  <label key={item.key} className="citizen__choice">
                    <input
                      type="radio"
                      name={`${baseId}-importance`}
                      checked={importance === item.key}
                      onChange={() => setImportance(item.key)}
                    />
                    <span>{item.label}</span>
                  </label>
                ))}
              </div>
            </fieldset>

            <div className="citizen__field">
              <label htmlFor={`${baseId}-comment`}>Comentário (opcional)</label>
              <textarea
                id={`${baseId}-comment`}
                value={comment}
                maxLength={MAX_COMMENT}
                rows={3}
                onChange={(event) => setComment(event.target.value)}
              />
              <p className="citizen__note">
                {comment.length}/{MAX_COMMENT}. Não escreva e-mail nem telefone. Neste navegador, o comentário não é
                guardado: só a região, o serviço e a importância.
              </p>
            </div>

            <Button type="submit">Registrar necessidade</Button>
          </form>

          {error ? (
            <p className="citizen__alert" role="alert">
              {error}
            </p>
          ) : null}
          {saved ? (
            <p className="citizen__ok" role="status">
              <SavedMessage mode={saved} />
            </p>
          ) : null}
        </section>
      ) : null}

      <section className="citizen__block" aria-labelledby={`${baseId}-sum`}>
        <h2 id={`${baseId}-sum`}>Seus registros</h2>
        {summaryError ? <p className="citizen__alert">{summaryError}</p> : null}
        {summary?.mode === 'local' ? (
          <p className="citizen__note">
            Estes números vêm só deste dispositivo. Não representam a opinião da população nem de outros moradores.
          </p>
        ) : null}
        {summaryItems.length === 0 && !summaryError ? (
          <p className="citizen__note">Você ainda não registrou nenhuma necessidade neste dispositivo.</p>
        ) : (
          <ul className="citizen__summary">
            {summaryItems.map((item) => (
              <li key={`${item.district_id}-${item.business_category}`}>
                <strong>{index.byCode.get(item.district_id)?.nm_dist ?? item.district_id}</strong> ·{' '}
                {CATEGORY_LABELS[item.business_category] ?? item.business_category}: {item.total}{' '}
                {item.total === 1 ? 'registro' : 'registros'}
              </li>
            ))}
          </ul>
        )}
        {summary?.mode === 'local' && summaryItems.length > 0 ? (
          <Button size="sm" variant="secondary" onClick={onClear}>
            Apagar registros deste dispositivo
          </Button>
        ) : null}
      </section>
    </div>
  );
}
