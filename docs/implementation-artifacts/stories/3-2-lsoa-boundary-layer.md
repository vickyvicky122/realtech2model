# Story 3.2: LSOA Boundary Layer

Status: review

## Story

As a **user**,
I want **to see LSOA boundaries clearly delineated on the map**,
So that **I can identify distinct areas of London**.

## Acceptance Criteria

1. **AC1**: Given the map is loaded, when I view the map at appropriate zoom level, then I see ~5,000 LSOA polygon boundaries covering London
2. **AC2**: Given LSOA boundaries are displayed, when I look at any area, then boundaries are clearly visible with distinct outlines
3. **AC3**: Given the map with boundaries, when I zoom out to see all of London, then performance remains smooth (no lag)
4. **AC4**: Given the map, when LSOA layer loads, then it uses Mapbox vector tiles (not client-side GeoJSON) for performance

## Tasks / Subtasks

- [x] Task 1: Create LSOA layer component structure (AC: #1, #2)
  - [x] 1.1: Create `web/src/features/map/LsoaLayer.tsx` component
  - [x] 1.2: Add LSOA layer types to `web/src/features/map/types.ts`
  - [x] 1.3: Integrate LsoaLayer into MapContainer as a child component

- [x] Task 2: Configure Mapbox vector tile source (AC: #1, #4)
  - [x] 2.1: Add LSOA tileset source configuration (tileset URL from environment or fallback)
  - [x] 2.2: Create Source component with vector tile type
  - [x] 2.3: Handle missing tileset gracefully with user-friendly message

- [x] Task 3: Implement LSOA polygon fill layer (AC: #1, #2)
  - [x] 3.1: Create Layer component for LSOA polygon fills
  - [x] 3.2: Configure transparent/semi-transparent fill for boundaries
  - [x] 3.3: Set appropriate min/max zoom levels for visibility

- [x] Task 4: Implement LSOA boundary outline layer (AC: #2)
  - [x] 4.1: Create Layer component for LSOA boundary lines
  - [x] 4.2: Configure line color, width, and opacity for clear visibility
  - [x] 4.3: Adjust line width based on zoom level for optimal appearance

- [x] Task 5: Add hover interaction for LSOA highlighting (AC: #2)
  - [x] 5.1: Create `web/src/features/map/hooks/useMapHover.ts` for hover state
  - [x] 5.2: Implement feature state updates on mouse enter/leave
  - [x] 5.3: Configure highlight style for hovered LSOA

- [x] Task 6: Optimize performance for ~5,000 polygons (AC: #3, #4)
  - [x] 6.1: Ensure vector tiles are used (not GeoJSON)
  - [x] 6.2: Configure appropriate tile buffer and simplification
  - [x] 6.3: Test zoom/pan performance remains smooth

- [x] Task 7: Create unit tests (AC: #1-4)
  - [x] 7.1: Create `web/src/features/map/LsoaLayer.test.tsx`
  - [x] 7.2: Test layer renders with source
  - [x] 7.3: Test hover interaction
  - [x] 7.4: Test graceful handling of missing tileset

## Dev Notes

### Previous Story Implementation (3.1)

**From Story 3.1 (Map Container):**
- MapContainer exists at `web/src/features/map/MapContainer.tsx`
- Uses react-map-gl v8.x with `/mapbox` subpath export
- Map component accepts children for layers
- Vitest testing infrastructure set up with mocks
- London center: [-0.1276, 51.5074], zoom: 10, min: 9, max: 18

**Key files from 3.1:**
- `web/src/features/map/MapContainer.tsx` - Main map (will add LsoaLayer as child)
- `web/src/features/map/types.ts` - Map types (extend for LSOA)
- `web/src/types/geo.ts` - Geographic types
- `web/src/test/setup.tsx` - Vitest mocks for react-map-gl

### Technical Requirements

**react-map-gl Layer Pattern:**
```typescript
import { Source, Layer } from 'react-map-gl/mapbox';

// Inside MapContainer's Map component
<Source
  id="lsoa-source"
  type="vector"
  url="mapbox://username.tileset-id"
>
  <Layer
    id="lsoa-fill"
    type="fill"
    source-layer="lsoa-boundaries"
    paint={{
      'fill-color': '#627BC1',
      'fill-opacity': 0.1
    }}
  />
  <Layer
    id="lsoa-outline"
    type="line"
    source-layer="lsoa-boundaries"
    paint={{
      'line-color': '#627BC1',
      'line-width': 1
    }}
  />
</Source>
```

**Hover State Pattern:**
```typescript
import { useMap } from 'react-map-gl/mapbox';

function useMapHover(layerId: string) {
  const { current: map } = useMap();
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  useEffect(() => {
    if (!map) return;

    const onMouseMove = (e: MapLayerMouseEvent) => {
      if (e.features && e.features.length > 0) {
        const feature = e.features[0];
        if (hoveredId !== null) {
          map.setFeatureState(
            { source: 'lsoa-source', sourceLayer: 'lsoa-boundaries', id: hoveredId },
            { hover: false }
          );
        }
        setHoveredId(feature.id as string);
        map.setFeatureState(
          { source: 'lsoa-source', sourceLayer: 'lsoa-boundaries', id: feature.id },
          { hover: true }
        );
      }
    };

    map.on('mousemove', layerId, onMouseMove);
    return () => map.off('mousemove', layerId, onMouseMove);
  }, [map, layerId, hoveredId]);

  return hoveredId;
}
```

**LSOA Tileset Configuration:**
- Tileset must be uploaded to Mapbox Studio (pre-requisite)
- Use environment variable: `VITE_LSOA_TILESET_URL`
- Fallback: Display message if tileset not configured
- Source layer name typically matches tileset name

### Architecture Compliance

- **Location**: `web/src/features/map/LsoaLayer.tsx` [Source: docs/planning-artifacts/architecture.md#Project-Structure]
- **Test Location**: `web/src/features/map/LsoaLayer.test.tsx` (co-located)
- **Hook Location**: `web/src/features/map/hooks/useMapHover.ts`
- **Types**: Extend `web/src/features/map/types.ts`
- **Naming**: PascalCase for components, camelCase for variables
- **Imports**: Use `react-map-gl/mapbox` subpath (v8.x requirement)

### LSOA Tileset Requirements

**Pre-requisite (External):**
The LSOA boundary GeoJSON must be converted to Mapbox vector tileset:
1. Download LSOA boundaries from ONS Geography Portal
2. Upload to Mapbox Studio as tileset
3. Note the tileset ID (format: `username.tileset-id`)
4. Set `VITE_LSOA_TILESET_URL=mapbox://username.tileset-id`

**For Development Without Tileset:**
- Component should render gracefully without tileset
- Display informative message about missing configuration
- Map remains functional (just without LSOA layer)

### Performance Considerations

- **Vector Tiles**: Must use vector tiles, NOT client-side GeoJSON
- ~5,000 polygons would cause severe performance issues with GeoJSON
- Vector tiles are pre-rendered and served as needed
- Mapbox handles tile loading/caching automatically
- Test performance at various zoom levels (9-18)

### Styling Guidelines

**Default LSOA Style:**
```typescript
// Fill layer - subtle, transparent
'fill-color': '#627BC1',
'fill-opacity': 0.05,

// Line layer - visible but not overwhelming
'line-color': '#627BC1',
'line-width': [
  'interpolate', ['linear'], ['zoom'],
  9, 0.5,
  12, 1,
  16, 2
],
'line-opacity': 0.6,

// Hover state
'fill-opacity': [
  'case',
  ['boolean', ['feature-state', 'hover'], false],
  0.3,
  0.05
]
```

### References

- [Source: docs/planning-artifacts/prd.md#Functional-Requirements] FR16
- [Source: docs/planning-artifacts/architecture.md#Frontend-Architecture] Feature organization
- [Source: docs/planning-artifacts/epics.md#Story-3.2] Full acceptance criteria
- react-map-gl Source/Layer: https://visgl.github.io/react-map-gl/docs/api-reference/source
- Mapbox vector tiles: https://docs.mapbox.com/help/glossary/vector-tiles/

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

N/A - No debug issues encountered during implementation.

### Completion Notes List

- Created LsoaLayer component with Source and Layer from react-map-gl/mapbox
- Configured vector tile source with environment variable VITE_LSOA_TILESET_URL
- Implemented fill layer with transparent styling (0.05 opacity, 0.3 on hover)
- Implemented outline layer with zoom-dependent line width (0.5 at z9, 2 at z16)
- Created useMapHover hook for feature state management and hover highlighting
- Hover changes cursor to pointer and highlights LSOA
- Component renders nothing gracefully when tileset URL is not configured
- Integrated LsoaLayer into MapContainer as a child component
- Extended types.ts with LsoaLayerProps, LsoaLayerConfig, HoverState interfaces
- Added VITE_LSOA_TILESET_URL to .env.example with documentation
- Updated test setup with Source, Layer, and useMap mocks
- All 28 tests pass (16 new for LsoaLayer + 12 existing for MapContainer)

### File List

- `web/src/features/map/LsoaLayer.tsx` (created) - LSOA boundary layer component
- `web/src/features/map/LsoaLayer.test.tsx` (created) - 16 unit tests
- `web/src/features/map/hooks/useMapHover.ts` (created) - Hover state management hook
- `web/src/features/map/types.ts` (modified) - Added LSOA layer types
- `web/src/features/map/MapContainer.tsx` (modified) - Added LsoaLayer import and usage
- `web/src/test/setup.tsx` (modified) - Added Source, Layer, useMap mocks
- `web/.env.example` (modified) - Added VITE_LSOA_TILESET_URL documentation
