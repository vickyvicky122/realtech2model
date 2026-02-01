/**
 * ConfidenceBar component tests
 */

import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { ConfidenceBar, LOW_CONFIDENCE_THRESHOLD } from './ConfidenceBar';

describe('ConfidenceBar', () => {
  describe('rendering', () => {
    it('displays confidence percentage', () => {
      render(<ConfidenceBar confidence={0.75} />);

      expect(screen.getByText('75%')).toBeInTheDocument();
    });

    it('displays Confidence label', () => {
      render(<ConfidenceBar confidence={0.5} />);

      expect(screen.getByText('Confidence')).toBeInTheDocument();
    });

    it('has accessible progressbar role', () => {
      render(<ConfidenceBar confidence={0.82} />);

      const progressbar = screen.getByRole('progressbar');
      expect(progressbar).toHaveAttribute('aria-valuenow', '82');
      expect(progressbar).toHaveAttribute('aria-valuemin', '0');
      expect(progressbar).toHaveAttribute('aria-valuemax', '100');
    });
  });

  describe('high confidence (>= 0.5)', () => {
    it('does not show warning when confidence is at threshold', () => {
      render(<ConfidenceBar confidence={0.5} />);

      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
      expect(screen.queryByText(/Limited transaction data/)).not.toBeInTheDocument();
    });

    it('does not show warning when confidence is high', () => {
      render(<ConfidenceBar confidence={0.85} />);

      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    });

    it('applies green styling for high confidence', () => {
      render(<ConfidenceBar confidence={0.75} />);

      const percentage = screen.getByText('75%');
      expect(percentage).toHaveClass('text-gray-900');
      expect(percentage).not.toHaveClass('text-amber-600');
    });
  });

  describe('low confidence (< 0.5)', () => {
    it('shows warning when confidence is below threshold', () => {
      render(<ConfidenceBar confidence={0.35} />);

      expect(screen.getByRole('alert')).toBeInTheDocument();
      expect(screen.getByText(/Limited transaction data/)).toBeInTheDocument();
    });

    it('shows warning at 0.49', () => {
      render(<ConfidenceBar confidence={0.49} />);

      expect(screen.getByRole('alert')).toBeInTheDocument();
    });

    it('applies amber styling for low confidence', () => {
      render(<ConfidenceBar confidence={0.3} />);

      const percentage = screen.getByText('30%');
      expect(percentage).toHaveClass('text-amber-600');
    });

    it('shows specific warning message per AC5', () => {
      render(<ConfidenceBar confidence={0.25} />);

      expect(
        screen.getByText('Limited transaction data in this LSOA. Prediction has higher uncertainty.')
      ).toBeInTheDocument();
    });
  });

  describe('edge cases', () => {
    it('handles 0% confidence', () => {
      render(<ConfidenceBar confidence={0} />);

      expect(screen.getByText('0%')).toBeInTheDocument();
      expect(screen.getByRole('alert')).toBeInTheDocument();
    });

    it('handles 100% confidence', () => {
      render(<ConfidenceBar confidence={1} />);

      expect(screen.getByText('100%')).toBeInTheDocument();
      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    });

    it('rounds to nearest percentage', () => {
      render(<ConfidenceBar confidence={0.756} />);

      expect(screen.getByText('76%')).toBeInTheDocument();
    });
  });

  describe('threshold constant', () => {
    it('exports LOW_CONFIDENCE_THRESHOLD as 0.5', () => {
      expect(LOW_CONFIDENCE_THRESHOLD).toBe(0.5);
    });
  });
});
