/**
 * MetricRow component
 * Reusable row for displaying label/value pairs in the detail panel
 */

import type { MetricRowProps } from './types';

/**
 * Displays a metric with label and value
 *
 * @example
 * ```tsx
 * <MetricRow label="Predicted Price" value="£450,000" />
 * ```
 */
export function MetricRow({ label, value }: MetricRowProps) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-gray-600">{label}</span>
      <span className="font-medium text-gray-900">{value}</span>
    </div>
  );
}
