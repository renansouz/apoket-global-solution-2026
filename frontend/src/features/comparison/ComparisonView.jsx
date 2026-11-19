import Button from '../../shared/ui/Button.jsx';
import LupaMascot from '../lupa/components/LupaMascot.jsx';
import DistrictSearch from '../territory/components/DistrictSearch.jsx';
import { buildRows } from './comparisonRows.js';
import './ComparisonView.css';

function Value({ who, name, value, unit }) {
  return (
    <div className="cmp__val">
      <span className={`cmp__who cmp__who--${who}`} aria-hidden="true">
        {who.toUpperCase()}
      </span>
      <span className="cmp__num">
        <span className="visually-hidden">{name}: </span>
        {value ?? <span className="cmp__nodata">Não informado</span>}
        {value && unit ? <span className="cmp__unit"> {unit}</span> : null}
      </span>
    </div>
  );
}

function PositionStrip({ position, nameA, nameB }) {
  const { a, b, total, left, right } = position;
  if (a === null && b === null) return null;
  const at = (value) => `${((value - 1) / (total - 1)) * 100}%`;
  const parts = [];
  if (a !== null) parts.push(`${nameA} em ${a}º de ${total}`);
  if (b !== null) parts.push(`${nameB} em ${b}º de ${total}`);

  return (
    <div className="cmp__strip">
      <div className="cmp__track" role="img" aria-label={`Posição entre os ${total} distritos: ${parts.join('; ')}.`}>
        {a !== null ? (
          <span className="cmp__marker cmp__marker--a" style={{ left: at(a) }}>
            A
          </span>
        ) : null}
        {b !== null ? (
          <span className="cmp__marker cmp__marker--b" style={{ left: at(b) }}>
            B
          </span>
        ) : null}
      </div>
      <div className="cmp__ends" aria-hidden="true">
        <span>{left}</span>
        <span>{right}</span>
      </div>
      <p className="cmp__positions">{parts.join(' · ')}</p>
    </div>
  );
}

/**
 * Comparação territorial entre dois distritos. Mostra diferenças, nunca declara um vencedor.
 * Escolha do segundo distrito pela busca; o código segue para a URL via onPickCompare.
 *
 * @param {{
 *   index: any,
 *   districtCode: string | null,
 *   compareCode: string | null,
 *   category: string | null,
 *   onPickCompare: (code: string) => void,
 *   onClearCompare: () => void,
 *   onAskLupa?: () => void,
 * }} props
 */
export default function ComparisonView({
  index,
  districtCode,
  compareCode,
  category,
  onPickCompare,
  onClearCompare,
  onAskLupa,
  onPickOnMap,
}) {
  const a = districtCode ? (index.byCode.get(districtCode) ?? null) : null;
  const b = compareCode ? (index.byCode.get(compareCode) ?? null) : null;

  if (!a) {
    return (
      <div className="cmp__empty">
        <LupaMascot state="uncertain" size={64} />
        <p>Selecione um distrito no mapa ou na aba Distritos. Depois você escolhe com qual outro distrito comparar.</p>
      </div>
    );
  }

  function pick(code) {
    if (code && code !== districtCode) onPickCompare(code);
  }

  if (!b) {
    return (
      <div className="cmp">
        <header className="cmp__head">
          <h2 className="cmp__title">Comparar {a.nm_dist}</h2>
          <p className="cmp__lead">Escolha um segundo distrito para ver as diferenças lado a lado.</p>
        </header>
        {onPickOnMap ? (
          <div className="cmp__actions">
            <Button size="sm" variant="secondary" onClick={onPickOnMap}>
              Escolher no mapa
            </Button>
          </div>
        ) : null}
        <DistrictSearch
          className="cmp__search"
          index={index}
          selected={districtCode}
          compare={compareCode}
          onSelect={pick}
          label="Segundo distrito"
        />
      </div>
    );
  }

  const rows = buildRows(index, a, b, category);

  return (
    <article className="cmp" aria-labelledby="cmp-title">
      <header className="cmp__head">
        <h2 id="cmp-title" className="cmp__title">
          Comparação
        </h2>
        <ul className="cmp__names">
          <li>
            <span className="cmp__who cmp__who--a" aria-hidden="true">
              A
            </span>
            {a.nm_dist}
          </li>
          <li>
            <span className="cmp__who cmp__who--b" aria-hidden="true">
              B
            </span>
            {b.nm_dist}
          </li>
        </ul>
        <div className="cmp__actions">
          <Button size="sm" variant="secondary" onClick={onClearCompare}>
            Escolher outro distrito
          </Button>
          {onAskLupa ? (
            <Button size="sm" variant="secondary" onClick={onAskLupa}>
              Pedir à Lupa para explicar
            </Button>
          ) : null}
        </div>
      </header>

      <div className="cmp__rows">
        {rows.map((row) => (
          <section className="cmp__row" key={row.key} aria-label={row.label}>
            <p className="cmp__label">
              {row.label}
              {row.source ? <span className="cmp__source">{row.source}</span> : null}
            </p>
            <div className="cmp__vals">
              <Value who="a" name={a.nm_dist} value={row.a} unit={row.unit} />
              <Value who="b" name={b.nm_dist} value={row.b} unit={row.unit} />
            </div>
            {row.position ? <PositionStrip position={row.position} nameA={a.nm_dist} nameB={b.nm_dist} /> : null}
          </section>
        ))}
      </div>

      <p className="cmp__note">
        A comparação mostra diferenças entre valores exportados e não indica distrito melhor ou pior. Pontos mapeados não
        equivalem a estabelecimentos em funcionamento, e o score indica prioridade de investigação, não lucro nem demanda.
      </p>
    </article>
  );
}
