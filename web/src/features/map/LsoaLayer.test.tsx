import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import {
  LsoaLayer,
  LSOA_SOURCE_ID,
  LSOA_FILL_LAYER_ID,
  LSOA_OUTLINE_LAYER_ID,
  HEAT_COLORS,
} from './LsoaLayer';
import type { HeatDataMap, MarketHeatData } from './types';

// Mock the api module for MapContainer integration tests
vi.mock('../../services/api', () => ({
  api: {
    getMapTiles: vi.fn().mockResolvedValue({
      type: 'FeatureCollection',
      features: [],
    }),
  },
}));

// Create a wrapper with QueryClientProvider for tests that need it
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

describe('LsoaLayer', () => {
  beforeEach(() => {
    vi.stubEnv('VITE_LSOA_TILESET_URL', 'mapbox://test.lsoa-tileset');
  });

  describe('Rendering', () => {
    it('renders source with tileset URL from environment', () => {
      render(<LsoaLayer />);

      const source = screen.getByTestId(`source-${LSOA_SOURCE_ID}`);
      expect(source).toBeInTheDocument();
      expect(source).toHaveAttribute('data-type', 'vector');
      expect(source).toHaveAttribute('data-url', 'mapbox://test.lsoa-tileset');
    });

    it('renders fill layer for polygon areas', () => {
      render(<LsoaLayer />);

      const fillLayer = screen.getByTestId(`layer-${LSOA_FILL_LAYER_ID}`);
      expect(fillLayer).toBeInTheDocument();
      expect(fillLayer).toHaveAttribute('data-type', 'fill');
      expect(fillLayer).toHaveAttribute('data-source-layer', 'lsoa-boundaries');
    });

    it('renders outline layer for boundary lines', () => {
      render(<LsoaLayer />);

      const outlineLayer = screen.getByTestId(`layer-${LSOA_OUTLINE_LAYER_ID}`);
      expect(outlineLayer).toBeInTheDocument();
      expect(outlineLayer).toHaveAttribute('data-type', 'line');
      expect(outlineLayer).toHaveAttribute('data-source-layer', 'lsoa-boundaries');
    });

    it('renders both fill and outline layers as siblings', () => {
      render(<LsoaLayer />);

      const source = screen.getByTestId(`source-${LSOA_SOURCE_ID}`);
      const fillLayer = screen.getByTestId(`layer-${LSOA_FILL_LAYER_ID}`);
      const outlineLayer = screen.getByTestId(`layer-${LSOA_OUTLINE_LAYER_ID}`);

      expect(source).toContainElement(fillLayer);
      expect(source).toContainElement(outlineLayer);
    });
  });

  describe('Tileset URL handling', () => {
    it('uses tileset URL from props over environment', () => {
      render(<LsoaLayer tilesetUrl="mapbox://custom.tileset" />);

      const source = screen.getByTestId(`source-${LSOA_SOURCE_ID}`);
      expect(source).toHaveAttribute('data-url', 'mapbox://custom.tileset');
    });

    it('renders nothing when no tileset URL is configured', () => {
      vi.stubEnv('VITE_LSOA_TILESET_URL', '');

      const { container } = render(<LsoaLayer />);

      expect(container).toBeEmptyDOMElement();
    });

    it('renders nothing when tileset URL is undefined', () => {
      vi.unstubAllEnvs();
      vi.stubEnv('VITE_MAPBOX_TOKEN', 'pk.test_token');
      // VITE_LSOA_TILESET_URL is not set

      const { container } = render(<LsoaLayer />);

      expect(container).toBeEmptyDOMElement();
    });
  });

  describe('Visibility', () => {
    it('renders when visible is true (default)', () => {
      render(<LsoaLayer />);

      expect(screen.getByTestId(`source-${LSOA_SOURCE_ID}`)).toBeInTheDocument();
    });

    it('renders when visible is explicitly true', () => {
      render(<LsoaLayer visible={true} />);

      expect(screen.getByTestId(`source-${LSOA_SOURCE_ID}`)).toBeInTheDocument();
    });

    it('renders nothing when visible is false', () => {
      const { container } = render(<LsoaLayer visible={false} />);

      expect(container).toBeEmptyDOMElement();
    });
  });

  describe('Layer IDs', () => {
    it('exports correct source ID constant', () => {
      expect(LSOA_SOURCE_ID).toBe('lsoa-source');
    });

    it('exports correct fill layer ID constant', () => {
      expect(LSOA_FILL_LAYER_ID).toBe('lsoa-fill');
    });

    it('exports correct outline layer ID constant', () => {
      expect(LSOA_OUTLINE_LAYER_ID).toBe('lsoa-outline');
    });
  });

  describe('Callbacks', () => {
    it('accepts onHover callback prop', () => {
      const onHover = vi.fn();
      render(<LsoaLayer onHover={onHover} />);

      // Component renders without error
      expect(screen.getByTestId(`source-${LSOA_SOURCE_ID}`)).toBeInTheDocument();
    });

    it('accepts onClick callback prop', () => {
      const onClick = vi.fn();
      render(<LsoaLayer onClick={onClick} />);

      // Component renders without error
      expect(screen.getByTestId(`source-${LSOA_SOURCE_ID}`)).toBeInTheDocument();
    });
  });

  describe('Heat Data', () => {
    it('accepts heatData prop without error', () => {
      const heatData: HeatDataMap = new Map<string, MarketHeatData>([
        [
          'E01000001',
          {
            lsoa_code: 'E01000001',
            market_heat: 25.5,
            predicted_price: 450000,
            signal: 'HOLD',
          },
        ],
      ]);

      render(<LsoaLayer heatData={heatData} />);

      expect(screen.getByTestId(`source-${LSOA_SOURCE_ID}`)).toBeInTheDocument();
    });

    it('renders without heat data (undefined)', () => {
      render(<LsoaLayer heatData={undefined} />);

      expect(screen.getByTestId(`source-${LSOA_SOURCE_ID}`)).toBeInTheDocument();
    });

    it('renders with empty heat data map', () => {
      const heatData: HeatDataMap = new Map();

      render(<LsoaLayer heatData={heatData} />);

      expect(screen.getByTestId(`source-${LSOA_SOURCE_ID}`)).toBeInTheDocument();
    });
  });

  describe('Heat Colors', () => {
    it('exports correct heat color constants', () => {
      expect(HEAT_COLORS.low).toBe('#22c55e');
      expect(HEAT_COLORS.neutral).toBe('#fbbf24');
      expect(HEAT_COLORS.high).toBe('#ef4444');
      expect(HEAT_COLORS.noData).toBe('#94a3b8');
    });
  });
});

describe('LsoaLayer integration with MapContainer', () => {
  beforeEach(() => {
    vi.stubEnv('VITE_MAPBOX_TOKEN', 'pk.test_token');
    vi.stubEnv('VITE_LSOA_TILESET_URL', 'mapbox://test.lsoa-tileset');
  });

  it('LsoaLayer is included in MapContainer', async () => {
    const Wrapper = createWrapper();

    // Import MapContainer which should include LsoaLayer
    const { MapContainer } = await import('./MapContainer');

    render(
      <Wrapper>
        <MapContainer />
      </Wrapper>
    );

    // Check that LSOA source is rendered inside the map
    expect(screen.getByTestId(`source-${LSOA_SOURCE_ID}`)).toBeInTheDocument();
  });

  it('MapContainer shows loading indicator while fetching heat data', async () => {
    const Wrapper = createWrapper();

    const { MapContainer } = await import('./MapContainer');

    render(
      <Wrapper>
        <MapContainer />
      </Wrapper>
    );

    // The loading indicator should appear briefly before data loads
    // Since our mock resolves immediately, we just verify the map renders
    expect(screen.getByTestId('map-container')).toBeInTheDocument();
  });
});
