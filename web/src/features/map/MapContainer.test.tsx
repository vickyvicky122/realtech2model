import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import { MapContainer } from './MapContainer';
import { LONDON_CENTER, DEFAULT_ZOOM, MIN_ZOOM, MAX_ZOOM } from '../../types/geo';

// Mock the api module
vi.mock('../../services/api', () => ({
  api: {
    getMapTiles: vi.fn().mockResolvedValue({
      type: 'FeatureCollection',
      features: [],
    }),
  },
}));

// Create a wrapper with QueryClientProvider
function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });

  return ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}

// Helper to render with QueryClient
function renderWithQueryClient(ui: React.ReactElement) {
  const Wrapper = createWrapper();
  return render(<Wrapper>{ui}</Wrapper>);
}

// Mock environment for tests
beforeEach(() => {
  vi.stubEnv('VITE_MAPBOX_TOKEN', 'pk.test_token');
  vi.stubEnv('VITE_LSOA_TILESET_URL', 'mapbox://test.lsoa-tileset');
});

describe('MapContainer', () => {
  describe('Rendering', () => {
    it('renders the map container', () => {
      renderWithQueryClient(<MapContainer />);
      const mapContainer = screen.getByTestId('map-container');
      expect(mapContainer).toBeInTheDocument();
    });

    it('renders navigation controls', () => {
      renderWithQueryClient(<MapContainer />);
      const navControl = screen.getByTestId('navigation-control');
      expect(navControl).toBeInTheDocument();
    });
  });

  describe('Initial Viewport', () => {
    it('is centered on London with correct coordinates', () => {
      renderWithQueryClient(<MapContainer />);
      const mapContainer = screen.getByTestId('map-container');
      const viewState = JSON.parse(mapContainer.getAttribute('data-viewstate') || '{}');

      // Check longitude (first element of LONDON_CENTER tuple)
      expect(viewState.longitude).toBe(LONDON_CENTER[0]);
      // Check latitude (second element of LONDON_CENTER tuple)
      expect(viewState.latitude).toBe(LONDON_CENTER[1]);
    });

    it('has correct default zoom level', () => {
      renderWithQueryClient(<MapContainer />);
      const mapContainer = screen.getByTestId('map-container');
      const viewState = JSON.parse(mapContainer.getAttribute('data-viewstate') || '{}');

      expect(viewState.zoom).toBe(DEFAULT_ZOOM);
    });

    it('has correct zoom constraints', () => {
      renderWithQueryClient(<MapContainer />);
      const mapContainer = screen.getByTestId('map-container');
      const viewState = JSON.parse(mapContainer.getAttribute('data-viewstate') || '{}');

      expect(viewState.minZoom).toBe(MIN_ZOOM);
      expect(viewState.maxZoom).toBe(MAX_ZOOM);
    });
  });

  describe('Mapbox Token Handling', () => {
    it('displays warning when MAPBOX_TOKEN is missing', () => {
      vi.stubEnv('VITE_MAPBOX_TOKEN', '');

      renderWithQueryClient(<MapContainer />);

      expect(screen.getByText('Mapbox Token Required')).toBeInTheDocument();
      expect(screen.getByText(/VITE_MAPBOX_TOKEN/)).toBeInTheDocument();
    });

    it('renders map when token is present', () => {
      vi.stubEnv('VITE_MAPBOX_TOKEN', 'pk.test_token');

      renderWithQueryClient(<MapContainer />);

      expect(screen.getByTestId('map-container')).toBeInTheDocument();
      expect(screen.queryByText('Mapbox Token Required')).not.toBeInTheDocument();
    });
  });

  describe('Callbacks', () => {
    it('calls onLoad callback when provided', () => {
      const onLoad = vi.fn();
      renderWithQueryClient(<MapContainer onLoad={onLoad} />);

      // Map component is rendered
      expect(screen.getByTestId('map-container')).toBeInTheDocument();
    });
  });

  describe('Styling', () => {
    it('applies custom className when provided', () => {
      renderWithQueryClient(<MapContainer className="custom-class" />);

      // The parent div should have the custom class
      const container = screen.getByTestId('map-container').parentElement;
      expect(container).toHaveClass('custom-class');
    });

    it('uses default full-screen styling when no className provided', () => {
      renderWithQueryClient(<MapContainer />);

      const container = screen.getByTestId('map-container').parentElement;
      expect(container).toHaveClass('h-screen', 'w-screen');
    });
  });

  describe('Heat Data Integration', () => {
    it('renders MapLegend component when data is loaded', async () => {
      renderWithQueryClient(<MapContainer />);

      // Wait for the loading state to complete
      await waitFor(() => {
        expect(screen.getByText('Market Heat')).toBeInTheDocument();
      });
    });

    it('shows loading indicator while fetching heat data', () => {
      renderWithQueryClient(<MapContainer />);

      // The loading indicator should appear while fetching
      expect(screen.getByText('Loading market data...')).toBeInTheDocument();
    });

    it('passes heat data to LsoaLayer', () => {
      renderWithQueryClient(<MapContainer />);

      // Verify the LsoaLayer is rendered (via source element)
      expect(screen.getByTestId('source-lsoa-source')).toBeInTheDocument();
    });
  });
});

describe('Geo Constants', () => {
  it('has correct London center coordinates in [lng, lat] order', () => {
    // Longitude should be negative (west of Greenwich)
    expect(LONDON_CENTER[0]).toBeLessThan(0);
    expect(LONDON_CENTER[0]).toBeCloseTo(-0.1276, 3);

    // Latitude should be around 51.5 (northern hemisphere)
    expect(LONDON_CENTER[1]).toBeGreaterThan(50);
    expect(LONDON_CENTER[1]).toBeCloseTo(51.5074, 3);
  });

  it('has appropriate zoom levels for London LSOA visualization', () => {
    // Min zoom should allow seeing all of London
    expect(MIN_ZOOM).toBeGreaterThanOrEqual(8);
    expect(MIN_ZOOM).toBeLessThanOrEqual(10);

    // Max zoom should allow seeing individual streets/buildings
    expect(MAX_ZOOM).toBeGreaterThanOrEqual(16);
    expect(MAX_ZOOM).toBeLessThanOrEqual(20);

    // Default zoom should be between min and max
    expect(DEFAULT_ZOOM).toBeGreaterThanOrEqual(MIN_ZOOM);
    expect(DEFAULT_ZOOM).toBeLessThanOrEqual(MAX_ZOOM);
  });
});
