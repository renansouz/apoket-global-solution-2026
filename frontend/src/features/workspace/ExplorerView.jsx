import { Component, Suspense, lazy, useId, useRef, useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import Button from '../../shared/ui/Button.jsx';
import DistrictFicha from '../territory/components/DistrictFicha.jsx';
import ComparisonView from '../comparison/ComparisonView.jsx';
import DistrictSearch from '../territory/components/DistrictSearch.jsx';
import { LAYER_META, layerValue, resolveCategory } from '../territory/data/mapLayers.js';
import { territoryCategories } from '../territory/data/territoryData.js';
import { LAYERS } from '../territory/state/territoryParams.js';
import './ExplorerView.css';

// O Leaflet só é baixado quando o Explorer abre.
const TerritoryMap = lazy(() => import('../territory/components/TerritoryMap.jsx'));

const TABS = [
  { key: 'lupa', label: 'Lupa' },
  { key: 'districts', label: 'Distritos' },
  { key: 'ficha', label: 'Ficha' },
  { key: 'compare', label: 'Comparar' },
];

const SHEET_STATES = ['compact', 'half', 'full'];
const SHEET_LABELS = { compact: 'compacto', half: 'intermediário', full: 'expandido' };

/** Resumo de uma linha da camada ativa. Só formata o valor exportado; ausente vira "sem dado". */
function layerSummary(index, district, layer, category) {
  const meta = LAYER_META[layer];
  if (!meta) return null;
  const label = LAYERS.find((item) => item.key === layer)?.label ?? layer;
  const value = layerValue(
    district,
    layer,
    layer === 'offer' || layer === 'score' ? resolveCategory(index, category) : null,
    index,
  );
  if (value === null) return `${label}: sem dado`;
  const info = (index.meta?.catalogo_indicadores ?? []).find((item) => item.chave === meta.catalogKey) ?? {};
  const formatted = new Intl.NumberFormat('pt-BR', {
    minimumFractionDigits: meta.digits,
    maximumFractionDigits: meta.digits,
  }).format(value);
  const unit = layer === 'score' ? 'de 100' : String(info.unidade ?? '').trim();
  if (/^R\$\s*\/\s*m[eê]s$/i.test(unit)) return `${label}: R$ ${formatted} por mês`;
  return `${label}: ${formatted}${unit ? ` ${unit}` : ''}`;
}

class MapBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { failed: false };
  }

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (this.state.failed) {
      return (
        <div className="explorer__map-message" role="alert">
          <p>Não foi possível carregar o mapa. A lista de distritos e a ficha continuam disponíveis no painel.</p>
          <Button size="sm" variant="secondary" onClick={() => window.location.reload()}>
            Recarregar a página
          </Button>
        </div>
      );
    }
    return this.props.children;
  }
}

/**
 * Casca do Explorer: mapa sempre montado + painel contextual (Lupa, Distritos, Ficha).
 * No mobile o painel é um bottom sheet com três alturas. Não conhece a URL nem a conversa:
 * recebe o estado territorial já pronto e a conversa como encaixe.
 *
 * @param {{
 *   index: ReturnType<typeof import('../territory/data/territoryData.js').buildIndex>,
 *   params: ReturnType<typeof import('../territory/hooks/useTerritoryParams.js').useTerritoryParams>,
 *   conversation: import('react').ReactNode,
 *   onAskLupa?: (district: any) => void,
 *   onExit?: () => void,
 * }} props
 */
