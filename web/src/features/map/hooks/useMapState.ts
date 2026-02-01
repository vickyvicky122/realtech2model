/**
 * Custom hook for managing map viewport state
 * Provides smooth transitions and optimized state updates
 */

import { useCallback, useState } from 'react';
import type { ViewState } from '../../../types/geo';
import type { MapMoveEvent } from '../types';

interface UseMapStateOptions {
  longitude: number;
  latitude: number;
  zoom: number;
  bearing?: number;
  pitch?: number;
}

interface UseMapStateReturn {
  viewState: ViewState;
  onMove: (evt: MapMoveEvent) => void;
  setViewState: (viewState: ViewState) => void;
  flyTo: (options: Partial<ViewState>) => void;
}

/**
 * Hook for managing map viewport state with smooth transitions
 * @param initialState - Initial viewport state
 * @returns View state and handlers for map interactions
 */
export function useMapState(initialState: UseMapStateOptions): UseMapStateReturn {
  const [viewState, setViewState] = useState<ViewState>({
    longitude: initialState.longitude,
    latitude: initialState.latitude,
    zoom: initialState.zoom,
    bearing: initialState.bearing ?? 0,
    pitch: initialState.pitch ?? 0,
  });

  /**
   * Handle map move events (pan, zoom, rotate)
   * Updates state smoothly for responsive interactions
   */
  const onMove = useCallback((evt: MapMoveEvent) => {
    setViewState(evt.viewState);
  }, []);

  /**
   * Programmatically fly to a new viewport
   * Merges partial state with current state
   */
  const flyTo = useCallback((options: Partial<ViewState>) => {
    setViewState((prev) => ({
      ...prev,
      ...options,
    }));
  }, []);

  return {
    viewState,
    onMove,
    setViewState,
    flyTo,
  };
}
