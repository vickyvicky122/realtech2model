/**
 * Custom hook for managing map hover state
 * Handles feature state updates for hover highlighting
 */

import { useCallback, useState, useRef } from 'react';
import { useMap } from 'react-map-gl/mapbox';
import type { MapLayerMouseEvent } from 'react-map-gl/mapbox';

interface UseMapHoverOptions {
  /** Source ID for the layer */
  sourceId: string;
  /** Source layer name (for vector tiles) */
  sourceLayer: string;
  /** Callback when hover state changes */
  onHoverChange?: (
    featureId: string | number | null,
    properties: Record<string, unknown> | null
  ) => void;
}

interface UseMapHoverReturn {
  /** Currently hovered feature ID */
  hoveredFeatureId: string | number | null;
  /** Handler for mouse enter events */
  onMouseEnter: (event: MapLayerMouseEvent) => void;
  /** Handler for mouse leave events */
  onMouseLeave: () => void;
}

/**
 * Hook for managing hover state on map features
 * Updates Mapbox feature state for styling and tracks hovered feature
 */
export function useMapHover({
  sourceId,
  sourceLayer,
  onHoverChange,
}: UseMapHoverOptions): UseMapHoverReturn {
  const { current: map } = useMap();
  const [hoveredFeatureId, setHoveredFeatureId] = useState<string | number | null>(null);
  const previousHoveredIdRef = useRef<string | number | null>(null);

  /**
   * Clear hover state from previously hovered feature
   */
  const clearPreviousHover = useCallback(() => {
    if (map && previousHoveredIdRef.current !== null) {
      try {
        map.setFeatureState(
          {
            source: sourceId,
            sourceLayer,
            id: previousHoveredIdRef.current,
          },
          { hover: false }
        );
      } catch {
        // Feature may no longer exist, ignore error
      }
    }
  }, [map, sourceId, sourceLayer]);

  /**
   * Handle mouse enter on a feature
   */
  const onMouseEnter = useCallback(
    (event: MapLayerMouseEvent) => {
      if (!map || !event.features || event.features.length === 0) {
        return;
      }

      const feature = event.features[0];
      const featureId = feature.id;

      if (featureId === undefined || featureId === null) {
        return;
      }

      // Clear previous hover state
      clearPreviousHover();

      // Set new hover state
      try {
        map.setFeatureState(
          {
            source: sourceId,
            sourceLayer,
            id: featureId,
          },
          { hover: true }
        );
      } catch {
        // Source may not be loaded yet, ignore error
        return;
      }

      // Update state
      setHoveredFeatureId(featureId);
      previousHoveredIdRef.current = featureId;

      // Notify callback
      onHoverChange?.(featureId, feature.properties as Record<string, unknown> | null);

      // Change cursor to pointer
      map.getCanvas().style.cursor = 'pointer';
    },
    [map, sourceId, sourceLayer, clearPreviousHover, onHoverChange]
  );

  /**
   * Handle mouse leave from a feature
   */
  const onMouseLeave = useCallback(() => {
    // Clear hover state
    clearPreviousHover();

    // Reset state
    setHoveredFeatureId(null);
    previousHoveredIdRef.current = null;

    // Notify callback
    onHoverChange?.(null, null);

    // Reset cursor
    if (map) {
      map.getCanvas().style.cursor = '';
    }
  }, [map, clearPreviousHover, onHoverChange]);

  return {
    hoveredFeatureId,
    onMouseEnter,
    onMouseLeave,
  };
}
