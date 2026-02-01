/**
 * CompartmentIndicator component
 * Displays SIR compartment classification badge with tooltip
 */

import type { Compartment, CompartmentIndicatorProps, CompartmentInfo } from './types';

/** Compartment display configuration */
const COMPARTMENT_INFO: Record<Compartment, CompartmentInfo> = {
  S: {
    color: 'bg-blue-500',
    label: 'S',
    tooltip: 'Susceptible - Early stage, potential for growth',
  },
  I: {
    color: 'bg-yellow-500',
    label: 'I',
    tooltip: 'Infected - Mid-cycle, active price growth',
  },
  R: {
    color: 'bg-gray-500',
    label: 'R',
    tooltip: 'Recovered - Peaked, limited upside',
  },
};

/**
 * Displays SIR compartment as a colored badge
 *
 * @example
 * ```tsx
 * <CompartmentIndicator compartment="S" />
 * ```
 */
export function CompartmentIndicator({ compartment }: CompartmentIndicatorProps) {
  const info = COMPARTMENT_INFO[compartment];

  return (
    <div className="group relative inline-flex items-center">
      <span
        className={`flex h-7 w-7 items-center justify-center rounded-full ${info.color} text-sm font-bold text-white`}
        aria-label={info.tooltip}
      >
        {info.label}
      </span>

      {/* Tooltip */}
      <div className="pointer-events-none absolute bottom-full left-1/2 z-50 mb-2 -translate-x-1/2 whitespace-nowrap rounded bg-gray-900 px-2 py-1 text-xs text-white opacity-0 transition-opacity group-hover:opacity-100">
        {info.tooltip}
        {/* Arrow */}
        <div className="absolute left-1/2 top-full -translate-x-1/2 border-4 border-transparent border-t-gray-900" />
      </div>
    </div>
  );
}

/** Export for testing */
export { COMPARTMENT_INFO };
