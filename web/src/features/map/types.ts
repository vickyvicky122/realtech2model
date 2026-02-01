/**
 * Map feature-specific types
 */

import type { ViewState } from '../../types/geo';

/** Map configuration options */
export interface MapConfig {
  initialViewState: ViewState;
  minZoom: number;
  maxZoom: number;
  mapStyle: string;
}

/** Map interaction events */
export interface MapMoveEvent {
  viewState: ViewState;
  originalEvent?: MouseEvent | TouchEvent | WheelEvent;
}

/** Map load event */
export interface MapLoadEvent {
  target: mapboxgl.Map;
}

/** Props for MapContainer component */
export interface MapContainerProps {
  className?: string;
  onLoad?: (event: MapLoadEvent) => void;
}

/** LSOA Layer configuration */
export interface LsoaLayerConfig {
  sourceId: string;
  sourceLayer: string;
  tilesetUrl: string;
}

/** LSOA feature properties from tileset */
export interface LsoaFeatureProperties {
  lsoa_code: string;
  lsoa_name?: string;
}

/** Props for LsoaLayer component */
export interface LsoaLayerProps {
  /** Custom tileset URL override */
  tilesetUrl?: string;
  /** Whether to show the layer */
  visible?: boolean;
  /** Callback when an LSOA is hovered */
  onHover?: (lsoaCode: string | null) => void;
  /** Callback when an LSOA is clicked */
  onClick?: (lsoaCode: string) => void;
}

/** Hover state for map features */
export interface HoverState {
  featureId: string | number | null;
  lsoaCode: string | null;
}

/** Investment signal types */
export type InvestmentSignal = 'STRONG_BUY' | 'BUY' | 'HOLD' | 'AVOID' | 'SELL' | 'FILTERED';

/** Market heat data for a single LSOA */
export interface MarketHeatData {
  /** LSOA code identifier */
  lsoa_code: string;
  /** Market heat value: -100 (opportunity) to +100 (hot) */
  market_heat: number;
  /** Predicted property price in GBP */
  predicted_price: number;
  /** Investment signal */
  signal: InvestmentSignal;
}

/** GeoJSON Feature for LSOA heat data */
export interface LsoaHeatFeature {
  type: 'Feature';
  properties: MarketHeatData;
  geometry: null; // Geometry is in tileset, only properties needed here
}

/** API response from /map/tiles endpoint */
export interface MarketHeatResponse {
  type: 'FeatureCollection';
  features: LsoaHeatFeature[];
}

/** Heat data indexed by LSOA code for fast lookup */
export type HeatDataMap = Map<string, MarketHeatData>;

/** Heat color configuration */
export interface HeatColorConfig {
  /** Color for low/negative growth (opportunity) */
  low: string;
  /** Color for neutral growth */
  neutral: string;
  /** Color for high growth (hot) */
  high: string;
  /** Color when no data available */
  noData: string;
}