export default function ExplorerView({ index, params, conversation, onAskLupa, onExit }) {
  const [tab, setTab] = useState(params.district ? 'ficha' : 'lupa');
  const [sheet, setSheet] = useState('half');
  const [picking, setPicking] = useState(false);
  const baseId = useId();
  const layerId = `${baseId}-layer`;
  const tabRefs = useRef({});

  const selected = params.district ? (index.byCode.get(params.district) ?? null) : null;
  const compared = params.compare ? (index.byCode.get(params.compare) ?? null) : null;
  const categories = territoryCategories(index);
  const activeCategory = resolveCategory(index, params.category);

  const sheetIndex = SHEET_STATES.indexOf(sheet);
  const summary = selected ? layerSummary(index, selected, params.layer, params.category) : null;
  const openSheet = () => setSheet((current) => (current === 'compact' ? 'half' : current));

  function handleSelect(code) {
    if (code !== params.district) params.selectDistrict(code);
    setTab('ficha');
    openSheet();
  }

  function startPickCompare() {
    setPicking(true);
    setSheet('compact');
  }

  function handleMapSelect(code) {
    if (picking && selected && code !== params.district) {
      params.selectCompare(code);
      setPicking(false);
      setTab('compare');
      openSheet();
      return;
    }
    handleSelect(code);
  }

  function askAboutComparison() {
    setTab('lupa');
    openSheet();
    onAskLupa?.(selected, compared);
  }

  function askLupa() {
    setTab('lupa');
    openSheet();
    onAskLupa?.(selected);
  }

  function openCompare() {
    setTab('compare');
    openSheet();
  }

  function onTabKeyDown(event) {
    const current = TABS.findIndex((item) => item.key === tab);
    let next = null;
    if (event.key === 'ArrowRight') next = (current + 1) % TABS.length;
    else if (event.key === 'ArrowLeft') next = (current - 1 + TABS.length) % TABS.length;
    else if (event.key === 'Home') next = 0;
    else if (event.key === 'End') next = TABS.length - 1;
    if (next === null) return;
    event.preventDefault();
    const key = TABS[next].key;
    setTab(key);
    tabRefs.current[key]?.focus();
  }

  return (
    <div className="explorer" data-sheet={sheet}>
      <p className="visually-hidden" role="status">
        {selected ? `Distrito selecionado: ${selected.nm_dist}.` : ''}
      </p>

      <section className="explorer__map-area" aria-label="Mapa e camadas">
        <div className="explorer__toolbar">
          <div className="explorer__control">
            <label htmlFor={layerId}>Camada</label>
            <select id={layerId} value={params.layer} onChange={(event) => params.selectLayer(event.target.value)}>
              {LAYERS.map((layer) => (
                <option key={layer.key} value={layer.key}>
                  {layer.label}
                </option>
              ))}
            </select>
          </div>
          {(params.layer === 'offer' || params.layer === 'score') && categories.length > 0 ? (
            <div className="explorer__chips" role="group" aria-label="Categoria da camada de oferta">
              {categories.map((item) => (
                <button
                  type="button"
                  key={item.key}
                  className="explorer__chip"
                  aria-pressed={item.key === activeCategory}
                  onClick={() => params.selectCategory(item.key)}
                >
                  {item.label}
                </button>
              ))}
            </div>
          ) : null}
        </div>

        {picking && selected ? (
          <div className="explorer__pick" role="status">
            <span>Clique em um distrito no mapa para comparar com {selected.nm_dist}.</span>
            <Button size="sm" variant="secondary" onClick={() => setPicking(false)}>
              Cancelar
            </Button>
          </div>
        ) : null}

        <div className="explorer__map">
          <MapBoundary>
            <Suspense
              fallback={
                <div className="explorer__map-message" role="status">
                  Carregando mapa…
                </div>
              }
            >
              <TerritoryMap
                index={index}
                layer={params.layer}
                category={params.category}
                selected={params.district}
                compare={params.compare}
                onSelect={handleMapSelect}
              />
            </Suspense>
          </MapBoundary>
        </div>
      </section>

      <aside className="explorer__panel" aria-label="Painel contextual">
        <div className="explorer__head">
          <div className="explorer__head-text">
            <h2 className="explorer__title">{selected ? selected.nm_dist : 'Explorar distritos'}</h2>
            {selected ? (
              <p className="explorer__sub explorer__sub--code mono">{selected.cd_dist}</p>
            ) : (
              <p className="explorer__sub explorer__sub--code">Selecione um distrito no mapa ou na lista.</p>
            )}
            <p className="explorer__summary">{summary ?? 'Selecione um distrito no mapa.'}</p>
          </div>
          {onExit ? (
            <span className="explorer__exit">
              <Button size="sm" variant="ghost" onClick={onExit}>
                <span className="explorer__exit-long">Voltar ao início</span>
                <span className="explorer__exit-short">Início</span>
              </Button>
            </span>
          ) : null}
          <button type="button" className="explorer__details-btn" onClick={() => setSheet('half')}>
            Ver detalhes
          </button>
          <div className="explorer__sheet-controls">
            <button
              type="button"
              className="explorer__sheet-btn"
              aria-label={`Recolher painel (atual: ${SHEET_LABELS[sheet]})`}
              disabled={sheetIndex === 0}
              onClick={() => setSheet(SHEET_STATES[Math.max(sheetIndex - 1, 0)])}
            >
              <ChevronDown aria-hidden="true" size={20} />
            </button>
            <button
              type="button"
              className="explorer__sheet-btn"
              aria-label={`Expandir painel (atual: ${SHEET_LABELS[sheet]})`}
              disabled={sheetIndex === SHEET_STATES.length - 1}
              onClick={() => setSheet(SHEET_STATES[Math.min(sheetIndex + 1, SHEET_STATES.length - 1)])}
            >
              <ChevronUp aria-hidden="true" size={20} />
            </button>
          </div>
        </div>

        <div className="explorer__tabs" role="tablist" aria-label="Seções do painel" onKeyDown={onTabKeyDown}>
          {TABS.map((item) => (
            <button
              type="button"
              role="tab"
              key={item.key}
              id={`${baseId}-tab-${item.key}`}
              ref={(node) => {
                tabRefs.current[item.key] = node;
              }}
              className="explorer__tab"
              aria-selected={tab === item.key}
              aria-controls={`${baseId}-pane-${item.key}`}
              tabIndex={tab === item.key ? 0 : -1}
              onClick={() => setTab(item.key)}
            >
              {item.label}
            </button>
          ))}
        </div>

        <div
          role="tabpanel"
          id={`${baseId}-pane-lupa`}
          aria-labelledby={`${baseId}-tab-lupa`}
          className="explorer__pane explorer__pane--lupa"
          hidden={tab !== 'lupa'}
        >
          {conversation}
        </div>

        <div
          role="tabpanel"
          id={`${baseId}-pane-districts`}
          aria-labelledby={`${baseId}-tab-districts`}
          className="explorer__pane explorer__pane--districts"
          hidden={tab !== 'districts'}
        >
          <DistrictSearch
            className="explorer__search"
            index={index}
            selected={params.district}
            compare={params.compare}
            onSelect={handleSelect}
          />
        </div>

        <div
          role="tabpanel"
          id={`${baseId}-pane-ficha`}
          aria-labelledby={`${baseId}-tab-ficha`}
          className="explorer__pane explorer__pane--ficha"
          hidden={tab !== 'ficha'}
        >
          {selected ? (
            <DistrictFicha
              index={index}
              district={selected}
              category={params.category}
              onCategoryChange={params.selectCategory}
              onAskLupa={askLupa}
              onCompare={openCompare}
            />
          ) : (
            <p className="explorer__empty">
              Nenhum distrito selecionado. Escolha um no mapa ou na aba Distritos para ver a ficha territorial.
            </p>
          )}
        </div>

        <div
          role="tabpanel"
          id={`${baseId}-pane-compare`}
          aria-labelledby={`${baseId}-tab-compare`}
          className="explorer__pane explorer__pane--compare"
          hidden={tab !== 'compare'}
        >
          <ComparisonView
            index={index}
            districtCode={params.district}
            compareCode={params.compare}
            category={params.category}
            onPickCompare={params.selectCompare}
            onClearCompare={params.clearCompare}
            onPickOnMap={startPickCompare}
            onAskLupa={askAboutComparison}
          />
        </div>
      </aside>
    </div>
  );
}
