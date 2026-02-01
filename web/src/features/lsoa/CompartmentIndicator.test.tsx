/**
 * CompartmentIndicator component tests
 */

import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { CompartmentIndicator, COMPARTMENT_INFO } from './CompartmentIndicator';
import type { Compartment } from './types';

describe('CompartmentIndicator', () => {
  describe('renders correct label for each compartment', () => {
    const compartments: Compartment[] = ['S', 'I', 'R'];

    compartments.forEach((compartment) => {
      it(`renders "${compartment}" label for ${compartment} compartment`, () => {
        render(<CompartmentIndicator compartment={compartment} />);

        expect(screen.getByText(compartment)).toBeInTheDocument();
      });
    });
  });

  describe('applies correct colors', () => {
    it('applies blue color for Susceptible (S)', () => {
      render(<CompartmentIndicator compartment="S" />);

      const badge = screen.getByText('S');
      expect(badge).toHaveClass('bg-blue-500');
    });

    it('applies yellow color for Infected (I)', () => {
      render(<CompartmentIndicator compartment="I" />);

      const badge = screen.getByText('I');
      expect(badge).toHaveClass('bg-yellow-500');
    });

    it('applies gray color for Recovered (R)', () => {
      render(<CompartmentIndicator compartment="R" />);

      const badge = screen.getByText('R');
      expect(badge).toHaveClass('bg-gray-500');
    });
  });

  describe('accessibility', () => {
    it('has accessible label with full tooltip text for S', () => {
      render(<CompartmentIndicator compartment="S" />);

      const badge = screen.getByLabelText('Susceptible - Early stage, potential for growth');
      expect(badge).toBeInTheDocument();
    });

    it('has accessible label with full tooltip text for I', () => {
      render(<CompartmentIndicator compartment="I" />);

      const badge = screen.getByLabelText('Infected - Mid-cycle, active price growth');
      expect(badge).toBeInTheDocument();
    });

    it('has accessible label with full tooltip text for R', () => {
      render(<CompartmentIndicator compartment="R" />);

      const badge = screen.getByLabelText('Recovered - Peaked, limited upside');
      expect(badge).toBeInTheDocument();
    });
  });

  describe('badge styling', () => {
    it('renders as circular badge', () => {
      render(<CompartmentIndicator compartment="S" />);

      const badge = screen.getByText('S');
      expect(badge).toHaveClass('rounded-full', 'h-7', 'w-7');
    });

    it('has white text', () => {
      render(<CompartmentIndicator compartment="I" />);

      const badge = screen.getByText('I');
      expect(badge).toHaveClass('text-white');
    });

    it('has bold text', () => {
      render(<CompartmentIndicator compartment="R" />);

      const badge = screen.getByText('R');
      expect(badge).toHaveClass('font-bold');
    });
  });

  describe('tooltip', () => {
    it('contains tooltip element', () => {
      const { container } = render(<CompartmentIndicator compartment="S" />);

      const tooltip = container.querySelector('.group-hover\\:opacity-100');
      expect(tooltip).toBeInTheDocument();
    });

    it('tooltip has correct text for S compartment', () => {
      render(<CompartmentIndicator compartment="S" />);

      expect(
        screen.getByText('Susceptible - Early stage, potential for growth')
      ).toBeInTheDocument();
    });
  });

  describe('COMPARTMENT_INFO export', () => {
    it('exports all compartment configurations', () => {
      expect(COMPARTMENT_INFO).toBeDefined();
      expect(Object.keys(COMPARTMENT_INFO)).toHaveLength(3);
    });

    it('each config has color, label, and tooltip', () => {
      Object.values(COMPARTMENT_INFO).forEach((info) => {
        expect(info).toHaveProperty('color');
        expect(info).toHaveProperty('label');
        expect(info).toHaveProperty('tooltip');
      });
    });
  });
});
