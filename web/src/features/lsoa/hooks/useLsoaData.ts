/**
 * React Query hook for fetching LSOA summary data
 * Provides cached access to LSOA details for the detail panel
 */

import { useQuery } from '@tanstack/react-query';
import { api } from '../../../services/api';
import type { LsoaSummaryResponse } from '../types';

/** Query key generator for LSOA data */
export const LSOA_QUERY_KEY = (code: string) => ['lsoa', code] as const;

/** Cache configuration */
const STALE_TIME = 1000 * 60 * 60; // 1 hour (data changes quarterly)
const GC_TIME = 1000 * 60 * 60 * 24; // 24 hours cache retention

/**
 * Hook to fetch LSOA summary data
 *
 * @param lsoaCode - LSOA code to fetch, or null to disable query
 * @returns Query result with LSOA data, loading, and error states
 *
 * @example
 * ```tsx
 * const { data, isLoading, isError } = useLsoaData('E01000001');
 * if (isLoading) return <Skeleton />;
 * if (isError) return <Error />;
 * return <Detail data={data} />;
 * ```
 */
export function useLsoaData(lsoaCode: string | null) {
  return useQuery<LsoaSummaryResponse>({
    queryKey: LSOA_QUERY_KEY(lsoaCode ?? ''),
    queryFn: () => api.getLsoaSummary(lsoaCode!),
    enabled: !!lsoaCode, // Only fetch when code is provided
    staleTime: STALE_TIME,
    gcTime: GC_TIME,
    retry: false, // Don't retry 404s - LSOA either exists or doesn't
  });
}

/** Export query key for testing and cache invalidation */
export { STALE_TIME, GC_TIME };
