/**
 * Tests for Layout component
 */

import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { Layout } from './Layout';

describe('Layout', () => {
  it('renders children within main element', () => {
    render(
      <Layout>
        <div data-testid="child-content">Test Content</div>
      </Layout>
    );

    const main = screen.getByRole('main');
    expect(main).toBeInTheDocument();
    expect(screen.getByTestId('child-content')).toBeInTheDocument();
  });

  it('includes the Disclaimer footer', () => {
    render(
      <Layout>
        <div>Content</div>
      </Layout>
    );

    const footer = screen.getByRole('contentinfo');
    expect(footer).toBeInTheDocument();
    expect(
      screen.getByText(/For informational purposes only/i)
    ).toBeInTheDocument();
  });

  it('has correct container structure', () => {
    const { container } = render(
      <Layout>
        <div>Content</div>
      </Layout>
    );

    const wrapper = container.firstChild as HTMLElement;
    expect(wrapper).toHaveClass('flex', 'h-screen', 'w-screen');
  });
});
