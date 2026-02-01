/**
 * MetricRow component tests
 */

import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { MetricRow } from './MetricRow';

describe('MetricRow', () => {
  it('renders label and value', () => {
    render(<MetricRow label="Test Label" value="Test Value" />);

    expect(screen.getByText('Test Label')).toBeInTheDocument();
    expect(screen.getByText('Test Value')).toBeInTheDocument();
  });

  it('renders formatted currency value', () => {
    render(<MetricRow label="Predicted Price" value="£450,000" />);

    expect(screen.getByText('Predicted Price')).toBeInTheDocument();
    expect(screen.getByText('£450,000')).toBeInTheDocument();
  });

  it('renders percentage value', () => {
    render(<MetricRow label="Yield" value="4.5%" />);

    expect(screen.getByText('Yield')).toBeInTheDocument();
    expect(screen.getByText('4.5%')).toBeInTheDocument();
  });

  it('applies correct styling classes', () => {
    const { container } = render(<MetricRow label="Label" value="Value" />);

    const labelSpan = screen.getByText('Label');
    const valueSpan = screen.getByText('Value');

    expect(labelSpan).toHaveClass('text-gray-600');
    expect(valueSpan).toHaveClass('font-medium', 'text-gray-900');
    expect(container.firstChild).toHaveClass('flex', 'items-center', 'justify-between');
  });
});
