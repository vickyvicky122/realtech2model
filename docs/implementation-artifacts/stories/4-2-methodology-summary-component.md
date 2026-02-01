# Story 4.2: Methodology Summary Component

Status: review

## Story

As a **user**,
I want **to understand how predictions are generated**,
So that **I can trust the platform's outputs**.

## Acceptance Criteria

1. **AC1**: Given I'm on the application, when I click "How it works" or similar link, then I see a methodology summary explaining the prediction approach
2. **AC2**: Given the methodology page/modal, when I read it, then it explains (in plain language): RCK + XGBoost ensemble approach, what confidence scores mean, what SIR compartments represent, data sources used (Land Registry, etc.)
3. **AC3**: Given the methodology content, when displayed, then it does NOT reveal exact feature weights or proprietary algorithms
4. **AC4**: Given the methodology page, when I'm done reading, then I can easily return to the map

## Tasks / Subtasks

- [x] Task 1: Create Methodology modal component (AC: #1, #2, #3)
  - [x] 1.1: Create `web/src/components/Methodology.tsx` - modal component with methodology content
  - [x] 1.2: Add methodology content sections: Model Overview, Confidence Scores, SIR Compartments, Data Sources
  - [x] 1.3: Ensure content is user-friendly and does not expose proprietary details

- [x] Task 2: Create MethodologyModal wrapper with open/close state (AC: #1, #4)
  - [x] 2.1: Create `web/src/components/MethodologyModal.tsx` - modal container with backdrop and close button
  - [x] 2.2: Add close button (X) and click-outside-to-close functionality
  - [x] 2.3: Add keyboard support (Escape to close)

- [x] Task 3: Add "How it works" trigger button to the UI (AC: #1)
  - [x] 3.1: Create `web/src/components/InfoButton.tsx` - small info/help button component
  - [x] 3.2: Add InfoButton to MapContainer or Layout with "How it works" label
  - [x] 3.3: Wire button click to open MethodologyModal

- [x] Task 4: Style the modal for consistency (AC: #2, #4)
  - [x] 4.1: Apply TailwindCSS styling consistent with existing components
  - [x] 4.2: Ensure modal is responsive (works on mobile)
  - [x] 4.3: Ensure text is readable with proper hierarchy (headings, paragraphs)

- [x] Task 5: Create unit tests (AC: #1-4)
  - [x] 5.1: Create `web/src/components/Methodology.test.tsx` - test content rendering
  - [x] 5.2: Create `web/src/components/MethodologyModal.test.tsx` - test open/close behavior
  - [x] 5.3: Test keyboard accessibility (Escape key closes modal)
  - [x] 5.4: Test that modal can be dismissed by clicking outside

## Dev Notes

### Existing Implementation

The application currently has:
- `web/src/App.tsx` - Main app with QueryClientProvider and MapContainer
- `web/src/components/Layout.tsx` - Simple layout wrapper (currently unused in App.tsx)
- `web/src/features/map/MapContainer.tsx` - Main map component
- No existing methodology or info components

### Technical Requirements

**Modal Component Structure:**
```typescript
// MethodologyModal.tsx
interface MethodologyModalProps {
  isOpen: boolean;
  onClose: () => void;
}
```

**Methodology Content Sections:**
1. **How Predictions Work** - Brief overview of the RCK + XGBoost ensemble
2. **Understanding Confidence** - What 0-1 confidence scores mean
3. **Market Compartments** - S/I/R classification explained
4. **Data Sources** - Land Registry, quarterly updates

**Content Guidelines (AC3):**
- Use plain language accessible to non-technical users
- Explain concepts without revealing implementation details
- No specific feature weights or algorithm parameters
- Focus on "what" and "why", not "how" technically

**Sample Content:**
```markdown
## How Predictions Work
Our predictions combine two complementary approaches:
- **Spatial Analysis**: Accounts for how property values relate to nearby areas
- **Market Factors**: Considers property characteristics and local amenities

## Understanding Confidence
Each prediction includes a confidence score (0-100%):
- **High (70%+)**: Strong data coverage, reliable prediction
- **Medium (50-70%)**: Moderate certainty, use with caution
- **Low (<50%)**: Limited data, treat as rough estimate

## Market Compartments
Areas are classified by market cycle stage:
- **S (Susceptible)**: Stable area, potential for growth
- **I (Infected)**: Active price growth underway
- **R (Recovered)**: Growth cycle complete, stable/cooling

## Data Sources
- Land Registry Price Paid Data (quarterly)
- Local amenity information
- Transport connectivity
```

### Architecture Compliance

- **Location**: `web/src/components/Methodology.tsx`, `web/src/components/MethodologyModal.tsx`
- **Tests**: Co-located with source files (`*.test.tsx`)
- **Naming**: PascalCase for components, camelCase for functions/variables
- **Styling**: TailwindCSS (no custom CSS files)
- **Accessibility**: Keyboard navigation, focus management, ARIA labels

### UI Placement Options

Option 1: Add InfoButton to MapContainer (floating in corner)
Option 2: Add InfoButton to a header bar in Layout
Option 3: Add as icon button next to map legend

Recommended: Option 1 - floating button in map corner (less intrusive, discoverable)

### Dependencies

No new dependencies needed:
- React (useState for modal state)
- TailwindCSS (styling)
- Existing test setup (Vitest + React Testing Library)

### References

- [Source: docs/planning-artifacts/prd.md] FR27: Users can view a summary of the prediction methodology
- [Source: docs/planning-artifacts/architecture.md] Frontend patterns and naming conventions

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- 20 tests pass for Methodology, MethodologyModal, and InfoButton components
- 15 tests pass for MapContainer (no regression)
- TypeScript compiles without errors

### Completion Notes List

- Created `Methodology.tsx` - content component explaining predictions, confidence scores, SIR compartments, and data sources in plain language
- Created `MethodologyModal.tsx` - modal wrapper with backdrop, close button, Escape key support, and click-outside-to-close
- Created `InfoButton.tsx` - "How it works" trigger button with info icon
- Integrated InfoButton and MethodologyModal into MapContainer.tsx
- All content uses plain language without revealing proprietary algorithm details (no XGBoost, feature weights, etc.)
- Modal is fully accessible with ARIA attributes, focus management, and keyboard support
- Responsive design using TailwindCSS

### File List

- `web/src/components/Methodology.tsx` (created) - Methodology content component
- `web/src/components/MethodologyModal.tsx` (created) - Modal wrapper with open/close functionality
- `web/src/components/InfoButton.tsx` (created) - Trigger button component
- `web/src/components/Methodology.test.tsx` (created) - 6 tests for content rendering
- `web/src/components/MethodologyModal.test.tsx` (created) - 10 tests for modal behavior
- `web/src/components/InfoButton.test.tsx` (created) - 4 tests for button
- `web/src/features/map/MapContainer.tsx` (modified) - Added InfoButton and MethodologyModal integration
