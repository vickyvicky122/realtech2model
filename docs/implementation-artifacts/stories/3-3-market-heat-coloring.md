# Story 3.3: Market Heat Coloring

Status: review

## Story

As a **user**,
I want **to see LSOAs color-coded by market heat (price growth rate)**,
So that **I can quickly identify hot vs cool areas**.

## Acceptance Criteria

1. **AC1**: Given the map with LSOA boundaries, when market heat data is loaded, then each LSOA is filled with a color representing its heat level
2. **AC2**: Given market heat coloring, when I view the legend, then I understand: Red = hot (high growth), Green = opportunity (low/negative growth)
3. **AC3**: Given an LSOA with high price growth (>10% annually), when displayed on map, then it appears in red/orange spectrum
4. **AC4**: Given an LSOA with low/negative growth, when displayed on map, then it appears in green/blue spectrum
5. **AC5**: Given heat data updates, when new data is fetched from API, then colors update dynamically without full page reload

## Tasks / Subtasks

- [x] Task 1: Create market heat data types and API client (AC: #1, #5)
  - [x] 1.1: Create `web/src/features/map/types.ts` - add MarketHeatData, LsoaHeatResponse interfaces
  - [x] 1.2: Create `web/src/services/api.ts` - API client with fetch wrapper for `/map/tiles` endpoint
  - [x] 1.3: Create `web/src/types/api.ts` - API response types matching backend schema

- [x] Task 2: Create market heat data hook with React Query (AC: #1, #5)
  - [x] 2.1: Create `web/src/features/map/hooks/useMarketHeatData.ts` - React Query hook
  - [x] 2.2: Configure React Query for caching (quarterly refresh, stale time)
  - [x] 2.3: Handle loading and error states gracefully

- [x] Task 3: Implement data-driven LSOA coloring (AC: #1, #3, #4)
  - [x] 3.1: Extend LsoaLayer.tsx with market heat styling
  - [x] 3.2: Create color interpolation function for heat values (green → yellow → orange → red)
  - [x] 3.3: Configure Mapbox data-driven paint expressions based on market_heat property
  - [x] 3.4: Update LSOA fill layer to use dynamic colors from feature state or properties

- [x] Task 4: Create map legend component (AC: #2)
  - [x] 4.1: Create `web/src/features/map/MapLegend.tsx` component
  - [x] 4.2: Display color gradient with labels (Opportunity → Neutral → Hot)
  - [x] 4.3: Position legend appropriately on map (bottom-left)
  - [x] 4.4: Style with TailwindCSS for consistency

- [x] Task 5: Integrate heat data with map (AC: #1, #5)
  - [x] 5.1: Update MapContainer to fetch and provide heat data to LsoaLayer
  - [x] 5.2: Implement client-side data join (match heat data to LSOA features by code)
  - [x] 5.3: Use React Query for automatic refetching when data updates
  - [x] 5.4: Handle cases where heat data is missing for some LSOAs (neutral color)

- [x] Task 6: Create unit tests (AC: #1-5)
  - [x] 6.1: Create `web/src/features/map/MapLegend.test.tsx`
  - [x] 6.2: Create `web/src/features/map/hooks/useMarketHeatData.test.tsx`
  - [x] 6.3: Update `web/src/features/map/LsoaLayer.test.tsx` for heat coloring tests
  - [x] 6.4: Test color interpolation function edge cases

## Dev Notes

### Previous Story Implementation (3.1 and 3.2)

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
- useMapHover hook for feature state management
- Environment variable: `VITE_LSOA_TILESET_URL`

**Key files from previous stories:**
- `web/src/features/map/MapContainer.tsx` - Main map with LsoaLayer
- `web/src/features/map/LsoaLayer.tsx` - LSOA boundaries (extend for heat coloring)
- `web/src/features/map/types.ts` - Map types (extend for heat data)
- `web/src/features/map/hooks/useMapHover.ts` - Hover state hook
- `web/src/types/geo.ts` - Geographic types
- `web/src/test/setup.tsx` - Vitest mocks for react-map-gl

### Technical Requirements

**Market Heat Data Structure:**
```typescript
// Expected API response from /map/tiles
interface MarketHeatResponse {
  type: 'FeatureCollection';
  features: Array<{
    type: 'Feature';
    properties: {
      lsoa_code: string;
      market_heat: number;      // -100 to +100 (negative = opportunity, positive = hot)
      predicted_price: number;
      signal: 'STRONG_BUY' | 'BUY' | 'HOLD' | 'AVOID' | 'SELL' | 'FILTERED';
    };
    geometry: null;  // Geometry in tileset, only properties needed here
  }>;
}
```

**Color Interpolation for Market Heat:**
```typescript
// Color scale: Green (opportunity) → Yellow (neutral) → Red (hot)
// market_heat range: -100 (very undervalued) to +100 (very hot)

const HEAT_COLORS = {
  low: '#22c55e',      // green-500 - opportunity/undervalued
  neutral: '#fbbf24',  // amber-400 - neutral
  high: '#ef4444',     // red-500 - hot/overvalued
};

// Mapbox expression for data-driven styling
const heatColorExpression = [
  'interpolate',
  ['linear'],
  ['get', 'market_heat'],
  -100, '#22c55e',  // Green for -100
  0, '#fbbf24',      // Yellow for 0
  100, '#ef4444',    // Red for +100
];
```

**Data-Driven Styling Pattern (Two Approaches):**

**Approach A: Feature State (preferred for dynamic updates)**
```typescript
// Set feature state with heat data
map.setFeatureState(
  { source: 'lsoa-source', sourceLayer: 'lsoa-boundaries', id: lsoaId },
  { marketHeat: 15.5, hasData: true }
);

// Use feature-state in paint expression
'fill-color': [
  'case',
  ['boolean', ['feature-state', 'hasData'], false],
  [
    'interpolate',
    ['linear'],
    ['feature-state', 'marketHeat'],
    -100, '#22c55e',
    0, '#fbbf24',
    100, '#ef4444'
  ],
  '#94a3b8'  // gray-400 - no data
],
```

**Approach B: Expression Filter (if tileset has heat baked in)**
```typescript
// If market_heat is a property in the tileset
'fill-color': [
  'interpolate',
  ['linear'],
  ['coalesce', ['get', 'market_heat'], 0],
  -100, '#22c55e',
  0, '#fbbf24',
  100, '#ef4444'
],
```

**React Query Hook Pattern:**
```typescript
import { useQuery } from '@tanstack/react-query';

export function useMarketHeatData() {
  return useQuery({
    queryKey: ['market-heat'],
    queryFn: async () => {
      const response = await fetch('/api/map/tiles');
      if (!response.ok) throw new Error('Failed to fetch market heat data');
      return response.json() as Promise<MarketHeatResponse>;
    },
    staleTime: 1000 * 60 * 60 * 24,  // 24 hours (quarterly data)
    gcTime: 1000 * 60 * 60 * 24 * 7, // 7 days cache
  });
}
```

**API Client Setup:**
```typescript
// services/api.ts
const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

export const api = {
  getMapTiles: async (): Promise<MarketHeatResponse> => {
    const response = await fetch(`${API_BASE_URL}/map/tiles`);
    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }
    return response.json();
  },
};
```

### Architecture Compliance

- **Location**: Extend `web/src/features/map/LsoaLayer.tsx` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **New Components**: `web/src/features/map/MapLegend.tsx`
- **New Hooks**: `web/src/features/map/hooks/useMarketHeatData.ts`
- **API Client**: `web/src/services/api.ts` [Source: docs/planning-artifacts/architecture.md#Frontend-Architecture]
- **Types**: `web/src/types/api.ts` for API response types
- **Test Location**: Co-located with source files
- **Naming**: PascalCase for components, camelCase for variables, useCamelCase for hooks
- **State Management**: React Query for server state [Source: docs/planning-artifacts/architecture.md#Frontend-Architecture]
- **Error Handling**: Graceful degradation if API unavailable (show boundaries only)

### Data Flow

```
1. MapContainer mounts
2. useMarketHeatData hook fetches /map/tiles via React Query
3. On success, heat data is passed to LsoaLayer
4. LsoaLayer applies feature state to each LSOA
5. Mapbox renders LSOAs with data-driven colors
6. MapLegend displays color scale reference

Error case:
- If /map/tiles fails, LsoaLayer shows default colors (gray/neutral)
- Error toast/message displayed to user
- Map remains functional with boundaries visible
```

### Performance Considerations

- **Client-side join**: Heat data (~5,000 LSOAs × few properties) is small (~200KB)
- **Feature state**: Efficient for dynamic updates without reloading tiles
- **React Query caching**: Prevents redundant API calls
- **Stale-while-revalidate**: Show cached data while fetching fresh data

### Mock Data for Development

If API is not available, create mock data:
```typescript
// For development without backend
const MOCK_HEAT_DATA: MarketHeatResponse = {
  type: 'FeatureCollection',
  features: [
    { type: 'Feature', properties: { lsoa_code: 'E01000001', market_heat: 25.5, predicted_price: 450000, signal: 'HOLD' }, geometry: null },
    { type: 'Feature', properties: { lsoa_code: 'E01000002', market_heat: -15.2, predicted_price: 380000, signal: 'BUY' }, geometry: null },
    // ... generate for testing
  ],
};
```

### References

- [Source: docs/planning-artifacts/prd.md#Functional-Requirements] FR13
- [Source: docs/planning-artifacts/architecture.md#Frontend-Architecture] React Query, feature organization
- [Source: docs/planning-artifacts/architecture.md#Frontend-Data-Flow] Client-side join pattern
- [Source: docs/planning-artifacts/epics.md#Story-3.3] Full acceptance criteria
- Mapbox data-driven styling: https://docs.mapbox.com/style-spec/reference/expressions/
- React Query: https://tanstack.com/query/latest

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- Tests passing: 57/57 (all map feature tests)

### Completion Notes List

- All 6 tasks completed with full test coverage
- Market heat types extended in `types.ts` with InvestmentSignal, MarketHeatData, MarketHeatResponse, HeatDataMap
- API client created at `services/api.ts` with typed fetch wrapper
- React Query hook `useMarketHeatData` with 24hr stale time and 7-day cache
- LsoaLayer extended with data-driven heat coloring via feature-state
- MapLegend component with gradient and accessibility labels
- MapContainer integrated with loading/error states
- Heat color interpolation: green (#22c55e) → yellow (#fbbf24) → red (#ef4444)

### File List

- `web/src/features/map/types.ts` (modified - added heat data types)
- `web/src/services/api.ts` (created - API client)
- `web/src/types/api.ts` (created - API response types)
- `web/src/features/map/hooks/useMarketHeatData.ts` (created - React Query hook)
- `web/src/features/map/LsoaLayer.tsx` (modified - heat coloring)
- `web/src/features/map/MapLegend.tsx` (created - legend component)
- `web/src/features/map/MapContainer.tsx` (modified - integration)
- `web/src/features/map/MapLegend.test.tsx` (created - 10 tests)
- `web/src/features/map/hooks/useMarketHeatData.test.tsx` (created - 11 tests)
- `web/src/features/map/LsoaLayer.test.tsx` (modified - 21 tests)
- `web/src/features/map/MapContainer.test.tsx` (modified - 15 tests)
