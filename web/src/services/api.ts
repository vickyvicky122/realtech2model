/**
 * API client for backend communication
 * Provides typed fetch wrappers for all API endpoints
 */

import type { MarketHeatResponse } from '../features/map/types';
import type { LsoaSummaryResponse } from '../features/lsoa/types';

/** Base URL for API requests */
const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

/** Custom error class for API errors */
export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public code?: string
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

/**
 * Fetch wrapper with error handling
 */
async function fetchWithError<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!response.ok) {
    let errorMessage = `API error: ${response.status}`;
    let errorCode: string | undefined;

    try {
      const errorBody = await response.json();
      errorMessage = errorBody.error ?? errorMessage;
      errorCode = errorBody.code;
    } catch {
      // Response body is not JSON, use default message
    }

    throw new ApiError(errorMessage, response.status, errorCode);
  }

  return response.json() as Promise<T>;
}

/**
 * API client with typed methods for each endpoint
 */
export const api = {
  /**
   * Fetch market heat data for all LSOAs
   * GET /map/tiles
   */
  getMapTiles: async (): Promise<MarketHeatResponse> => {
    return fetchWithError<MarketHeatResponse>(`${API_BASE_URL}/map/tiles`);
  },

  /**
   * Health check endpoint
   * GET /health
   */
  getHealth: async (): Promise<{ status: string; model_loaded: boolean }> => {
    return fetchWithError(`${API_BASE_URL}/health`);
  },

  /**
   * Fetch LSOA summary details
   * GET /lsoa/{code}
   */
  getLsoaSummary: async (lsoaCode: string): Promise<LsoaSummaryResponse> => {
    return fetchWithError<LsoaSummaryResponse>(
      `${API_BASE_URL}/lsoa/${encodeURIComponent(lsoaCode)}`
    );
  },
};

export { API_BASE_URL };
