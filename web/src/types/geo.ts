/**
 * Geographic types following GeoJSON convention [longitude, latitude]
 */

/** Coordinate tuple in GeoJSON order: [longitude, latitude] */
export type LngLat = [longitude: number, latitude: number];

/** Bounding box in GeoJSON order: [minLng, minLat, maxLng, maxLat] */
export type BBox = [minLng: number, minLat: number, maxLng: number, maxLat: number];

/** Viewport state for map display */
export interface ViewState {
  longitude: number;
  latitude: number;
  zoom: number;
  bearing?: number;
  pitch?: number;
  padding?: {
    top: number;
    bottom: number;
    left: number;
    right: number;
  };
}

/** London-specific constants */
export const LONDON_CENTER: LngLat = [-0.1276, 51.5074];
export const LONDON_BOUNDS: BBox = [-0.51, 51.28, 0.33, 51.69];
export const DEFAULT_ZOOM = 10;
export const MIN_ZOOM = 9;
export const MAX_ZOOM = 18;
