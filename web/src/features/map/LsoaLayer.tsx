/**
 * LSOA Boundary Layer component
 * Displays ~5,000 LSOA polygon boundaries using Mapbox vector tiles
 * Supports market heat coloring via feature state
 */

import { useCallback, useEffect } from 'react';
import { Source, Layer, useMap } from 'react-map-gl/mapbox';
import type { MapLayerMouseEvent } from 'react-map-gl/mapbox';
import { useMapHover } from './hooks/useMapHover';
import type { LsoaLayerProps, HeatDataMap } from './types';

/** Default LSOA source configuration */
const LSOA_SOURCE_ID = 'lsoa-source';
const LSOA_SOURCE_LAYER = (import.meta.env.VITE_LSOA_SOURCE_LAYER as string) || 'lsoa-boundaries';

/** Layer IDs */
const LSOA_FILL_LAYER_ID = 'lsoa-fill';
const LSOA_OUTLINE_LAYER_ID = 'lsoa-outline';

/** Heat color constants */
export const HEAT_COLORS = {
  low: '#22c55e',      // green-500 - opportunity/undervalued
  neutral: '#fbbf24',  // amber-400 - neutral
  high: '#ef4444',     // red-500 - hot/overvalued
  noData: '#94a3b8',   // gray-400 - no data available
} as const;

/** Get LSOA tileset URL from environment or props */
function getLsoaTilesetUrl(override?: string): string | undefined {
  return override ?? (import.meta.env.VITE_LSOA_TILESET_URL as string | undefined);
}

/**
 * Generate fill paint configuration with heat coloring support
 * Uses feature-state for dynamic heat values
 */
function createFillPaint(): mapboxgl.FillPaint {
  return {
    'fill-color': [
      'case',
      // If hasHeatData is true, use interpolated heat color
      ['boolean', ['feature-state', 'hasHeatData'], false],
      [
        'interpolate',
        ['linear'],
        ['coalesce', ['feature-state', 'marketHeat'], 0],
        -100, HEAT_COLORS.low,     // Green for -100 (opportunity)
        0, HEAT_COLORS.neutral,    // Yellow for 0 (neutral)
        100, HEAT_COLORS.high,     // Red for +100 (hot)
      ],
      // Default color when no heat data
      HEAT_COLORS.noData,
    ],
    'fill-opacity': [
      'case',
      // Higher opacity on hover
      ['boolean', ['feature-state', 'hover'], false],
      0.7,
      // Higher base opacity when heat data is available
      ['boolean', ['feature-state', 'hasHeatData'], false],
      0.5,
      // Low opacity for no-data areas
      0.15,
    ],
  } as mapboxgl.FillPaint;
}

/** LSOA outline layer paint configuration */
const outlinePaint: mapboxgl.LinePaint = {
  'line-color': [
    'case',
    ['boolean', ['feature-state', 'hover'], false],
    '#1f2937', // gray-800 on hover
    '#627BC1',
  ],
  'line-width': [
    'interpolate',
    ['linear'],
    ['zoom'],
    9, 0.5,
    12, 1,
    16, 2,
  ],
  'line-opacity': [
    'case',
    ['boolean', ['feature-state', 'hover'], false],
    1,
    0.6,
  ],
};

/** Extended props to include heat data */
export interface LsoaLayerWithHeatProps extends LsoaLayerProps {
  /** Market heat data map indexed by LSOA code */
  heatData?: HeatDataMap;
}

export function LsoaLayer({
  tilesetUrl,
  visible = true,
  onHover,
  onClick,
  heatData,
}: LsoaLayerWithHeatProps) {
  const { current: map } = useMap();
  const resolvedTilesetUrl = getLsoaTilesetUrl(tilesetUrl);

  // Handle hover state
  const { onMouseEnter, onMouseLeave } = useMapHover({
    sourceId: LSOA_SOURCE_ID,
    sourceLayer: LSOA_SOURCE_LAYER,
    onHoverChange: (featureId, properties) => {
      onHover?.(properties?.lsoa_code as string ?? null);
    },
  });

  // Handle click events
  const handleClick = useCallback(
    (event: MapLayerMouseEvent) => {
      if (event.features && event.features.length > 0) {
        const feature = event.features[0];
        const lsoaCode = feature.properties?.lsoa_code;
        if (lsoaCode && onClick) {
          onClick(lsoaCode);
        }
      }
    },
    [onClick]
  );

  /**
   * Apply heat data to feature states when data changes
   */
  useEffect(() => {
    if (!map || !heatData) return;

    // Set feature state for each LSOA with heat data
    heatData.forEach((data, lsoaCode) => {
      try {
        // We need the feature ID, which should match lsoa_code in the tileset
        // Use lsoa_code as the feature ID for setFeatureState
        map.setFeatureState(
          {
            source: LSOA_SOURCE_ID,
            sourceLayer: LSOA_SOURCE_LAYER,
            id: lsoaCode,
          },
          {
            marketHeat: data.market_heat,
            hasHeatData: true,
          }
        );
      } catch {
        // Source may not be loaded yet, ignore error
      }
    });

    // Cleanup function to remove feature states
    return () => {
      heatData.forEach((_, lsoaCode) => {
        try {
          map.removeFeatureState({
            source: LSOA_SOURCE_ID,
            sourceLayer: LSOA_SOURCE_LAYER,
            id: lsoaCode,
          });
        } catch {
          // Ignore cleanup errors
        }
      });
    };
  }, [map, heatData]);

  // Don't render if no tileset URL configured
  if (!resolvedTilesetUrl) {
    return null;
  }

  // Don't render if not visible
  if (!visible) {
    return null;
  }

  return (
    <Source
      id={LSOA_SOURCE_ID}
      type="vector"
      url={resolvedTilesetUrl}
      promoteId="lsoa_code"
    >
      {/* Fill layer for polygon areas */}
      <Layer
        id={LSOA_FILL_LAYER_ID}
        type="fill"
        source-layer={LSOA_SOURCE_LAYER}
        paint={createFillPaint()}
        onMouseEnter={onMouseEnter}
        onMouseLeave={onMouseLeave}
        onClick={handleClick}
      />

      {/* Outline layer for boundary lines */}
      <Layer
        id={LSOA_OUTLINE_LAYER_ID}
        type="line"
        source-layer={LSOA_SOURCE_LAYER}
        paint={outlinePaint}
      />
    </Source>
  );
}

// Export layer IDs for external use (e.g., in tests)
export { LSOA_SOURCE_ID, LSOA_SOURCE_LAYER, LSOA_FILL_LAYER_ID, LSOA_OUTLINE_LAYER_ID };
