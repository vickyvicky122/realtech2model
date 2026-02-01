/**
 * ConfidenceBar component
 * Visualizes confidence score with progress bar and low-confidence warning
 */

import type { ConfidenceBarProps } from './types';

/** Threshold below which confidence is considered low */
export const LOW_CONFIDENCE_THRESHOLD = 0.5;

/** Warning icon SVG component */
function WarningIcon({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      fill="none"
      viewBox="0 0 24 24"
      stroke="currentColor"
      strokeWidth={2}
      aria-hidden="true"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
      />
    </svg>
  );
}

/**
 * Displays confidence score as progress bar with optional warning
 *
 * Shows a warning message when confidence is below the threshold (0.5)
 * per AC5: "when confidence is below 0.5, then a warning is displayed"
 *
 * @example
 * ```tsx
 * <ConfidenceBar confidence={0.82} />  // No warning
 * <ConfidenceBar confidence={0.35} />  // Shows warning
 * ```
 */
export function ConfidenceBar({ confidence }: ConfidenceBarProps) {
  const isLowConfidence = confidence < LOW_CONFIDENCE_THRESHOLD;
  const percentage = Math.round(confidence * 100);

  return (
    <div className="space-y-1">
      {/* Label and value */}
      <div className="flex items-center justify-between">
        <span className="text-gray-600">Confidence</span>
        <span
          className={`font-medium ${isLowConfidence ? 'text-amber-600' : 'text-gray-900'}`}
        >
          {percentage}%
        </span>
      </div>

      {/* Progress bar */}
      <div
        className="h-2 overflow-hidden rounded-full bg-gray-200"
        role="progressbar"
        aria-valuenow={percentage}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`Confidence: ${percentage}%`}
      >
        <div
          className={`h-full transition-all ${isLowConfidence ? 'bg-amber-400' : 'bg-green-500'}`}
          style={{ width: `${percentage}%` }}
        />
      </div>

      {/* Warning for low confidence (AC5) */}
      {isLowConfidence && (
        <div
          className="flex items-start gap-2 rounded bg-amber-50 p-2 text-sm text-amber-800"
          role="alert"
        >
          <WarningIcon className="mt-0.5 h-4 w-4 flex-shrink-0" />
          <span>
            Limited transaction data in this LSOA. Prediction has higher uncertainty.
          </span>
        </div>
      )}
    </div>
  );
}
