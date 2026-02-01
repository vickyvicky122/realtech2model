/**
 * Tests for InfoButton component
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { InfoButton } from './InfoButton';

describe('InfoButton', () => {
  it('renders with "How it works" text', () => {
    render(<InfoButton onClick={() => {}} />);

    expect(screen.getByText('How it works')).toBeInTheDocument();
  });

  it('calls onClick when clicked', () => {
    const onClick = vi.fn();
    render(<InfoButton onClick={onClick} />);

    fireEvent.click(screen.getByRole('button'));

    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it('has accessible label', () => {
    render(<InfoButton onClick={() => {}} />);

    expect(
      screen.getByLabelText('Open methodology information')
    ).toBeInTheDocument();
  });

  it('has an info icon', () => {
    render(<InfoButton onClick={() => {}} />);

    // The SVG should be present
    const button = screen.getByRole('button');
    expect(button.querySelector('svg')).toBeInTheDocument();
  });
});
