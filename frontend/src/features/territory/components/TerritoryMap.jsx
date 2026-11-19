import { useCallback, useEffect, useMemo, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { GeoJSON, MapContainer, useMap } from 'react-leaflet';
import Button from '../../../shared/ui/Button.jsx';
import { CATEGORY_LABELS } from '../data/territoryData.js';
import { LAYER_META, buildClassification, legendItems } from '../data/mapLayers.js';
import { LAYERS } from '../state/territoryParams.js';
import './TerritoryMap.css';

function prefersReducedMotion() {
  return typeof window !== 'undefined' && Boolean(window.matchMedia?.('(prefers-reduced-motion: reduce)').matches);
}

function boundsOf(index, code) {
  if (!code) return null;
  const feature = index.geojson.features.find((item) => item.properties?.cd_dist === code);
  return feature ? L.geoJSON(feature).getBounds() : null;
}

/* ---------- polígonos dos distritos (a camada nunca é recriada; só as classes mudam) ---------- */

function DistrictLayer({ geojson, classes, selected, compare, onSelect }) {
  const layerRef = useRef(null);
  const onSelectRef = useRef(onSelect);

  useEffect(() => {
    onSelectRef.current = onSelect;
  }, [onSelect]);

  const classNameFor = useCallback(
    (code) => {
      const parts = ['tmap-d'];
      const cls = classes.get(code);
      parts.push(cls ? `tmap-d--c${cls}` : 'tmap-d--nodata');
      if (code === selected) parts.push('tmap-d--selected');
      if (code === compare) parts.push('tmap-d--compare');
      return parts.join(' ');
    },
    [classes, selected, compare],
  );

  const style = useCallback(
    (feature) => ({ weight: 1, className: classNameFor(feature?.properties?.cd_dist) }),
    [classNameFor],
  );

  const onEachFeature = useCallback((feature, layer) => {
    const code = feature?.properties?.cd_dist;
    const name = document.createElement('span');
    name.textContent = feature?.properties?.nm_dist ?? '';
    layer.bindTooltip(name, { sticky: true, direction: 'top', className: 'tmap-tooltip', opacity: 1 });
    layer.on('click', () => onSelectRef.current?.(code));
  }, []);

  // Atualiza as classes dos polígonos já existentes (sem remontar a camada).
  useEffect(() => {
    const group = layerRef.current;
    if (!group) return;
    group.eachLayer((layer) => {
      const element = layer.getElement?.();
      if (!element) return;
      const code = layer.feature?.properties?.cd_dist;
      for (const name of [...element.classList]) {
        if (name.startsWith('tmap-d')) element.classList.remove(name);
      }
      element.classList.add(...classNameFor(code).split(' '));
      if (code === selected || code === compare) layer.bringToFront();
    });
  }, [classNameFor, selected, compare]);

  return <GeoJSON ref={layerRef} data={geojson} style={style} onEachFeature={onEachFeature} />;
}

/* ---------- botões de enquadramento (explícitos: o mapa não se move sozinho) ---------- */

function MapActions({ bounds, selectedBounds }) {
  const map = useMap();
  const toolsRef = useRef(null);
  const initialised = useRef(false);

  useEffect(() => {
    if (!toolsRef.current) return;
    L.DomEvent.disableClickPropagation(toolsRef.current);
    L.DomEvent.disableScrollPropagation(toolsRef.current);
  }, []);

  // Ao abrir já com ?district= na URL, enquadra o distrito uma única vez.
  useEffect(() => {
    if (initialised.current) return;
    initialised.current = true;
    if (selectedBounds) map.fitBounds(selectedBounds, { padding: [32, 32], maxZoom: 13, animate: false });
  }, [map, selectedBounds]);

  function go(target, maxZoom) {
    const options = { padding: [32, 32], maxZoom };
    if (prefersReducedMotion()) map.fitBounds(target, { ...options, animate: false });
    else map.flyToBounds(target, { ...options, duration: 0.6 });
  }

  return (
    <div className="tmap__tools" ref={toolsRef}>
      <Button size="sm" variant="secondary" onClick={() => go(bounds, 12)}>
        Município inteiro
      </Button>
      <Button size="sm" variant="secondary" disabled={!selectedBounds} onClick={() => go(selectedBounds, 13)}>
        Centralizar no distrito
      </Button>
    </div>
  );
}

/* ---------- legenda ---------- */

const legendInitialized = new WeakSet();

/** Fecha a legenda uma única vez em telas pequenas, para ela não cobrir o mapa. */
function collapseLegendOnSmallScreens(element) {
  if (!element || legendInitialized.has(element)) return;
  legendInitialized.add(element);
  if (typeof window !== 'undefined' && window.matchMedia?.('(max-width: 767px)').matches) {
    element.open = false;
  }
}

/** Unidade, fonte e período, sem repetir o período quando a fonte já o traz. */
function legendMeta(info) {
  const parts = [info.unidade, info.fonte].filter((item) => item !== null && item !== undefined && item !== '');
  const period = info.periodo;
  const hasPeriod = period !== null && period !== undefined && period !== '';
  if (hasPeriod && !String(info.fonte ?? '').includes(String(period))) parts.push(period);
  return parts.join(' · ');
}

function MapLegend({ index, classification }) {
  const { layer, category, withData, total } = classification;
  const layerLabel = LAYERS.find((item) => item.key === layer)?.label ?? layer;
  const catalogKey = LAYER_META[layer]?.catalogKey;
  const info = (index.meta?.catalogo_indicadores ?? []).find((item) => item.chave === catalogKey) ?? {};
  const items = legendItems(classification);
  const missing = total - withData;
  const categoryLabel = category ? (CATEGORY_LABELS[category] ?? category) : null;

  return (
    <details className="tmap-legend" open ref={collapseLegendOnSmallScreens}>
      <summary>
        Legenda: {layerLabel}
        {(layer === 'offer' || layer === 'score') && categoryLabel ? ` · ${categoryLabel}` : ''}
      </summary>
      <div className="tmap-legend__body">
        <p className="tmap-legend__meta">
          {layer === 'score' ? 'pontos de 0 a 100 · ML v2, triagem distrital' : legendMeta(info)}
        </p>
        <ul className="tmap-legend__list">
          {items.map((item) => (
            <li key={item.cls}>
              <span className={`tmap-swatch tmap-swatch--c${item.cls}`} aria-hidden="true" />
              <span>
                {item.label} <span className="tmap-legend__count">({item.count})</span>
              </span>
            </li>
          ))}
          {missing > 0 ? (
            <li>
              <span className="tmap-swatch tmap-swatch--nodata" aria-hidden="true" />
              <span>
                Sem dado <span className="tmap-legend__count">({missing})</span>
              </span>
            </li>
          ) : null}
        </ul>
        <p className="tmap-legend__note">
          Da menor faixa (primeira linha) à maior (última). Os intervalos dividem os distritos com dado em grupos de tamanho
          semelhante.
        </p>
        {layer === 'score' ? (
          <p className="tmap-legend__note">
            Prioridade de investigação territorial, não probabilidade de lucro nem previsão de demanda. A concorrência
            por raio não entra no cálculo. Distrito sem nenhum ponto mapeado recebe a maior lacuna, o que não prova
            ausência de oferta.
          </p>
        ) : null}
        {layer === 'offer' ? (
          <p className="tmap-legend__note">
            Pontos mapeados (Overture) não equivalem a estabelecimentos em funcionamento. Zero ponto não prova ausência
            de concorrência.
          </p>
        ) : null}
      </div>
    </details>
  );
}

/* ---------- mapa ---------- */

/**
 * Mapa dos distritos. Sem basemap. Mantenha-o sempre montado: trocar camada, seleção ou comparação
 * só atualiza as classes dos polígonos. O elemento pai precisa ter altura definida.
 *
 * @param {{
 *   index: ReturnType<typeof import('../data/territoryData.js').buildIndex>,
 *   layer: string,
 *   category: string | null,
 *   selected: string | null,
 *   compare: string | null,
 *   onSelect: (code: string) => void,
 *   className?: string,
 * }} props
 */
export default function TerritoryMap({ index, layer, category, selected, compare, onSelect, className = '' }) {
  const classification = useMemo(() => buildClassification(index, layer, category), [index, layer, category]);
  const bounds = useMemo(() => L.geoJSON(index.geojson).getBounds(), [index.geojson]);
  const maxBounds = useMemo(() => bounds.pad(0.6), [bounds]);
  const selectedBounds = useMemo(() => boundsOf(index, selected), [index, selected]);

  return (
    <div
      className={['tmap', className].filter(Boolean).join(' ')}
      role="region"
      aria-label={`Mapa dos ${index.districts.length} distritos de São Paulo. Use a lista de distritos como alternativa ao mapa.`}
    >
      <MapContainer
        className="tmap__map"
        bounds={bounds}
        boundsOptions={{ padding: [16, 16] }}
        maxBounds={maxBounds}
        maxBoundsViscosity={0.8}
        minZoom={8}
        zoomSnap={0.25}
        attributionControl={false}
      >
        <DistrictLayer
          geojson={index.geojson}
          classes={classification.classes}
          selected={selected}
          compare={compare}
          onSelect={onSelect}
        />
        <MapActions bounds={bounds} selectedBounds={selectedBounds} />
      </MapContainer>
      <MapLegend index={index} classification={classification} />
    </div>
  );
}
