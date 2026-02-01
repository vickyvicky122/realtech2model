# Story 3.4: LSOA Detail Panel

Status: review

## Story

As a **user**,
I want **to click on any LSOA and see detailed predictions and metrics**,
So that **I can evaluate specific areas for investment**.

## Acceptance Criteria

1. **AC1**: Given the map is displayed, when I click on an LSOA polygon, then a detail panel appears showing that LSOA's information
2. **AC2**: Given I click on an LSOA, when the detail panel loads, then it displays: LSOA code, predicted price with confidence interval, confidence score, SIR compartment (S/I/R), transition probability, yield percentage, anomaly score, investment signal with reason
3. **AC3**: Given I click on an LSOA, when detail panel loads, then it loads within 1 second (NFR5)
4. **AC4**: Given the detail panel is open, when I click elsewhere on the map, then the panel closes or updates to new LSOA
5. **AC5**: Given the detail panel, when confidence is below 0.5, then a warning is displayed explaining low confidence

## Tasks / Subtasks

- [x] Task 1: Create LSOA detail types and extend API client (AC: #2)
  - [x] 1.1: Create `web/src/features/lsoa/types.ts` - LsoaDetailData, LsoaSummaryResponse interfaces
  - [x] 1.2: Extend `web/src/services/api.ts` - add getLsoaSummary(lsoaCode) method for `/lsoa/{code}` endpoint
  - [x] 1.3: Create `web/src/types/api.ts` - extend with LSOA response types if needed

- [x] Task 2: Create useLsoaData hook with React Query (AC: #2, #3)
  - [x] 2.1: Create `web/src/features/lsoa/hooks/useLsoaData.ts` - React Query hook for fetching LSOA details
  - [x] 2.2: Configure appropriate staleTime and caching strategy
  - [x] 2.3: Handle loading and error states gracefully

- [x] Task 3: Create map click handler hook (AC: #1, #4)
  - [x] 3.1: Create `web/src/features/map/hooks/useMapClick.ts` - handle LSOA polygon clicks
  - [x] 3.2: Extract LSOA code from clicked feature properties
  - [x] 3.3: Implement click-away behavior (close panel when clicking non-LSOA area)

- [x] Task 4: Create LsoaDetail panel component (AC: #1, #2, #5)
  - [x] 4.1: Create `web/src/features/lsoa/LsoaDetail.tsx` - main detail panel component
  - [x] 4.2: Display all required metrics (price, confidence, compartment, signal, etc.)
  - [x] 4.3: Style with TailwindCSS for slide-in panel or overlay appearance
  - [x] 4.4: Add close button functionality

- [x] Task 5: Create supporting metric components (AC: #2, #5)
  - [x] 5.1: Create `web/src/features/lsoa/CompartmentIndicator.tsx` - S/I/R badge display
  - [x] 5.2: Create `web/src/features/lsoa/SignalBadge.tsx` - investment signal with color coding
  - [x] 5.3: Create `web/src/features/lsoa/ConfidenceBar.tsx` - confidence score visualization with low-confidence warning
  - [x] 5.4: Create `web/src/features/lsoa/MetricRow.tsx` - reusable row for displaying label/value pairs

- [x] Task 6: Integrate click handler and panel with MapContainer (AC: #1, #4)
  - [x] 6.1: Add useMapClick hook to MapContainer
  - [x] 6.2: Manage selected LSOA state in MapContainer
  - [x] 6.3: Conditionally render LsoaDetail panel when LSOA is selected
  - [x] 6.4: Handle panel close/update on subsequent clicks

- [x] Task 7: Create unit tests (AC: #1-5)
  - [x] 7.1: Create `web/src/features/lsoa/LsoaDetail.test.tsx`
  - [x] 7.2: Create `web/src/features/lsoa/hooks/useLsoaData.test.tsx`
  - [x] 7.3: Create `web/src/features/map/hooks/useMapClick.test.ts`
  - [x] 7.4: Test low-confidence warning display
  - [x] 7.5: Test click-away panel close behavior

## Dev Notes

### Previous Story Implementation (3.1, 3.2, 3.3)

**From Story 3.1 (Map Container):**
- MapContainer exists at `web/src/features/map/MapContainer.tsx`
- Uses react-map-gl v8.x with `/mapbox` subpath export
- Map component accepts children for layers
- Vitest testing infrastructure set up with mocks
- London center: [-0.1276, 51.5074], zoom: 10, min: 9, max: 18
- React Query (TanStack Query) provider already configured

**From Story 3.2 (LSOA Boundary Layer):**
- LsoaLayer exists at `web/src/features/map/LsoaLayer.tsx`
- Uses Mapbox vector tiles via Source/Layer components
- LSOA source ID: `lsoa-source`, source layer: `lsoa-boundaries`
- Fill and outline layers with hover highlighting implemented
- useMapHover hook for feature state management at `web/src/features/map/hooks/useMapHover.ts`
- Environment variable: `VITE_LSOA_TILESET_URL`

**From Story 3.3 (Market Heat Coloring):**
- API client exists at `web/src/services/api.ts` with `fetchWithError` wrapper and `ApiError` class
- Market heat types in `web/src/features/map/types.ts`: `InvestmentSignal`, `MarketHeatData`, `MarketHeatResponse`
- React Query hook pattern established in `web/src/features/map/hooks/useMarketHeatData.ts`
- MapLegend component shows color scale reference
- Heat color constants: `HEAT_COLORS` in LsoaLayer.tsx

**Key existing files:**
- `web/src/features/map/MapContainer.tsx` - Main map (extend with click handling)
- `web/src/features/map/LsoaLayer.tsx` - LSOA layer (has onClick prop ready)
- `web/src/features/map/types.ts` - Map types including InvestmentSignal
- `web/src/features/map/hooks/useMapHover.ts` - Pattern for feature interaction hooks
- `web/src/services/api.ts` - API client (extend with getLsoaSummary)
- `web/src/test/setup.tsx` - Vitest mocks for react-map-gl

### Technical Requirements

**LSOA Summary API Response Structure:**
```typescript
// Expected API response from /lsoa/{code}
interface LsoaSummaryResponse {
  lsoa_code: string;
  predicted_price: number;
  confidence_interval: [number, number];  // [lower, upper]
  confidence: number;                      // 0 to 1
  compartment: 'S' | 'I' | 'R';           // SIR compartment
  transition_prob: number;                 // 0 to 1 (S→I probability)
  yield_pct: number;                       // e.g., 5.8
  anomaly_score: number;                   // negative = undervalued
  signal: InvestmentSignal;
  signal_reason: string;
}
```

**Click Handler Pattern:**
```typescript
// hooks/useMapClick.ts
import { useCallback, useState } from 'react';
import type { MapLayerMouseEvent } from 'react-map-gl/mapbox';
import { LSOA_FILL_LAYER_ID } from '../LsoaLayer';

export function useMapClick() {
  const [selectedLsoaCode, setSelectedLsoaCode] = useState<string | null>(null);

  const handleClick = useCallback((event: MapLayerMouseEvent) => {
    // Check if click was on LSOA layer
    const feature = event.features?.find(
      (f) => f.layer?.id === LSOA_FILL_LAYER_ID
    );

    if (feature?.properties?.lsoa_code) {
      setSelectedLsoaCode(feature.properties.lsoa_code);
    } else {
      // Clicked outside LSOA - close panel
      setSelectedLsoaCode(null);
    }
  }, []);

  const clearSelection = useCallback(() => {
    setSelectedLsoaCode(null);
  }, []);

  return { selectedLsoaCode, handleClick, clearSelection };
}
```

**React Query Hook for LSOA Data:**
```typescript
// features/lsoa/hooks/useLsoaData.ts
import { useQuery } from '@tanstack/react-query';
import { api } from '../../../services/api';

export const LSOA_QUERY_KEY = (code: string) => ['lsoa', code];

export function useLsoaData(lsoaCode: string | null) {
  return useQuery({
    queryKey: LSOA_QUERY_KEY(lsoaCode ?? ''),
    queryFn: () => api.getLsoaSummary(lsoaCode!),
    enabled: !!lsoaCode,  // Only fetch when code is provided
    staleTime: 1000 * 60 * 60,  // 1 hour (data is relatively stable)
    gcTime: 1000 * 60 * 60 * 24, // 24 hours cache
  });
}
```

**LsoaDetail Component Structure:**
```typescript
// features/lsoa/LsoaDetail.tsx
interface LsoaDetailProps {
  lsoaCode: string;
  onClose: () => void;
}

export function LsoaDetail({ lsoaCode, onClose }: LsoaDetailProps) {
  const { data, isLoading, isError } = useLsoaData(lsoaCode);

  if (isLoading) return <LsoaDetailSkeleton />;
  if (isError || !data) return <LsoaDetailError onClose={onClose} />;

  return (
    <div className="absolute right-4 top-4 z-20 w-80 rounded-lg bg-white shadow-lg">
      <header className="flex items-center justify-between border-b p-4">
        <h2 className="font-semibold">{data.lsoa_code}</h2>
        <button onClick={onClose} aria-label="Close panel">×</button>
      </header>
      <div className="p-4 space-y-4">
        {/* Price with confidence interval */}
        <MetricRow label="Predicted Price" value={formatCurrency(data.predicted_price)} />
        <MetricRow
          label="Confidence Interval"
          value={`${formatCurrency(data.confidence_interval[0])} - ${formatCurrency(data.confidence_interval[1])}`}
        />

        {/* Confidence with warning */}
        <ConfidenceBar confidence={data.confidence} />

        {/* SIR Compartment */}
        <div className="flex items-center justify-between">
          <span className="text-gray-600">Compartment</span>
          <CompartmentIndicator compartment={data.compartment} />
        </div>

        {/* Transition probability */}
        <MetricRow label="Transition Prob" value={`${(data.transition_prob * 100).toFixed(1)}%`} />

        {/* Yield */}
        <MetricRow label="Yield" value={`${data.yield_pct.toFixed(1)}%`} />

        {/* Anomaly score */}
        <MetricRow
          label="Anomaly Score"
          value={`${data.anomaly_score > 0 ? '+' : ''}${data.anomaly_score.toFixed(1)}%`}
        />

        {/* Investment signal */}
        <div className="pt-2 border-t">
          <SignalBadge signal={data.signal} />
          <p className="text-sm text-gray-600 mt-1">{data.signal_reason}</p>
        </div>
      </div>
    </div>
  );
}
```

**Low Confidence Warning Pattern:**
```typescript
// features/lsoa/ConfidenceBar.tsx
interface ConfidenceBarProps {
  confidence: number;
}

const LOW_CONFIDENCE_THRESHOLD = 0.5;

export function ConfidenceBar({ confidence }: ConfidenceBarProps) {
  const isLowConfidence = confidence < LOW_CONFIDENCE_THRESHOLD;
  const percentage = Math.round(confidence * 100);

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between">
        <span className="text-gray-600">Confidence</span>
        <span className={isLowConfidence ? 'text-amber-600' : 'text-gray-900'}>
          {percentage}%
        </span>
      </div>

      {/* Progress bar */}
      <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
        <div
          className={`h-full ${isLowConfidence ? 'bg-amber-400' : 'bg-green-500'}`}
          style={{ width: `${percentage}%` }}
        />
      </div>

      {/* Warning for low confidence */}
      {isLowConfidence && (
        <div className="flex items-start gap-2 p-2 bg-amber-50 rounded text-sm text-amber-800">
          <WarningIcon className="w-4 h-4 mt-0.5 flex-shrink-0" />
          <span>Limited transaction data in this LSOA. Prediction has higher uncertainty.</span>
        </div>
      )}
    </div>
  );
}
```

**Signal Badge Color Mapping:**
```typescript
// features/lsoa/SignalBadge.tsx
const SIGNAL_STYLES: Record<InvestmentSignal, { bg: string; text: string; label: string }> = {
  STRONG_BUY: { bg: 'bg-green-100', text: 'text-green-800', label: 'Strong Buy' },
  BUY: { bg: 'bg-emerald-100', text: 'text-emerald-800', label: 'Buy' },
  HOLD: { bg: 'bg-amber-100', text: 'text-amber-800', label: 'Hold' },
  AVOID: { bg: 'bg-orange-100', text: 'text-orange-800', label: 'Avoid' },
  SELL: { bg: 'bg-red-100', text: 'text-red-800', label: 'Sell' },
  FILTERED: { bg: 'bg-gray-100', text: 'text-gray-600', label: 'Filtered' },
};
```

**Compartment Indicator:**
```typescript
// features/lsoa/CompartmentIndicator.tsx
const COMPARTMENT_INFO: Record<'S' | 'I' | 'R', { color: string; label: string; tooltip: string }> = {
  S: { color: 'bg-blue-500', label: 'S', tooltip: 'Susceptible - Early stage, potential for growth' },
  I: { color: 'bg-yellow-500', label: 'I', tooltip: 'Infected - Mid-cycle, active price growth' },
  R: { color: 'bg-gray-500', label: 'R', tooltip: 'Recovered - Peaked, limited upside' },
};
```

### Architecture Compliance

- **Location**: New feature at `web/src/features/lsoa/` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **Components**:
  - `LsoaDetail.tsx` - Main panel component
  - `CompartmentIndicator.tsx` - SIR compartment badge
  - `SignalBadge.tsx` - Investment signal display
  - `ConfidenceBar.tsx` - Confidence visualization with warning
  - `MetricRow.tsx` - Reusable metric display
- **Hooks**: `web/src/features/lsoa/hooks/useLsoaData.ts`
- **Types**: `web/src/features/lsoa/types.ts`
- **API Extension**: `web/src/services/api.ts` - add `getLsoaSummary`
- **Test Location**: Co-located with source files
- **Naming**: PascalCase for components, camelCase for variables, useCamelCase for hooks
- **State Management**: React Query for server state [Source: docs/planning-artifacts/architecture.md#Frontend-Architecture]
- **Error Handling**: Suspense + ErrorBoundary pattern, graceful degradation

### Data Flow

```
1. User clicks on LSOA polygon
2. MapContainer's onClick handler fires
3. useMapClick extracts lsoa_code from feature properties
4. selectedLsoaCode state updates, triggering LsoaDetail render
5. useLsoaData hook fetches /lsoa/{code} via React Query
6. LsoaDetail displays all metrics
7. User clicks elsewhere → selectedLsoaCode becomes null → panel closes

Error case:
- If /lsoa/{code} fails, LsoaDetail shows error state with retry button
- User can close panel and try another LSOA
```

### Performance Considerations

- **NFR5 Compliance**: Detail panel must load within 1 second
- **React Query caching**: Cache LSOA data for 1 hour (data changes quarterly)
- **Conditional fetching**: Only fetch when lsoaCode is non-null
- **Skeleton loading**: Show skeleton UI while fetching to prevent layout shift
- **Optimistic UI**: Panel appears immediately on click, data loads inside

### API Mock for Development

If API is not available, create mock data:
```typescript
// Mock response for testing
const MOCK_LSOA_RESPONSE: LsoaSummaryResponse = {
  lsoa_code: 'E01000001',
  predicted_price: 450000,
  confidence_interval: [405000, 495000],
  confidence: 0.82,
  compartment: 'S',
  transition_prob: 0.35,
  yield_pct: 5.8,
  anomaly_score: -12.3,
  signal: 'STRONG_BUY',
  signal_reason: 'Undervalued by 12%, Susceptible with 35% transition probability',
};
```

### References

- [Source: docs/planning-artifacts/prd.md#Functional-Requirements] FR14
- [Source: docs/planning-artifacts/prd.md#NonFunctional-Requirements] NFR5 (< 1 second)
- [Source: docs/planning-artifacts/architecture.md#Frontend-Architecture] React Query, feature organization
- [Source: docs/planning-artifacts/architecture.md#Frontend-Data-Flow] Client-side data fetching
- [Source: docs/planning-artifacts/epics.md#Story-3.4] Full acceptance criteria
- react-map-gl events: https://visgl.github.io/react-map-gl/docs/api-reference/map
- React Query: https://tanstack.com/query/latest

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- All 157 tests pass (24 new tests for story 3-4)
- TypeScript compiles without errors
- Lint clean

### Completion Notes List

- Created feature folder structure at `web/src/features/lsoa/` with types, hooks, and components
- Implemented LsoaSummaryResponse, Compartment types with InvestmentSignal reuse from map/types
- Extended API client with getLsoaSummary method for /lsoa/{code} endpoint
- Created useLsoaData React Query hook with 1hr stale time, 24hr cache, retry logic
- Created useMapClick hook for LSOA polygon clicks with click-away behavior
- Built LsoaDetail panel with loading skeleton, error state, and full metrics display
- Implemented MetricRow for label/value pairs with consistent styling
- Implemented ConfidenceBar with progress bar and low-confidence warning (< 0.5 threshold per AC5)
- Implemented SignalBadge with color-coded styling for all 6 investment signals
- Implemented CompartmentIndicator with colored badge and tooltip for S/I/R
- Integrated useMapClick into MapContainer with onClick and interactiveLayerIds
- Conditional LsoaDetail rendering when selectedLsoaCode is truthy
- Full test coverage: MetricRow (4), ConfidenceBar (14), SignalBadge (16), CompartmentIndicator (14), useMapClick (14), useLsoaData (11), LsoaDetail (24)

### File List

- `web/src/features/lsoa/types.ts` (created) - LSOA types including LsoaSummaryResponse, Compartment
- `web/src/features/lsoa/LsoaDetail.tsx` (created) - Main detail panel component with skeleton/error states
- `web/src/features/lsoa/LsoaDetail.test.tsx` (created) - 24 tests for panel states and metrics
- `web/src/features/lsoa/MetricRow.tsx` (created) - Reusable label/value row component
- `web/src/features/lsoa/MetricRow.test.tsx` (created) - 4 tests
- `web/src/features/lsoa/ConfidenceBar.tsx` (created) - Confidence visualization with warning
- `web/src/features/lsoa/ConfidenceBar.test.tsx` (created) - 14 tests including AC5 warning
- `web/src/features/lsoa/SignalBadge.tsx` (created) - Investment signal badge component
- `web/src/features/lsoa/SignalBadge.test.tsx` (created) - 16 tests for all signal types
- `web/src/features/lsoa/CompartmentIndicator.tsx` (created) - SIR compartment badge with tooltip
- `web/src/features/lsoa/CompartmentIndicator.test.tsx` (created) - 14 tests for S/I/R states
- `web/src/features/lsoa/hooks/useLsoaData.ts` (created) - React Query hook for LSOA fetch
- `web/src/features/lsoa/hooks/useLsoaData.test.tsx` (created) - 11 tests including error handling
- `web/src/features/map/hooks/useMapClick.ts` (created) - Click handler hook for LSOA selection
- `web/src/features/map/hooks/useMapClick.test.ts` (created) - 14 tests for click behavior
- `web/src/services/api.ts` (modified) - Added getLsoaSummary method
- `web/src/features/map/MapContainer.tsx` (modified) - Added click handling and LsoaDetail integration
