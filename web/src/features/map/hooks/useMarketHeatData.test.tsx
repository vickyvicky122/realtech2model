import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import {
  useMarketHeatData,
  useHeatDataMap,
  createHeatDataMap,
  MARKET_HEAT_QUERY_KEY,
} from './useMarketHeatData';
import type { MarketHeatResponse } from '../types';

// Mock the api module
vi.mock('../../../services/api', () => ({
  api: {
    getMapTiles: vi.fn(),
  },
}));

// Import the mocked api
import { api } from '../../../services/api';

const mockHeatResponse: MarketHeatResponse = {
  type: 'FeatureCollection',
  features: [
    {
      type: 'Feature',
      properties: {
        lsoa_code: 'E01000001',
        market_heat: 25.5,
        predicted_price: 450000,
        signal: 'HOLD',
      },
      geometry: null,
    },
    {
      type: 'Feature',
      properties: {
        lsoa_code: 'E01000002',
        market_heat: -15.2,
        predicted_price: 380000,
        signal: 'BUY',
      },
      geometry: null,
    },
    {
      type: 'Feature',
      properties: {
        lsoa_code: 'E01000003',
        market_heat: 85.0,
        predicted_price: 650000,
        signal: 'AVOID',
      },
      geometry: null,
    },
  ],
};

describe('createHeatDataMap', () => {
  it('converts MarketHeatResponse to Map correctly', () => {
    const map = createHeatDataMap(mockHeatResponse);

    expect(map.size).toBe(3);
    expect(map.get('E01000001')).toEqual({
      lsoa_code: 'E01000001',
      market_heat: 25.5,
      predicted_price: 450000,
      signal: 'HOLD',
    });
  });

  it('handles empty response', () => {
    const emptyResponse: MarketHeatResponse = {
      type: 'FeatureCollection',
      features: [],
    };

    const map = createHeatDataMap(emptyResponse);

    expect(map.size).toBe(0);
  });

  it('skips features without lsoa_code', () => {
    const responseWithMissingCode: MarketHeatResponse = {
      type: 'FeatureCollection',
      features: [
        {
          type: 'Feature',
          properties: {
            lsoa_code: 'E01000001',
            market_heat: 25.5,
            predicted_price: 450000,
            signal: 'HOLD',
          },
          geometry: null,
        },
        {
          type: 'Feature',
          properties: {
            lsoa_code: '',
            market_heat: 0,
            predicted_price: 0,
            signal: 'FILTERED',
          },
          geometry: null,
        },
      ],
    };

    const map = createHeatDataMap(responseWithMissingCode);

    // Only the first feature should be in the map (empty string is falsy)
    expect(map.size).toBe(1);
    expect(map.has('E01000001')).toBe(true);
  });
});

describe('useMarketHeatData', () => {
  let queryClient: QueryClient;

  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
        },
      },
    });
    vi.clearAllMocks();
  });

  afterEach(() => {
    queryClient.clear();
  });

  it('has correct query key', () => {
    expect(MARKET_HEAT_QUERY_KEY).toEqual(['market-heat']);
  });

  it('fetches heat data successfully', async () => {
    vi.mocked(api.getMapTiles).mockResolvedValue(mockHeatResponse);

    const { result } = renderHook(() => useMarketHeatData(), { wrapper });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toEqual(mockHeatResponse);
    expect(api.getMapTiles).toHaveBeenCalledTimes(1);
  });

  it('handles fetch error', async () => {
    const error = new Error('Network error');
    vi.mocked(api.getMapTiles).mockRejectedValue(error);

    const { result } = renderHook(() => useMarketHeatData(), { wrapper });

    // Wait for the query to settle (either success or error)
    await waitFor(() => {
      expect(result.current.isFetching).toBe(false);
    }, { timeout: 5000 });

    // Verify error state
    expect(result.current.isError).toBe(true);
    expect(result.current.error).toEqual(error);
  });

  it('returns loading state initially', () => {
    vi.mocked(api.getMapTiles).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    );

    const { result } = renderHook(() => useMarketHeatData(), { wrapper });

    expect(result.current.isLoading).toBe(true);
    expect(result.current.data).toBeUndefined();
  });
});

describe('useHeatDataMap', () => {
  let queryClient: QueryClient;

  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
        },
      },
    });
    vi.clearAllMocks();
  });

  afterEach(() => {
    queryClient.clear();
  });

  it('returns heatDataMap when data is available', async () => {
    vi.mocked(api.getMapTiles).mockResolvedValue(mockHeatResponse);

    const { result } = renderHook(() => useHeatDataMap(), { wrapper });

    await waitFor(() => {
      expect(result.current.heatDataMap).toBeDefined();
    });

    expect(result.current.heatDataMap?.size).toBe(3);
    expect(result.current.heatDataMap?.get('E01000002')?.market_heat).toBe(-15.2);
  });

  it('returns undefined heatDataMap when loading', () => {
    vi.mocked(api.getMapTiles).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    );

    const { result } = renderHook(() => useHeatDataMap(), { wrapper });

    expect(result.current.isLoading).toBe(true);
    expect(result.current.heatDataMap).toBeUndefined();
  });

  it('provides refetch function', async () => {
    vi.mocked(api.getMapTiles).mockResolvedValue(mockHeatResponse);

    const { result } = renderHook(() => useHeatDataMap(), { wrapper });

    await waitFor(() => {
      expect(result.current.heatDataMap).toBeDefined();
    });

    expect(typeof result.current.refetch).toBe('function');
  });

  it('exposes error state', async () => {
    const error = new Error('API unavailable');
    vi.mocked(api.getMapTiles).mockRejectedValue(error);

    const { result } = renderHook(() => useHeatDataMap(), { wrapper });

    // Wait for the query to settle
    await waitFor(() => {
      expect(result.current.isLoading).toBe(false);
    }, { timeout: 5000 });

    // Verify error state
    expect(result.current.isError).toBe(true);
    expect(result.current.error).toEqual(error);
    expect(result.current.heatDataMap).toBeUndefined();
  });
});
