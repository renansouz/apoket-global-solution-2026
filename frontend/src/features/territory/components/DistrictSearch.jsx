import { useId, useMemo, useRef, useState } from 'react';
import { searchDistricts } from '../data/territoryData.js';
import './DistrictSearch.css';

function statusText(query, count) {
  if (!query.trim()) return `${count} distritos`;
  if (count === 0) return 'Nenhum distrito encontrado';
  if (count === 1) return '1 distrito encontrado';
  return `${count} distritos encontrados`;
}

/**
 * Busca e lista dos distritos. É a alternativa acessível ao mapa.
 * A seleção sempre usa o código oficial (cd_dist), nunca o nome.
 *
 * @param {{
 *   index: ReturnType<typeof import('../data/territoryData.js').buildIndex>,
 *   selected?: string | null,
 *   compare?: string | null,
 *   onSelect: (code: string) => void,
 *   label?: string,
 *   className?: string,
 * }} props
 */
export default function DistrictSearch({
  index,
  selected = null,
  compare = null,
  onSelect,
  label = 'Buscar distrito',
  className = '',
}) {
  const [query, setQuery] = useState('');
  const inputId = useId();
  const inputRef = useRef(null);
  const listRef = useRef(null);

  const results = useMemo(() => {
    if (!query.trim()) return index.districts;
    return searchDistricts(index, query, index.districts.length);
  }, [index, query]);

  const items = () => [...(listRef.current?.querySelectorAll('button.dsearch__item') ?? [])];

  function onInputKeyDown(event) {
    if (event.nativeEvent.isComposing) return;
    if (event.key === 'Enter') {
      event.preventDefault();
      if (query.trim() && results.length === 1) onSelect(results[0].cd_dist);
    } else if (event.key === 'ArrowDown') {
      event.preventDefault();
      items()[0]?.focus();
    } else if (event.key === 'Escape' && query) {
      event.preventDefault();
      setQuery('');
    }
  }

  function onListKeyDown(event) {
    const buttons = items();
    const current = buttons.indexOf(document.activeElement);
    if (current === -1) return;

    let target = null;
    if (event.key === 'ArrowDown') target = buttons[Math.min(current + 1, buttons.length - 1)];
    else if (event.key === 'ArrowUp') target = current === 0 ? inputRef.current : buttons[current - 1];
    else if (event.key === 'Home') target = buttons[0];
    else if (event.key === 'End') target = buttons[buttons.length - 1];
    else if (event.key === 'Escape' && query) {
      setQuery('');
      target = inputRef.current;
    }

    if (target) {
      event.preventDefault();
      target.focus();
    }
  }

  return (
    <div className={['dsearch', className].filter(Boolean).join(' ')}>
      <label className="dsearch__label" htmlFor={inputId}>
        {label}
      </label>
      <input
        id={inputId}
        ref={inputRef}
        className="dsearch__input"
        type="search"
        value={query}
        autoComplete="off"
        autoCorrect="off"
        spellCheck={false}
        enterKeyHint="search"
        placeholder="Nome ou código do distrito"
        onChange={(event) => setQuery(event.target.value)}
        onKeyDown={onInputKeyDown}
      />
      <p className="dsearch__status" role="status">
        {statusText(query, results.length)}
      </p>

      {results.length === 0 ? (
        <p className="dsearch__empty">Nenhum distrito corresponde à busca. Confira a grafia ou tente o código.</p>
      ) : (
        <ul className="dsearch__list" ref={listRef} onKeyDown={onListKeyDown} aria-label="Distritos de São Paulo">
          {results.map((district) => {
            const isSelected = district.cd_dist === selected;
            const isCompare = district.cd_dist === compare;
            return (
              <li key={district.cd_dist}>
                <button
                  type="button"
                  className="dsearch__item"
                  aria-current={isSelected ? 'true' : undefined}
                  data-selected={isSelected || undefined}
                  data-compare={isCompare || undefined}
                  onClick={() => onSelect(district.cd_dist)}
                >
                  <span className="dsearch__name">{district.nm_dist}</span>
                  <span className="dsearch__code mono">{district.cd_dist}</span>
                  {isSelected ? <span className="dsearch__badge">Selecionado</span> : null}
                  {isCompare ? <span className="dsearch__badge dsearch__badge--compare">Em comparação</span> : null}
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
