/**
 * useMapClick hook tests
 */

import { renderHook, act } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { useMapClick } from './useMapClick';
import { LSOA_FILL_LAYER_ID } from '../LsoaLayer';
import type { MapLayerMouseEvent } from 'react-map-gl/mapbox';

// Helper to create mock map click events
function createMockClickEvent(
  features?: Array<{
    layer?: { id: string };
    properties?: Record<string, unknown>;
  }>
): MapLayerMouseEvent {
  return {
    features,
    lngLat: { lng: -0.1, lat: 51.5 },
    point: { x: 100, y: 100 },
    originalEvent: new MouseEvent('click'),
  } as unknown as MapLayerMouseEvent;
}

describe('useMapClick', () => {
  describe('initial state', () => {
    it('starts with no selected LSOA', () => {
      const { result } = renderHook(() => useMapClick());

      expect(result.current.selectedLsoaCode).toBeNull();
    });

    it('returns handleClick function', () => {
      const { result } = renderHook(() => useMapClick());

      expect(typeof result.current.handleClick).toBe('function');
    });

    it('returns clearSelection function', () => {
      const { result } = renderHook(() => useMapClick());

      expect(typeof result.current.clearSelection).toBe('function');
    });

    it('returns setSelectedLsoaCode function', () => {
      const { result } = renderHook(() => useMapClick());

      expect(typeof result.current.setSelectedLsoaCode).toBe('function');
    });
  });

  describe('handleClick - LSOA selection', () => {
    it('selects LSOA when clicking on LSOA fill layer', () => {
      const { result } = renderHook(() => useMapClick());

      const event = createMockClickEvent([
        {
          layer: { id: LSOA_FILL_LAYER_ID },
          properties: { lsoa_code: 'E01000001' },
        },
      ]);

      act(() => {
        result.current.handleClick(event);
      });

      expect(result.current.selectedLsoaCode).toBe('E01000001');
    });

    it('updates selection when clicking different LSOA', () => {
      const { result } = renderHook(() => useMapClick());

      // First click
      act(() => {
        result.current.handleClick(
          createMockClickEvent([
            {
              layer: { id: LSOA_FILL_LAYER_ID },
              properties: { lsoa_code: 'E01000001' },
            },
          ])
        );
      });

      expect(result.current.selectedLsoaCode).toBe('E01000001');

      // Second click on different LSOA
      act(() => {
        result.current.handleClick(
          createMockClickEvent([
            {
              layer: { id: LSOA_FILL_LAYER_ID },
              properties: { lsoa_code: 'E01000002' },
            },
          ])
        );
      });

      expect(result.current.selectedLsoaCode).toBe('E01000002');
    });
  });

  describe('handleClick - click-away behavior', () => {
    it('clears selection when clicking outside LSOA', () => {
      const { result } = renderHook(() => useMapClick());

      // Select an LSOA first
      act(() => {
        result.current.handleClick(
          createMockClickEvent([
            {
              layer: { id: LSOA_FILL_LAYER_ID },
              properties: { lsoa_code: 'E01000001' },
            },
          ])
        );
      });

      expect(result.current.selectedLsoaCode).toBe('E01000001');

      // Click outside (no features)
      act(() => {
        result.current.handleClick(createMockClickEvent(undefined));
      });

      expect(result.current.selectedLsoaCode).toBeNull();
    });

    it('clears selection when clicking on different layer', () => {
      const { result } = renderHook(() => useMapClick());

      // Select an LSOA
      act(() => {
        result.current.handleClick(
          createMockClickEvent([
            {
              layer: { id: LSOA_FILL_LAYER_ID },
              properties: { lsoa_code: 'E01000001' },
            },
          ])
        );
      });

      // Click on a different layer
      act(() => {
        result.current.handleClick(
          createMockClickEvent([
            {
              layer: { id: 'some-other-layer' },
              properties: { some_property: 'value' },
            },
          ])
        );
      });

      expect(result.current.selectedLsoaCode).toBeNull();
    });

    it('clears selection when feature has no lsoa_code', () => {
      const { result } = renderHook(() => useMapClick());

      // Select an LSOA
      act(() => {
        result.current.handleClick(
          createMockClickEvent([
            {
              layer: { id: LSOA_FILL_LAYER_ID },
              properties: { lsoa_code: 'E01000001' },
            },
          ])
        );
      });

      // Click on feature without lsoa_code
      act(() => {
        result.current.handleClick(
          createMockClickEvent([
            {
              layer: { id: LSOA_FILL_LAYER_ID },
              properties: {},
            },
          ])
        );
      });

      expect(result.current.selectedLsoaCode).toBeNull();
    });
  });

  describe('clearSelection', () => {
    it('clears the selected LSOA', () => {
      const { result } = renderHook(() => useMapClick());

      // Select an LSOA
      act(() => {
        result.current.handleClick(
          createMockClickEvent([
            {
              layer: { id: LSOA_FILL_LAYER_ID },
              properties: { lsoa_code: 'E01000001' },
            },
          ])
        );
      });

      expect(result.current.selectedLsoaCode).toBe('E01000001');

      // Clear selection
      act(() => {
        result.current.clearSelection();
      });

      expect(result.current.selectedLsoaCode).toBeNull();
    });

    it('is idempotent when nothing is selected', () => {
      const { result } = renderHook(() => useMapClick());

      expect(result.current.selectedLsoaCode).toBeNull();

      act(() => {
        result.current.clearSelection();
      });

      expect(result.current.selectedLsoaCode).toBeNull();
    });
  });

  describe('setSelectedLsoaCode', () => {
    it('allows manual selection of LSOA', () => {
      const { result } = renderHook(() => useMapClick());

      act(() => {
        result.current.setSelectedLsoaCode('E01000099');
      });

      expect(result.current.selectedLsoaCode).toBe('E01000099');
    });

    it('allows manual clearing of selection', () => {
      const { result } = renderHook(() => useMapClick());

      act(() => {
        result.current.setSelectedLsoaCode('E01000001');
      });

      act(() => {
        result.current.setSelectedLsoaCode(null);
      });

      expect(result.current.selectedLsoaCode).toBeNull();
    });
  });

  describe('function stability (memoization)', () => {
    it('handleClick maintains referential stability', () => {
      const { result, rerender } = renderHook(() => useMapClick());

      const handleClick1 = result.current.handleClick;
      rerender();
      const handleClick2 = result.current.handleClick;

      expect(handleClick1).toBe(handleClick2);
    });

    it('clearSelection maintains referential stability', () => {
      const { result, rerender } = renderHook(() => useMapClick());

      const clearSelection1 = result.current.clearSelection;
      rerender();
      const clearSelection2 = result.current.clearSelection;

      expect(clearSelection1).toBe(clearSelection2);
    });
  });
});
