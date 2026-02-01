/**
 * SignalBadge component
 * Displays investment signal with color-coded styling
 */

import type { InvestmentSignal } from '../map/types';
import type { SignalBadgeProps, SignalStyle } from './types';

/** Signal display styles mapping */
const SIGNAL_STYLES: Record<InvestmentSignal, SignalStyle> = {
  STRONG_BUY: { bg: 'bg-green-100', text: 'text-green-800', label: 'Strong Buy' },
  BUY: { bg: 'bg-emerald-100', text: 'text-emerald-800', label: 'Buy' },
  HOLD: { bg: 'bg-amber-100', text: 'text-amber-800', label: 'Hold' },
  AVOID: { bg: 'bg-orange-100', text: 'text-orange-800', label: 'Avoid' },
  SELL: { bg: 'bg-red-100', text: 'text-red-800', label: 'Sell' },
  FILTERED: { bg: 'bg-gray-100', text: 'text-gray-600', label: 'Filtered' },
};

/**
 * Displays investment signal as a styled badge
 *
 * @example
 * ```tsx
 * <SignalBadge signal="STRONG_BUY" />
 * ```
 */
export function SignalBadge({ signal }: SignalBadgeProps) {
  const style = SIGNAL_STYLES[signal];

  return (
    <span
      className={`inline-flex items-center rounded-full px-3 py-1 text-sm font-medium ${style.bg} ${style.text}`}
    >
      {style.label}
    </span>
  );
}

/** Export for testing */
export { SIGNAL_STYLES };
