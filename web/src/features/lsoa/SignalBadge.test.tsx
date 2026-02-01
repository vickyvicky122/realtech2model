/**
 * SignalBadge component tests
 */

import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { SignalBadge, SIGNAL_STYLES } from './SignalBadge';
import type { InvestmentSignal } from '../map/types';

describe('SignalBadge', () => {
  describe('renders correct label for each signal', () => {
    const signalLabels: Record<InvestmentSignal, string> = {
      STRONG_BUY: 'Strong Buy',
      BUY: 'Buy',
      HOLD: 'Hold',
      AVOID: 'Avoid',
      SELL: 'Sell',
      FILTERED: 'Filtered',
    };

    Object.entries(signalLabels).forEach(([signal, label]) => {
      it(`renders "${label}" for ${signal} signal`, () => {
        render(<SignalBadge signal={signal as InvestmentSignal} />);

        expect(screen.getByText(label)).toBeInTheDocument();
      });
    });
  });

  describe('applies correct styling classes', () => {
    it('applies green styling for STRONG_BUY', () => {
      render(<SignalBadge signal="STRONG_BUY" />);

      const badge = screen.getByText('Strong Buy');
      expect(badge).toHaveClass('bg-green-100', 'text-green-800');
    });

    it('applies emerald styling for BUY', () => {
      render(<SignalBadge signal="BUY" />);

      const badge = screen.getByText('Buy');
      expect(badge).toHaveClass('bg-emerald-100', 'text-emerald-800');
    });

    it('applies amber styling for HOLD', () => {
      render(<SignalBadge signal="HOLD" />);

      const badge = screen.getByText('Hold');
      expect(badge).toHaveClass('bg-amber-100', 'text-amber-800');
    });

    it('applies orange styling for AVOID', () => {
      render(<SignalBadge signal="AVOID" />);

      const badge = screen.getByText('Avoid');
      expect(badge).toHaveClass('bg-orange-100', 'text-orange-800');
    });

    it('applies red styling for SELL', () => {
      render(<SignalBadge signal="SELL" />);

      const badge = screen.getByText('Sell');
      expect(badge).toHaveClass('bg-red-100', 'text-red-800');
    });

    it('applies gray styling for FILTERED', () => {
      render(<SignalBadge signal="FILTERED" />);

      const badge = screen.getByText('Filtered');
      expect(badge).toHaveClass('bg-gray-100', 'text-gray-600');
    });
  });

  describe('badge styling', () => {
    it('renders as pill-shaped badge', () => {
      render(<SignalBadge signal="BUY" />);

      const badge = screen.getByText('Buy');
      expect(badge).toHaveClass('rounded-full', 'px-3', 'py-1');
    });

    it('has inline-flex display', () => {
      render(<SignalBadge signal="HOLD" />);

      const badge = screen.getByText('Hold');
      expect(badge).toHaveClass('inline-flex');
    });
  });

  describe('SIGNAL_STYLES export', () => {
    it('exports all signal styles', () => {
      expect(SIGNAL_STYLES).toBeDefined();
      expect(Object.keys(SIGNAL_STYLES)).toHaveLength(6);
    });

    it('each style has bg, text, and label', () => {
      Object.values(SIGNAL_STYLES).forEach((style) => {
        expect(style).toHaveProperty('bg');
        expect(style).toHaveProperty('text');
        expect(style).toHaveProperty('label');
      });
    });
  });
});
