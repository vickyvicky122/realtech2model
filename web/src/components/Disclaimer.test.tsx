/**
 * Tests for Disclaimer component
 */

import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { Disclaimer } from './Disclaimer';

describe('Disclaimer', () => {
  it('renders the disclaimer text', () => {
    render(<Disclaimer />);

    expect(
      screen.getByText(/For informational purposes only/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Not financial advice/i)).toBeInTheDocument();
    expect(
      screen.getByText(/Model predictions involve uncertainty/i)
    ).toBeInTheDocument();
  });

  it('renders as a footer element', () => {
    render(<Disclaimer />);

    const footer = screen.getByRole('contentinfo');
    expect(footer).toBeInTheDocument();
    expect(footer.tagName).toBe('FOOTER');
  });

  it('has fixed positioning class for persistent display', () => {
    render(<Disclaimer />);

    const footer = screen.getByRole('contentinfo');
    expect(footer).toHaveClass('fixed');
    expect(footer).toHaveClass('bottom-0');
  });

  it('allows map interactions through with pointer-events-none', () => {
    render(<Disclaimer />);

    const footer = screen.getByRole('contentinfo');
    expect(footer).toHaveClass('pointer-events-none');
  });

  it('uses accessible text color for WCAG AA compliance', () => {
    render(<Disclaimer />);

    const footer = screen.getByRole('contentinfo');
    // text-gray-600 (#4B5563) on white/90 background provides 7.0:1 contrast ratio
    expect(footer).toHaveClass('text-gray-600');
  });

  it('has appropriate z-index to stay above content but below modals', () => {
    render(<Disclaimer />);

    const footer = screen.getByRole('contentinfo');
    // z-40 is below modal z-50
    expect(footer).toHaveClass('z-40');
  });
});
