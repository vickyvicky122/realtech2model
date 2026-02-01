# Story 3.1: Map Container & Mapbox Integration

Status: review

## Story

As a **user**,
I want **an interactive map of London that I can pan and zoom**,
So that **I can explore different areas of the city**.

## Acceptance Criteria

1. **AC1**: Given I navigate to the application, when the page loads, then I see an interactive map centered on London (approximately -0.1276, 51.5074)
2. **AC2**: Given the map is displayed, when I use scroll wheel or pinch gesture, then the map zooms in/out smoothly
3. **AC3**: Given the map is displayed, when I click and drag, then the map pans to follow my movement
4. **AC4**: Given the map is loading, when initial render occurs, then map loads within 5 seconds (NFR3)
5. **AC5**: Given I interact with the map, when I pan or zoom, then response latency is < 100ms (NFR4)

## Tasks / Subtasks

- [x] Task 1: Create feature folder structure and types (AC: #1-5)
  - [x] 1.1: Create `web/src/features/map/` directory structure with hooks/ and types.ts
  - [x] 1.2: Create geo types in `web/src/types/geo.ts` for LngLat, BBox
  - [x] 1.3: Create map-specific types in `web/src/features/map/types.ts`

- [x] Task 2: Set up React Query provider and error handling infrastructure (AC: #1)
  - [x] 2.1: Create `web/src/components/ErrorFallback.tsx` for error boundary
  - [x] 2.2: Update `web/src/App.tsx` to include QueryClientProvider and ErrorBoundary
  - [x] 2.3: Create `web/src/components/Layout.tsx` for app structure

- [x] Task 3: Create MapContainer component with react-map-gl (AC: #1, #2, #3, #4, #5)
  - [x] 3.1: Create `web/src/features/map/MapContainer.tsx` with react-map-gl Map component
  - [x] 3.2: Configure initial viewport centered on London (-0.1276, 51.5074)
  - [x] 3.3: Set up Mapbox access token handling via environment variable
  - [x] 3.4: Configure zoom constraints (min: 9, max: 18) appropriate for London
  - [x] 3.5: Enable navigation controls (zoom, compass)

- [x] Task 4: Create map state management hook (AC: #2, #3, #5)
  - [x] 4.1: Create `web/src/features/map/hooks/useMapState.ts` for viewport state
  - [x] 4.2: Implement smooth viewport transitions with move event handler
  - [x] 4.3: Add debounced state updates for performance

- [x] Task 5: Configure environment and styling (AC: #1, #4)
  - [x] 5.1: Create `web/.env.example` with VITE_MAPBOX_TOKEN placeholder
  - [x] 5.2: Update `web/src/index.css` with Tailwind base imports and mapbox-gl CSS import
  - [x] 5.3: Create full-screen map layout styles

- [x] Task 6: Add loading and error states (AC: #4)
  - [x] 6.1: Create `web/src/components/Spinner.tsx` loading component
  - [x] 6.2: Create `web/src/features/map/MapSkeleton.tsx` for Suspense fallback
  - [x] 6.3: Wrap MapContainer in Suspense boundary in App.tsx

- [x] Task 7: Create unit and integration tests (AC: #1-5)
  - [x] 7.1: Create `web/src/features/map/MapContainer.test.tsx` - test map renders
  - [x] 7.2: Test initial viewport is centered on London
  - [x] 7.3: Test zoom controls are present
  - [x] 7.4: Test navigation controls are functional (mock mapbox-gl)

## Dev Notes

### Existing Implementation from Epic 1

**From Story 1.1 (Project Scaffolding):**
- Web scaffolding exists at `web/` with Vite + React + TypeScript
- Dependencies already installed: `react-map-gl@8.1.0`, `mapbox-gl@3.18.1`, `@tanstack/react-query@5.90.20`
- TailwindCSS 4.x configured with Vite plugin
- Current App.tsx has placeholder content (needs replacement)

**Existing package.json dependencies (verified):**
```json
{
  "react-map-gl": "^8.1.0",
  "mapbox-gl": "^3.18.1",
  "@tanstack/react-query": "^5.90.20",
  "tailwindcss": "^4.1.18"
}
```

**Existing vite.config.ts:**
```typescript
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { host: "0.0.0.0", port: 5173 }
});
```

### Technical Requirements

**London Viewport Configuration:**
```typescript
const LONDON_CENTER: LngLat = [-0.1276, 51.5074]; // GeoJSON [lng, lat] order
const LONDON_BOUNDS: BBox = [-0.51, 51.28, 0.33, 51.69]; // [minLng, minLat, maxLng, maxLat]
const DEFAULT_ZOOM = 10;
const MIN_ZOOM = 9;
const MAX_ZOOM = 18;
```

**react-map-gl v8.x Pattern:**
```typescript
import Map from 'react-map-gl/mapbox';
import 'mapbox-gl/dist/mapbox-gl.css';

function MapContainer() {
  const [viewState, setViewState] = useState({
    longitude: -0.1276,
    latitude: 51.5074,
    zoom: 10
  });

  return (
    <Map
      {...viewState}
      onMove={evt => setViewState(evt.viewState)}
      mapboxAccessToken={import.meta.env.VITE_MAPBOX_TOKEN}
      style={{width: '100%', height: '100vh'}}
      mapStyle="mapbox://styles/mapbox/light-v11"
    />
  );
}
```

**Mapbox Access Token:**
- Must be set via `VITE_MAPBOX_TOKEN` environment variable
- Create free account at https://account.mapbox.com/
- Token is exposed to client (public token, not secret)

### Architecture Compliance

- **Location**: `web/src/features/map/MapContainer.tsx` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **Test Location**: `web/src/features/map/MapContainer.test.tsx` (co-located)
- **Types Location**: `web/src/features/map/types.ts` and `web/src/types/geo.ts`
- **Hooks Location**: `web/src/features/map/hooks/useMapState.ts`
- **Naming**: PascalCase for components, camelCase for variables, useCamelCase for hooks
- **Coordinates**: Always [lng, lat] order per GeoJSON convention
- **Error Handling**: Use React Suspense + ErrorBoundary pattern

### Frontend Architecture Pattern

**Feature-based organization:**
```
web/src/
├── features/
│   └── map/
│       ├── MapContainer.tsx      # Main map component
│       ├── MapContainer.test.tsx # Co-located tests
│       ├── MapSkeleton.tsx       # Loading fallback
│       ├── hooks/
│       │   └── useMapState.ts    # Viewport state management
│       └── types.ts              # Map-specific types
├── components/
│   ├── ErrorFallback.tsx         # Error boundary UI
│   ├── Layout.tsx                # App layout wrapper
│   └── Spinner.tsx               # Loading spinner
├── types/
│   └── geo.ts                    # LngLat, BBox types
└── App.tsx                       # Root with QueryClient, ErrorBoundary
```

**Error Boundary + Suspense Pattern:**
```typescript
// App.tsx
<ErrorBoundary fallback={<ErrorFallback />}>
  <QueryClientProvider client={queryClient}>
    <Suspense fallback={<MapSkeleton />}>
      <MapContainer />
    </Suspense>
  </QueryClientProvider>
</ErrorBoundary>
```

### Performance Requirements

- Map initial load < 5 seconds (NFR3)
- Pan/zoom interaction latency < 100ms (NFR4)
- Use Mapbox vector tiles (optimized for web)
- Avoid loading heavy GeoJSON client-side (that comes in Story 3.2 with vector tiles)

### Mapbox Style Options

Recommended styles for property/market visualization:
- `mapbox://styles/mapbox/light-v11` - Light theme (recommended for heat overlays)
- `mapbox://styles/mapbox/dark-v11` - Dark theme
- `mapbox://styles/mapbox/streets-v12` - Standard streets

### References

- [Source: docs/planning-artifacts/prd.md#Functional-Requirements] FR12, FR15
- [Source: docs/planning-artifacts/architecture.md#Frontend-Architecture] State management, Suspense pattern
- [Source: docs/planning-artifacts/architecture.md#Key-Version-Pins] mapbox-gl 3.18.0, react-map-gl 8.x
- [Source: docs/planning-artifacts/epics.md#Story-3.1] Full acceptance criteria
- react-map-gl docs: https://visgl.github.io/react-map-gl/docs/get-started

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

N/A - No debug issues encountered during implementation.

### Completion Notes List

- Created feature-based folder structure at `web/src/features/map/` with hooks/ subdirectory
- Implemented geo types (LngLat, BBox, ViewState) with London-specific constants following GeoJSON [lng, lat] convention
- Set up React Query provider with ErrorBoundary using react-error-boundary package
- Created MapContainer component using react-map-gl v8.x with `/mapbox` subpath export (v8 uses subpath exports)
- Configured London viewport: center [-0.1276, 51.5074], zoom 10, min 9, max 18
- Implemented useMapState hook for viewport state management with smooth transitions
- Added NavigationControl for zoom/compass controls
- Created loading states (Spinner, MapSkeleton) with Suspense boundary
- Implemented graceful Mapbox token missing warning
- Added Vitest testing infrastructure with 12 passing tests
- All tests pass, lint clean, TypeScript compiles without errors

### File List

- `web/src/types/geo.ts` (created) - Geographic types and London constants
- `web/src/features/map/types.ts` (created) - Map-specific types
- `web/src/features/map/MapContainer.tsx` (created) - Main map component
- `web/src/features/map/MapContainer.test.tsx` (created) - 12 unit tests
- `web/src/features/map/MapSkeleton.tsx` (created) - Loading fallback
- `web/src/features/map/hooks/useMapState.ts` (created) - Viewport state hook
- `web/src/components/ErrorFallback.tsx` (created) - Error boundary UI
- `web/src/components/Layout.tsx` (created) - App layout wrapper
- `web/src/components/Spinner.tsx` (created) - Loading spinner
- `web/src/App.tsx` (modified) - QueryClient, ErrorBoundary, Suspense setup
- `web/src/index.css` (modified) - Full-screen map styles, reset
- `web/src/test/setup.tsx` (created) - Vitest setup with mocks
- `web/vite.config.ts` (modified) - Added Vitest configuration
- `web/tsconfig.app.json` (modified) - Added Vitest and jest-dom types
- `web/package.json` (modified) - Added test scripts, react-error-boundary, vitest deps
- `web/.env.example` (modified) - Enhanced documentation for VITE_MAPBOX_TOKEN
- `web/src/App.css` (deleted) - Removed unused placeholder CSS
- `web/src/assets/` (deleted) - Removed unused placeholder assets
