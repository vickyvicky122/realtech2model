import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MapLegend } from './MapLegend';
import { HEAT_COLORS } from './LsoaLayer';

describe('MapLegend', () => {
  describe('Rendering', () => {
    it('renders the legend with title', () => {
      render(<MapLegend />);

      expect(screen.getByText('Market Heat')).toBeInTheDocument();
    });

    it('renders all legend labels', () => {
      render(<MapLegend />);

      expect(screen.getByText('Opportunity')).toBeInTheDocument();
      expect(screen.getByText('Neutral')).toBeInTheDocument();
      expect(screen.getByText('Hot')).toBeInTheDocument();
    });

    it('renders no data indicator', () => {
      render(<MapLegend />);

      expect(screen.getByText('No data')).toBeInTheDocument();
    });

    it('renders with correct aria attributes', () => {
      render(<MapLegend />);

      const legend = screen.getByRole('region', { name: 'Market heat legend' });
      expect(legend).toBeInTheDocument();
    });

    it('renders gradient with correct colors', () => {
      render(<MapLegend />);

      const gradient = screen.getByRole('img', {
        name: /color gradient from green/i,
      });
      expect(gradient).toBeInTheDocument();
      expect(gradient).toHaveStyle({
        background: `linear-gradient(to right, ${HEAT_COLORS.low}, ${HEAT_COLORS.neutral}, ${HEAT_COLORS.high})`,
      });
    });
  });

  describe('Visibility', () => {
    it('renders when visible is true (default)', () => {
      render(<MapLegend />);

      expect(screen.getByText('Market Heat')).toBeInTheDocument();
    });

    it('renders when visible is explicitly true', () => {
      render(<MapLegend visible={true} />);

      expect(screen.getByText('Market Heat')).toBeInTheDocument();
    });

    it('does not render when visible is false', () => {
      const { container } = render(<MapLegend visible={false} />);

      expect(container).toBeEmptyDOMElement();
    });
  });

  describe('Styling', () => {
    it('applies default positioning classes', () => {
      render(<MapLegend />);

      const legend = screen.getByRole('region', { name: 'Market heat legend' });
      expect(legend).toHaveClass('absolute', 'bottom-12', 'left-4');
    });

    it('applies custom className', () => {
      render(<MapLegend className="custom-class" />);

      const legend = screen.getByRole('region', { name: 'Market heat legend' });
      expect(legend).toHaveClass('custom-class');
    });
  });
});
