/**
 * Tests for MethodologyModal component
 */

import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { MethodologyModal } from './MethodologyModal';

describe('MethodologyModal', () => {
  it('does not render when closed', () => {
    render(<MethodologyModal isOpen={false} onClose={() => {}} />);

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('renders when open', () => {
    render(<MethodologyModal isOpen={true} onClose={() => {}} />);

    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText('How It Works')).toBeInTheDocument();
  });

  it('displays methodology content', () => {
    render(<MethodologyModal isOpen={true} onClose={() => {}} />);

    expect(screen.getByText('How Predictions Work')).toBeInTheDocument();
    expect(screen.getByText('Understanding Confidence')).toBeInTheDocument();
  });

  it('calls onClose when close button is clicked', () => {
    const onClose = vi.fn();
    render(<MethodologyModal isOpen={true} onClose={onClose} />);

    fireEvent.click(screen.getByLabelText('Close methodology modal'));

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('calls onClose when "Got it" button is clicked', () => {
    const onClose = vi.fn();
    render(<MethodologyModal isOpen={true} onClose={onClose} />);

    fireEvent.click(screen.getByText('Got it'));

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('calls onClose when backdrop is clicked', () => {
    const onClose = vi.fn();
    render(<MethodologyModal isOpen={true} onClose={onClose} />);

    // Click on the backdrop (the outer dialog container)
    const backdrop = screen.getByRole('dialog');
    fireEvent.click(backdrop);

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('does not close when modal content is clicked', () => {
    const onClose = vi.fn();
    render(<MethodologyModal isOpen={true} onClose={onClose} />);

    // Click on the modal title (inside the modal)
    fireEvent.click(screen.getByText('How It Works'));

    expect(onClose).not.toHaveBeenCalled();
  });

  it('calls onClose when Escape key is pressed', () => {
    const onClose = vi.fn();
    render(<MethodologyModal isOpen={true} onClose={onClose} />);

    fireEvent.keyDown(document, { key: 'Escape' });

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('has correct ARIA attributes', () => {
    render(<MethodologyModal isOpen={true} onClose={() => {}} />);

    const dialog = screen.getByRole('dialog');
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    expect(dialog).toHaveAttribute('aria-labelledby', 'methodology-title');
  });

  it('removes keyboard listener on unmount', () => {
    const onClose = vi.fn();
    const { unmount } = render(
      <MethodologyModal isOpen={true} onClose={onClose} />
    );

    unmount();

    // Escape key should not trigger onClose after unmount
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(onClose).not.toHaveBeenCalled();
  });
});
