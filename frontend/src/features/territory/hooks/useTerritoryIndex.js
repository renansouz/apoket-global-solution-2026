import { useCallback, useEffect, useState } from 'react';
import { loadTerritory } from '../data/territoryData.js';

/**
 * Carrega os dados territoriais (uma única vez, com cache em loadTerritory).
 * status: 'loading' | 'ready' | 'error'
 *
 * @returns {{ status: 'loading'|'ready'|'error', index: ReturnType<typeof import('../data/territoryData.js').buildIndex> | null, error: Error | null, retry: () => void }}
 */
export function useTerritoryIndex() {
  const [state, setState] = useState({ status: 'loading', index: null, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setState({ status: 'loading', index: null, error: null });
    loadTerritory()
      .then((index) => {
        if (!cancelled) setState({ status: 'ready', index, error: null });
      })
      .catch((error) => {
        if (!cancelled) setState({ status: 'error', index: null, error });
      });
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  const retry = useCallback(() => setAttempt((value) => value + 1), []);

  return { ...state, retry };
}
