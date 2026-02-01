/**
 * Tests for Methodology component
 */

import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { Methodology } from './Methodology';

describe('Methodology', () => {
  it('renders all section headings', () => {
    render(<Methodology />);

    expect(screen.getByText('How Predictions Work')).toBeInTheDocument();
    expect(screen.getByText('Understanding Confidence')).toBeInTheDocument();
    expect(screen.getByText('Market Compartments (S/I/R)')).toBeInTheDocument();
    expect(screen.getByText('Data Sources')).toBeInTheDocument();
  });

  it('explains spatial analysis and market factors', () => {
    render(<Methodology />);

    expect(screen.getByText(/Spatial Analysis/i)).toBeInTheDocument();
    expect(screen.getByText(/Market Factors/i)).toBeInTheDocument();
  });

  it('explains confidence levels', () => {
    render(<Methodology />);

    expect(screen.getByText(/High \(70%\+\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Medium \(50-70%\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Low \(<50%\)/i)).toBeInTheDocument();
  });

  it('explains SIR compartments', () => {
    render(<Methodology />);

    expect(screen.getByText(/S \(Susceptible\)/i)).toBeInTheDocument();
    expect(screen.getByText(/I \(Infected\)/i)).toBeInTheDocument();
    expect(screen.getByText(/R \(Recovered\)/i)).toBeInTheDocument();
  });

  it('lists data sources', () => {
    render(<Methodology />);

    // Check for data sources section heading
    expect(screen.getByText('Data Sources')).toBeInTheDocument();
    // Check for specific data source items (use getAllByText since "amenities" appears twice)
    expect(screen.getByText(/Land Registry/i)).toBeInTheDocument();
    expect(screen.getAllByText(/amenities/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/tube stations/i)).toBeInTheDocument();
  });

  it('does not reveal proprietary algorithm details', () => {
    render(<Methodology />);

    // Should not contain technical implementation details
    const content = document.body.textContent || '';
    expect(content).not.toContain('XGBoost');
    expect(content).not.toContain('feature weight');
    expect(content).not.toContain('hyperparameter');
    expect(content).not.toContain('learning rate');
  });
});
