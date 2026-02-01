/**
 * Map click handler hook
 * Manages LSOA selection state and click behavior
 */

import { useCallback, useState } from 'react';
import type { MapLayerMouseEvent } from 'react-map-gl/mapbox';
import { LSOA_FILL_LAYER_ID } from '../LsoaLayer';

/** Return type for useMapClick hook */
export interface UseMapClickResult {
  /** Currently selected LSOA code, or null if none selected */
  selectedLsoaCode: string | null;
  /** Click handler to attach to map */
  handleClick: (event: MapLayerMouseEvent) => void;
  /** Clear the current selection */
  clearSelection: () => void;
  /** Manually set the selected LSOA code */
  setSelectedLsoaCode: (code: string | null) => void;
}

/**
 * Hook to manage LSOA click selection on the map
 *
 * - Clicking on an LSOA polygon selects it
 * - Clicking outside LSOA areas clears selection (click-away behavior)
 * - Clicking on a different LSOA updates the selection
 *
 * @returns Selection state and handlers
 *
 * @example
 * ```tsx
 * const { selectedLsoaCode, handleClick, clearSelection } = useMapClick();
 *
 * <Map onClick={handleClick}>
 *   <LsoaLayer />
 * </Map>
 *
 * {selectedLsoaCode && (
 *   <LsoaDetail lsoaCode={selectedLsoaCode} onClose={clearSelection} />
 * )}
 * ```
 */
export function useMapClick(): UseMapClickResult {
  const [selectedLsoaCode, setSelectedLsoaCode] = useState<string | null>(null);

  const handleClick = useCallback((event: MapLayerMouseEvent) => {
    // Check if click was on LSOA fill layer
    const feature = event.features?.find(
      (f) => f.layer?.id === LSOA_FILL_LAYER_ID
    );

    if (feature?.properties?.lsoa_code) {
      // Clicked on an LSOA - select it
      setSelectedLsoaCode(feature.properties.lsoa_code as string);
    } else {
      // Clicked outside LSOA - close panel (click-away behavior)
      setSelectedLsoaCode(null);
    }
  }, []);

  const clearSelection = useCallback(() => {
    setSelectedLsoaCode(null);
  }, []);

  return {
    selectedLsoaCode,
    handleClick,
    clearSelection,
    setSelectedLsoaCode,
  };
}
