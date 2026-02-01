/**
 * React Query hook for fetching market heat data
 * Provides LSOA market heat values for map coloring
 */

import { useQuery } from '@tanstack/react-query';
import { api } from '../../../services/api';
import type { MarketHeatResponse, HeatDataMap, MarketHeatData } from '../types';

/** Query key for market heat data */
export const MARKET_HEAT_QUERY_KEY = ['market-heat'] as const;

/** Cache configuration for quarterly data */
const STALE_TIME = 1000 * 60 * 60 * 24; // 24 hours
const GC_TIME = 1000 * 60 * 60 * 24 * 7; // 7 days

/**
 * Convert MarketHeatResponse to a Map for fast lookup by LSOA code
 */
export function createHeatDataMap(response: MarketHeatResponse): HeatDataMap {
  const map = new Map<string, MarketHeatData>();

  for (const feature of response.features) {
    if (feature.properties?.lsoa_code) {
      map.set(feature.properties.lsoa_code, feature.properties);
    }
  }

  return map;
}

/**
 * Hook to fetch and cache market heat data
 *
 * @returns React Query result with heat data, loading state, and error
 */
export function useMarketHeatData() {
  return useQuery({
    queryKey: MARKET_HEAT_QUERY_KEY,
    queryFn: api.getMapTiles,
    staleTime: STALE_TIME,
    gcTime: GC_TIME,
    // Don't refetch on window focus for quarterly data
    refetchOnWindowFocus: false,
    // Retry once on failure
    retry: 1,
  });
}

/**
 * Hook to get heat data as a Map for efficient lookup
 *
 * @returns Heat data map, loading state, and error
 */
export function useHeatDataMap() {
  const query = useMarketHeatData();

  const heatDataMap: HeatDataMap | undefined = query.data
    ? createHeatDataMap(query.data)
    : undefined;

  return {
    heatDataMap,
    isLoading: query.isLoading,
    isError: query.isError,
    error: query.error,
    refetch: query.refetch,
  };
}
