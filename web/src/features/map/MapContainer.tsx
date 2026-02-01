/**
 * Main map container component using react-map-gl
 * Displays an interactive map of London with pan and zoom controls
 * Includes LSOA boundaries with market heat coloring
 */

import { useState } from 'react';
import Map, { NavigationControl } from 'react-map-gl/mapbox';
import 'mapbox-gl/dist/mapbox-gl.css';
import { useMapState } from './hooks/useMapState';
import { useHeatDataMap } from './hooks/useMarketHeatData';
import { useMapClick } from './hooks/useMapClick';
import { LsoaLayer, LSOA_FILL_LAYER_ID } from './LsoaLayer';
import { MapLegend } from './MapLegend';
import { LsoaDetail } from '../lsoa/LsoaDetail';
import { InfoButton } from '../../components/InfoButton';
import { MethodologyModal } from '../../components/MethodologyModal';
import type { MapContainerProps, MapLoadEvent } from './types';
import {
  LONDON_CENTER,
  DEFAULT_ZOOM,
  MIN_ZOOM,
  MAX_ZOOM,
} from '../../types/geo';

/** Default map style - light theme for heat overlays */
const MAP_STYLE = 'mapbox://styles/mapbox/light-v11';

/** Get Mapbox token from environment variable */
function getMapboxToken(): string | undefined {
  return import.meta.env.VITE_MAPBOX_TOKEN as string | undefined;
}

export function MapContainer({ className, onLoad }: MapContainerProps) {
  const mapboxToken = getMapboxToken();
  const [isMethodologyOpen, setIsMethodologyOpen] = useState(false);

  const { viewState, onMove } = useMapState({
    longitude: LONDON_CENTER[0],
    latitude: LONDON_CENTER[1],
    zoom: DEFAULT_ZOOM,
  });

  // Fetch market heat data
  const { heatDataMap, isLoading: isHeatDataLoading, isError: isHeatDataError } = useHeatDataMap();

  // LSOA click handling for detail panel
  const { selectedLsoaCode, handleClick, clearSelection } = useMapClick();

  const handleLoad = (event: MapLoadEvent) => {
    onLoad?.(event);
  };

  if (!mapboxToken) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-gray-100">
        <div className="max-w-md rounded-lg border border-amber-200 bg-amber-50 p-6 text-center">
          <h2 className="mb-2 text-lg font-semibold text-amber-800">
            Mapbox Token Required
          </h2>
          <p className="text-sm text-amber-700">
            Please set the <code className="rounded bg-amber-100 px-1">VITE_MAPBOX_TOKEN</code> environment variable
            in your <code className="rounded bg-amber-100 px-1">.env</code> file.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className={className ?? 'h-screen w-screen'}>
      <Map
        {...viewState}
        onMove={onMove}
        onLoad={handleLoad}
        onClick={handleClick}
        mapboxAccessToken={mapboxToken}
        mapStyle={MAP_STYLE}
        minZoom={MIN_ZOOM}
        maxZoom={MAX_ZOOM}
        style={{ width: '100%', height: '100%' }}
        attributionControl={true}
        interactiveLayerIds={[LSOA_FILL_LAYER_ID]}
        reuseMaps
      >
        <LsoaLayer heatData={heatDataMap} />
        <NavigationControl position="top-right" />
      </Map>

      {/* Map Legend - show when not loading */}
      <MapLegend visible={!isHeatDataLoading} />

      {/* Heat data loading indicator */}
      {isHeatDataLoading && (
        <div className="absolute bottom-6 left-4 z-10 rounded-lg bg-white/95 px-4 py-2 shadow-lg">
          <span className="text-sm text-gray-600">Loading market data...</span>
        </div>
      )}

      {/* Heat data error indicator */}
      {isHeatDataError && !isHeatDataLoading && (
        <div className="absolute bottom-20 left-4 z-10 max-w-xs rounded-lg border border-amber-200 bg-amber-50 px-4 py-2 shadow-lg">
          <span className="text-sm text-amber-700">
            Market data unavailable. Showing boundaries only.
          </span>
        </div>
      )}

      {/* LSOA Detail Panel - shown when an LSOA is selected */}
      {selectedLsoaCode && (
        <LsoaDetail lsoaCode={selectedLsoaCode} onClose={clearSelection} />
      )}

      {/* How it works button */}
      <div className="absolute left-4 top-4 z-10">
        <InfoButton onClick={() => setIsMethodologyOpen(true)} />
      </div>

      {/* Methodology modal */}
      <MethodologyModal
        isOpen={isMethodologyOpen}
        onClose={() => setIsMethodologyOpen(false)}
      />
    </div>
  );
}
