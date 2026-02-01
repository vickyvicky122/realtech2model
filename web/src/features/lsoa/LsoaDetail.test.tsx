/**
 * LsoaDetail component tests
 */

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import type { ReactNode } from 'react';
import { LsoaDetail, LsoaDetailSkeleton, LsoaDetailError } from './LsoaDetail';
import { api } from '../../services/api';
import * as useLsoaDataModule from './hooks/useLsoaData';
import type { LsoaSummaryResponse } from './types';

// Mock the api module
vi.mock('../../services/api', () => ({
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

describe('LsoaDetail', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('loading state', () => {
    it('shows skeleton while loading', () => {
      mockApi.getLsoaSummary.mockImplementation(
        () => new Promise(() => {}) // Never resolves
      );

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      // Skeleton has animate-pulse class
      const skeleton = document.querySelector('.animate-pulse');
      expect(skeleton).toBeInTheDocument();
    });
  });

  describe('error state', () => {
    it('shows error panel when fetch fails', async () => {
      // Mock useLsoaData to return error state directly (bypassing retry logic)
      vi.spyOn(useLsoaDataModule, 'useLsoaData').mockReturnValue({
        data: undefined,
        isLoading: false,
        isError: true,
        error: new Error('Network error'),
        isFetching: false,
        isSuccess: false,
        isPending: false,
        isLoadingError: true,
        isRefetchError: false,
        status: 'error',
        fetchStatus: 'idle',
        dataUpdatedAt: 0,
        errorUpdatedAt: Date.now(),
        failureCount: 1,
        failureReason: new Error('Network error'),
        errorUpdateCount: 1,
        isStale: true,
        isPlaceholderData: false,
        isFetched: true,
        isFetchedAfterMount: true,
        isRefetching: false,
        refetch: vi.fn(),
        promise: Promise.resolve({} as LsoaSummaryResponse),
      });

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      expect(screen.getByText('Error')).toBeInTheDocument();
      expect(screen.getByText(/Failed to load LSOA data/)).toBeInTheDocument();

      // Restore the mock
      vi.restoreAllMocks();
    });

    it('calls onClose when error close button is clicked', async () => {
      // Mock useLsoaData to return error state directly
      vi.spyOn(useLsoaDataModule, 'useLsoaData').mockReturnValue({
        data: undefined,
        isLoading: false,
        isError: true,
        error: new Error('Network error'),
        isFetching: false,
        isSuccess: false,
        isPending: false,
        isLoadingError: true,
        isRefetchError: false,
        status: 'error',
        fetchStatus: 'idle',
        dataUpdatedAt: 0,
        errorUpdatedAt: Date.now(),
        failureCount: 1,
        failureReason: new Error('Network error'),
        errorUpdateCount: 1,
        isStale: true,
        isPlaceholderData: false,
        isFetched: true,
        isFetchedAfterMount: true,
        isRefetching: false,
        refetch: vi.fn(),
        promise: Promise.resolve({} as LsoaSummaryResponse),
      });

      const onClose = vi.fn();
      render(<LsoaDetail lsoaCode="E01000001" onClose={onClose} />, {
        wrapper: createWrapper(),
      });

      fireEvent.click(screen.getByText('Close'));
      expect(onClose).toHaveBeenCalled();

      // Restore the mock
      vi.restoreAllMocks();
    });
  });

  describe('success state', () => {
    it('displays LSOA code in header', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('E01000001')).toBeInTheDocument();
      });
    });

    it('displays predicted price formatted as currency', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Predicted Price')).toBeInTheDocument();
        expect(screen.getByText('£450,000')).toBeInTheDocument();
      });
    });

    it('displays confidence interval', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Confidence Interval')).toBeInTheDocument();
        expect(screen.getByText('£420,000 - £480,000')).toBeInTheDocument();
      });
    });

    it('displays confidence bar', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('82%')).toBeInTheDocument();
        expect(screen.getByRole('progressbar')).toBeInTheDocument();
      });
    });

    it('displays compartment indicator', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Compartment')).toBeInTheDocument();
        expect(screen.getByText('I')).toBeInTheDocument();
      });
    });

    it('displays transition probability', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Transition Prob')).toBeInTheDocument();
        expect(screen.getByText('15.0%')).toBeInTheDocument();
      });
    });

    it('displays yield percentage', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Yield')).toBeInTheDocument();
        expect(screen.getByText('4.2%')).toBeInTheDocument();
      });
    });

    it('displays anomaly score', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Anomaly Score')).toBeInTheDocument();
        expect(screen.getByText('-3.5%')).toBeInTheDocument();
      });
    });

    it('displays positive anomaly score with plus sign', async () => {
      mockApi.getLsoaSummary.mockResolvedValue({
        ...mockLsoaData,
        anomaly_score: 5.2,
      });

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('+5.2%')).toBeInTheDocument();
      });
    });

    it('displays investment signal badge', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Buy')).toBeInTheDocument();
      });
    });

    it('displays signal reason', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('Undervalued with growth potential')).toBeInTheDocument();
      });
    });

    it('calls onClose when close button is clicked', async () => {
      mockApi.getLsoaSummary.mockResolvedValue(mockLsoaData);
      const onClose = vi.fn();

      render(<LsoaDetail lsoaCode="E01000001" onClose={onClose} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('E01000001')).toBeInTheDocument();
      });

      const closeButton = screen.getByLabelText('Close panel');
      fireEvent.click(closeButton);

      expect(onClose).toHaveBeenCalled();
    });
  });

  describe('low confidence warning (AC5)', () => {
    it('shows warning when confidence is below 0.5', async () => {
      mockApi.getLsoaSummary.mockResolvedValue({
        ...mockLsoaData,
        confidence: 0.35,
      });

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByRole('alert')).toBeInTheDocument();
        expect(screen.getByText(/Limited transaction data/)).toBeInTheDocument();
      });
    });

    it('does not show warning when confidence is 0.5 or above', async () => {
      mockApi.getLsoaSummary.mockResolvedValue({
        ...mockLsoaData,
        confidence: 0.5,
      });

      render(<LsoaDetail lsoaCode="E01000001" onClose={vi.fn()} />, {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(screen.getByText('50%')).toBeInTheDocument();
      });

      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    });
  });
});

