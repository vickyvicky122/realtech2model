/**
 * useLsoaData hook tests
 */

import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import type { ReactNode } from 'react';
import { useLsoaData, LSOA_QUERY_KEY, STALE_TIME, GC_TIME } from './useLsoaData';
import { api } from '../../../services/api';
import type { LsoaSummaryResponse } from '../types';

// Mock the api module
vi.mock('../../../services/api', () => ({
  api: {
    getLsoaSummary: vi.fn(),
  },
}));

const mockApi = api as { getLsoaSummary: ReturnType<typeof vi.fn> };

// Mock LSOA data
const mockLsoaData: LsoaSummaryResponse = {
  lsoa_code: 'E01000001',
  predicted_price: 450000,
  confidence_interval: [420000, 480000],
  confidence: 0.82,
  compartment: 'I',
  transition_prob: 0.15,
  yield_pct: 4.2,
  anomaly_score: -3.5,
  signal: 'BUY',
  signal_reason: 'Undervalued with growth potential',
};

// Query client wrapper for tests
function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });

  return function Wrapper({ children }: { children: ReactNode }) {
    return (
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    );
  };
}

describe('useLsoaData', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.resetAllMocks();
  });

  describe('query behavior', () => {
    it('fetches data when lsoaCode is provided', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      const { result } = renderHook(() => useLsoaData('E01000001'), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(true);

      await waitFor(() => {
        expect(result.current.isLoading).toBe(false);
      });

      expect(result.current.data).toEqual(mockLsoaData);
      expect(mockApi.getLsoaSummary).toHaveBeenCalledWith('E01000001');
    });

    it('does not fetch when lsoaCode is null', () => {
      const { result } = renderHook(() => useLsoaData(null), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(false);
      expect(result.current.data).toBeUndefined();
      expect(mockApi.getLsoaSummary).not.toHaveBeenCalled();
    });

    it('does not fetch when lsoaCode is empty string', () => {
      const { result } = renderHook(() => useLsoaData(''), {
        wrapper: createWrapper(),
      });

      // Empty string is falsy, so query should be disabled
      expect(mockApi.getLsoaSummary).not.toHaveBeenCalled();
    });
  });

  describe('error handling', () => {
    it('sets isError when fetch fails', async () => {
      mockApi.getLsoaSummary.mockRejectedValue(new Error('Network error'));

      const { result } = renderHook(() => useLsoaData('E01000001'), {
        wrapper: createWrapper(),
      });

      // Hook has retry:2 with exponential backoff, needs ~4s to complete retries
      await waitFor(
        () => {
          expect(result.current.isError).toBe(true);
        },
        { timeout: 5000 }
      );

      expect(result.current.error).toBeDefined();
    });
  });

  describe('loading states', () => {
    it('shows loading state while fetching', async () => {
      mockApi.getLsoaSummary.mockImplementation(
        () => new Promise((resolve) => setTimeout(() => resolve(mockLsoaData), 100))
      );

      const { result } = renderHook(() => useLsoaData('E01000001'), {
        wrapper: createWrapper(),
      });

      expect(result.current.isLoading).toBe(true);
      expect(result.current.isFetching).toBe(true);

      await waitFor(() => {
        expect(result.current.isLoading).toBe(false);
      });
    });
  });

  describe('query key', () => {
    it('LSOA_QUERY_KEY generates correct key', () => {
      expect(LSOA_QUERY_KEY('E01000001')).toEqual(['lsoa', 'E01000001']);
    });

    it('different LSOA codes produce different keys', () => {
      const key1 = LSOA_QUERY_KEY('E01000001');
      const key2 = LSOA_QUERY_KEY('E01000002');

      expect(key1).not.toEqual(key2);
    });
  });

  describe('cache configuration', () => {
    it('exports STALE_TIME as 1 hour', () => {
      expect(STALE_TIME).toBe(1000 * 60 * 60); // 1 hour in ms
    });

    it('exports GC_TIME as 24 hours', () => {
      expect(GC_TIME).toBe(1000 * 60 * 60 * 24); // 24 hours in ms
    });
  });

  describe('refetching', () => {
    it('refetches when lsoaCode changes', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      const { result, rerender } = renderHook(
        ({ code }) => useLsoaData(code),
        {
          wrapper: createWrapper(),
          initialProps: { code: 'E01000001' as string | null },
        }
      );

      await waitFor(() => {
        expect(result.current.isLoading).toBe(false);
      });

      expect(mockApi.getLsoaSummary).toHaveBeenCalledTimes(1);

      // Change LSOA code
      const differentData = { ...mockLsoaData, lsoa_code: 'E01000002' };
      mockApi.getLsoaSummary.mockResolvedValue(differentData);

      rerender({ code: 'E01000002' });

      await waitFor(() => {
        expect(result.current.data?.lsoa_code).toBe('E01000002');
      });

      expect(mockApi.getLsoaSummary).toHaveBeenCalledTimes(2);
      expect(mockApi.getLsoaSummary).toHaveBeenLastCalledWith('E01000002');
    });

    it('stops fetching when lsoaCode becomes null', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      const { result, rerender } = renderHook(
        ({ code }) => useLsoaData(code),
        {
          wrapper: createWrapper(),
          initialProps: { code: 'E01000001' as string | null },
        }
      );

      await waitFor(() => {
        expect(result.current.isLoading).toBe(false);
      });

      // Change to null
      rerender({ code: null });

      expect(result.current.isFetching).toBe(false);
    });
  });
});
