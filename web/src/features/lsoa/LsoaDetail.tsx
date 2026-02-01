/**
 * LsoaDetail component
 * Main detail panel showing comprehensive LSOA metrics
 */

import { useLsoaData } from './hooks/useLsoaData';
import { MetricRow } from './MetricRow';
import { ConfidenceBar } from './ConfidenceBar';
import { CompartmentIndicator } from './CompartmentIndicator';
import { SignalBadge } from './SignalBadge';
import type { LsoaDetailProps } from './types';

/**
 * Format number as GBP currency
 */
function formatCurrency(value: number): string {
  return new Intl.NumberFormat('en-GB', {
    style: 'currency',
    currency: 'GBP',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

/**
 * Loading skeleton for the detail panel
 */
function LsoaDetailSkeleton() {
  return (
    <div className="absolute right-4 top-4 z-20 w-80 animate-pulse rounded-lg bg-white shadow-lg">
      <div className="border-b p-4">
        <div className="h-6 w-32 rounded bg-gray-200" />
      </div>
      <div className="space-y-4 p-4">
        {[...Array(6)].map((_, i) => (
          <div key={i} className="flex justify-between">
            <div className="h-4 w-24 rounded bg-gray-200" />
            <div className="h-4 w-20 rounded bg-gray-200" />
          </div>
        ))}
      </div>
    </div>
  );
}

/**
 * Error state for the detail panel
 */
function LsoaDetailError({ onClose }: { onClose: () => void }) {
  return (
    <div className="absolute right-4 top-4 z-20 w-80 rounded-lg bg-white shadow-lg">
      <header className="flex items-center justify-between border-b p-4">
        <h2 className="font-semibold text-red-600">Error</h2>
        <button
          onClick={onClose}
          className="rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-600"
          aria-label="Close panel"
        >
          <CloseIcon />
        </button>
      </header>
      <div className="p-4">
        <p className="text-sm text-gray-600">
          Failed to load LSOA data. Please try again.
        </p>
        <button
          onClick={onClose}
          className="mt-3 w-full rounded bg-gray-100 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-200"
        >
          Close
        </button>
      </div>
    </div>
  );
}

/** Close icon SVG */
function CloseIcon() {
  return (
    <svg
      className="h-5 w-5"
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth={2}
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M6 18L18 6M6 6l12 12"
      />
    </svg>
  );
}

/**
 * LSOA Detail Panel component
 *
 * Displays comprehensive metrics for a selected LSOA:
 * - Predicted price with confidence interval
 * - Confidence score with low-confidence warning
 * - SIR compartment classification
 * - Transition probability
 * - Rental yield
 * - Anomaly score
 * - Investment signal with reason
 *
 * @example
 * ```tsx
 * <LsoaDetail lsoaCode="E01000001" onClose={() => setSelected(null)} />
 * ```
 */
export function LsoaDetail({ lsoaCode, onClose }: LsoaDetailProps) {
  const { data, isLoading, isError } = useLsoaData(lsoaCode);

  if (isLoading) {
    return <LsoaDetailSkeleton />;
  }

  if (isError || !data) {
    return <LsoaDetailError onClose={onClose} />;
  }

  return (
    <div className="absolute right-4 top-4 z-20 w-80 rounded-lg bg-white shadow-lg">
      {/* Header with LSOA code and close button */}
      <header className="flex items-center justify-between border-b p-4">
        <h2 className="font-semibold text-gray-900">{data.lsoa_code}</h2>
        <button
          onClick={onClose}
          className="rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-600"
          aria-label="Close panel"
        >
          <CloseIcon />
        </button>
      </header>

      {/* Metrics content */}
      <div className="space-y-4 p-4">
        {/* Predicted price (AC2) */}
        <MetricRow
          label="Predicted Price"
          value={formatCurrency(data.predicted_price)}
        />

        {/* Confidence interval (AC2) */}
        <MetricRow
          label="Confidence Interval"
          value={`${formatCurrency(data.confidence_interval[0])} - ${formatCurrency(data.confidence_interval[1])}`}
        />

        {/* Confidence score with warning (AC2, AC5) */}
        <ConfidenceBar confidence={data.confidence} />

        {/* SIR Compartment (AC2) */}
        <div className="flex items-center justify-between">
          <span className="text-gray-600">Compartment</span>
          <CompartmentIndicator compartment={data.compartment} />
        </div>

        {/* Transition probability (AC2) */}
        <MetricRow
          label="Transition Prob"
          value={`${(data.transition_prob * 100).toFixed(1)}%`}
        />

        {/* Yield percentage (AC2) */}
        <MetricRow label="Yield" value={`${data.yield_pct.toFixed(1)}%`} />

        {/* Anomaly score (AC2) */}
        <MetricRow
          label="Anomaly Score"
          value={`${data.anomaly_score > 0 ? '+' : ''}${data.anomaly_score.toFixed(1)}%`}
        />

        {/* Investment signal with reason (AC2) */}
        <div className="border-t pt-3">
          <SignalBadge signal={data.signal} />
          <p className="mt-2 text-sm text-gray-600">{data.signal_reason}</p>
        </div>
      </div>
    </div>
  );
}

/** Export sub-components for external use */
export { LsoaDetailSkeleton, LsoaDetailError };