describe('LsoaDetailSkeleton', () => {
  it('renders skeleton structure', () => {
    render(<LsoaDetailSkeleton />);

    const skeleton = document.querySelector('.animate-pulse');
    expect(skeleton).toBeInTheDocument();
  });

  it('has multiple loading placeholders', () => {
    const { container } = render(<LsoaDetailSkeleton />);

    const placeholders = container.querySelectorAll('.bg-gray-200');
    expect(placeholders.length).toBeGreaterThan(3);
  });
});

describe('LsoaDetailError', () => {
  it('displays error message', () => {
    render(<LsoaDetailError onClose={vi.fn()} />);

    expect(screen.getByText('Error')).toBeInTheDocument();
    expect(screen.getByText(/Failed to load LSOA data/)).toBeInTheDocument();
  });

  it('has close button in header', () => {
    render(<LsoaDetailError onClose={vi.fn()} />);

    expect(screen.getByLabelText('Close panel')).toBeInTheDocument();
  });

  it('has Close button at bottom', () => {
    render(<LsoaDetailError onClose={vi.fn()} />);

    expect(screen.getByText('Close')).toBeInTheDocument();
  });

  it('calls onClose when header close button is clicked', () => {
    const onClose = vi.fn();
    render(<LsoaDetailError onClose={onClose} />);

    fireEvent.click(screen.getByLabelText('Close panel'));

    expect(onClose).toHaveBeenCalled();
  });

  it('calls onClose when bottom Close button is clicked', () => {
    const onClose = vi.fn();
    render(<LsoaDetailError onClose={onClose} />);

    fireEvent.click(screen.getByText('Close'));

    expect(onClose).toHaveBeenCalled();
  });
});
