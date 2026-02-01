/**
 * Map Legend component
 * Displays the color scale for market heat visualization
 */

import { HEAT_COLORS } from './LsoaLayer';

export interface MapLegendProps {
  /** Whether the legend is visible */
  visible?: boolean;
  /** Additional CSS classes */
  className?: string;
}

/**
 * Legend labels for the heat scale
 */
const LEGEND_LABELS = {
  low: 'Opportunity',
  neutral: 'Neutral',
  high: 'Hot',
} as const;

/**
 * MapLegend displays a color gradient representing market heat levels
 * Green = Opportunity (undervalued), Yellow = Neutral, Red = Hot (overvalued)
 */
export function MapLegend({ visible = true, className = '' }: MapLegendProps) {
  if (!visible) {
    return null;
  }

  return (
    <div
      className={`absolute bottom-12 left-4 z-10 rounded-lg bg-white/95 px-4 py-3 shadow-lg backdrop-blur-sm ${className}`}
      role="region"
      aria-label="Market heat legend"
    >
      <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-600">
        Market Heat
      </h3>

      {/* Color gradient bar */}
      <div
        className="mb-2 h-3 w-40 rounded"
        style={{
          background: `linear-gradient(to right, ${HEAT_COLORS.low}, ${HEAT_COLORS.neutral}, ${HEAT_COLORS.high})`,
        }}
        role="img"
        aria-label="Color gradient from green (opportunity) through yellow (neutral) to red (hot)"
      />

      {/* Labels */}
      <div className="flex justify-between text-xs text-gray-700">
        <span>{LEGEND_LABELS.low}</span>
        <span>{LEGEND_LABELS.neutral}</span>
        <span>{LEGEND_LABELS.high}</span>
      </div>

      {/* No data indicator */}
      <div className="mt-3 flex items-center gap-2 border-t border-gray-200 pt-2">
        <div
          className="h-3 w-4 rounded"
          style={{ backgroundColor: HEAT_COLORS.noData }}
        />
        <span className="text-xs text-gray-500">No data</span>
      </div>
    </div>
  );
}
