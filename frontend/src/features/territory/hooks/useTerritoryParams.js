import { useCallback, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { LAYERS, applyTerritoryPatch, parseTerritoryParams } from '../state/territoryParams.js';

const LAYER_KEYS = new Set(LAYERS.map((layer) => layer.key));

/**
 * Estado territorial vindo da URL (?district=&category=&layer=&compare=).
 * Passe o índice de loadTerritory() quando estiver disponível para validar contra os 96 distritos.
 *
 * Selecionar distrito/comparação cria entrada no histórico (voltar desfaz).
 * Trocar categoria/camada substitui a entrada atual.
 *
 * @param {{ byCode?: Map<string, any>, meta?: any } | null} [index]
 */
export function useTerritoryParams(index = null) {
  const [searchParams, setSearchParams] = useSearchParams();

  const state = useMemo(() => parseTerritoryParams(searchParams, index), [searchParams, index]);

  const update = useCallback(
    (patch, { replace = false } = {}) => {
      setSearchParams((previous) => applyTerritoryPatch(previous, patch), { replace });
    },
    [setSearchParams],
  );

  const knows = useCallback((code) => (index?.byCode ? index.byCode.has(code) : true), [index]);

  const selectDistrict = useCallback(
    (code) => {
      if (code !== null && (typeof code !== 'string' || !knows(code))) return;
      update({ district: code });
    },
    [update, knows],
  );

  const selectCompare = useCallback(
    (code) => {
      if (code !== null && (typeof code !== 'string' || !knows(code))) return;
      update({ compare: code });
    },
    [update, knows],
  );

  const selectCategory = useCallback((category) => update({ category }, { replace: true }), [update]);

  const selectLayer = useCallback(
    (layer) => {
      if (layer !== null && !LAYER_KEYS.has(layer)) return;
      update({ layer }, { replace: true });
    },
    [update],
  );

  return {
    ...state,
    selectDistrict,
    selectCompare,
    selectCategory,
    selectLayer,
    clearDistrict: useCallback(() => update({ district: null }), [update]),
    clearCompare: useCallback(() => update({ compare: null }), [update]),
  };
}
