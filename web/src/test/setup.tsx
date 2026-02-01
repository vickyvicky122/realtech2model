/* eslint-disable react-refresh/only-export-components */
import '@testing-library/jest-dom';
import { vi } from 'vitest';
import type { ReactNode } from 'react';

// Mock mapbox-gl as it requires WebGL
vi.mock('mapbox-gl', () => ({
  default: {
    Map: vi.fn(() => ({
      on: vi.fn(),
      off: vi.fn(),
      remove: vi.fn(),
      getCanvas: vi.fn(() => ({
        style: {},
      })),
      getContainer: vi.fn(() => document.createElement('div')),
      resize: vi.fn(),
      setCenter: vi.fn(),
      setZoom: vi.fn(),
      flyTo: vi.fn(),
      addControl: vi.fn(),
      removeControl: vi.fn(),
      setFeatureState: vi.fn(),
      getFeatureState: vi.fn(),
    })),
    NavigationControl: vi.fn(),
    Marker: vi.fn(() => ({
      setLngLat: vi.fn().mockReturnThis(),
      addTo: vi.fn().mockReturnThis(),
      remove: vi.fn(),
    })),
  },
  Map: vi.fn(),
  NavigationControl: vi.fn(),
}));

// Mock mapbox-gl CSS import
vi.mock('mapbox-gl/dist/mapbox-gl.css', () => ({}));

// Create mock components for react-map-gl
interface MockMapProps {
  children?: ReactNode;
  [key: string]: unknown;
}

interface MockSourceProps {
  id: string;
  type: string;
  url?: string;
  children?: ReactNode;
}

interface MockLayerProps {
  id: string;
  type: string;
  'source-layer'?: string;
  paint?: Record<string, unknown>;
  onMouseEnter?: () => void;
  onMouseLeave?: () => void;
  onClick?: () => void;
}

function MockMap({ children, ...props }: MockMapProps) {
  return (
    <div data-testid="map-container" data-viewstate={JSON.stringify(props)}>
      {children}
    </div>
  );
}

function MockNavigationControl() {
  return <div data-testid="navigation-control" />;
}

function MockSource({ id, type, url, children }: MockSourceProps) {
  return (
    <div data-testid={`source-${id}`} data-type={type} data-url={url}>
      {children}
    </div>
  );
}

function MockLayer({ id, type, 'source-layer': sourceLayer }: MockLayerProps) {
  return (
    <div
      data-testid={`layer-${id}`}
      data-type={type}
      data-source-layer={sourceLayer}
    />
  );
}

// Mock useMap hook
const mockMapInstance = {
  setFeatureState: vi.fn(),
  getFeatureState: vi.fn(),
  getCanvas: vi.fn(() => ({ style: {} })),
};

function MockUseMap() {
  return { current: mockMapInstance };
}

// Mock react-map-gl/mapbox subpath export
vi.mock('react-map-gl/mapbox', async () => {
  return {
    default: MockMap,
    Map: MockMap,
    NavigationControl: MockNavigationControl,
    Source: MockSource,
    Layer: MockLayer,
    useMap: MockUseMap,
  };
});

// Mock environment variables
vi.stubEnv('VITE_MAPBOX_TOKEN', 'pk.test_token');

// Export mock map instance for test assertions
export { mockMapInstance };
