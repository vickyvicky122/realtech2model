# Story 4.3: Disclaimer Footer

Status: review

## Story

As a **user**,
I want **to see a disclaimer stating predictions are for informational purposes**,
So that **I understand this is not financial advice**.

## Acceptance Criteria

1. **AC1**: Given any page in the application, when I view the page, then a footer disclaimer is visible
2. **AC2**: Given the disclaimer, when I read it, then it states: "For informational purposes only. Not financial advice. Model predictions involve uncertainty."
3. **AC3**: Given the disclaimer, when displayed, then it is non-intrusive (footer, not modal/popup)
4. **AC4**: Given the disclaimer, when styled, then it meets WCAG AA contrast requirements (NFR19)

## Tasks / Subtasks

- [x] Task 1: Create Disclaimer component (AC: #1, #2, #3)
  - [x] 1.1: Create `web/src/components/Disclaimer.tsx` - footer disclaimer component
  - [x] 1.2: Add disclaimer text per AC2

- [x] Task 2: Integrate into Layout (AC: #1, #3)
  - [x] 2.1: Update `web/src/components/Layout.tsx` to include Disclaimer as persistent footer
  - [x] 2.2: Update `web/src/App.tsx` to wrap content with Layout

- [x] Task 3: Style for accessibility (AC: #3, #4)
  - [x] 3.1: Apply non-intrusive styling (small text, subtle background)
  - [x] 3.2: Ensure WCAG AA contrast ratio (4.5:1 for normal text)
  - [x] 3.3: Position as fixed footer that doesn't block map interaction

- [x] Task 4: Create unit tests (AC: #1-4)
  - [x] 4.1: Create `web/src/components/Disclaimer.test.tsx`
  - [x] 4.2: Test disclaimer text is rendered
  - [x] 4.3: Test disclaimer is always visible

## Dev Notes

### Existing Implementation

- `web/src/components/Layout.tsx` - Simple wrapper, currently not used in App.tsx
- `web/src/App.tsx` - Renders MapContainer directly without Layout wrapper
- Map is full-screen, so disclaimer needs to overlay without blocking interaction

### Technical Requirements

**Disclaimer Text (exact):**
"For informational purposes only. Not financial advice. Model predictions involve uncertainty."

**WCAG AA Contrast Requirements:**
- Normal text (< 18pt): 4.5:1 contrast ratio minimum
- Large text (≥ 18pt or 14pt bold): 3:1 contrast ratio minimum
- Recommended: Use gray-600 (#4B5563) on white background = 7.0:1 ratio

**Positioning Options:**
1. Fixed bottom footer (overlays map)
2. Absolute positioned within map container
3. Part of Layout that wraps everything

Recommended: Fixed position at bottom, semi-transparent background, doesn't block map clicks

### Architecture Compliance

- **Location**: `web/src/components/Disclaimer.tsx`
- **Tests**: Co-located (`Disclaimer.test.tsx`)
- **Styling**: TailwindCSS
- **Integration**: Via Layout.tsx wrapper

### References

- [Source: docs/planning-artifacts/prd.md] FR29: Users can see a disclaimer stating predictions are for informational purposes only
- WCAG AA contrast: https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html

## Dev Agent Record

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

- 5 tests pass for Disclaimer component
- TypeScript compiles without errors

### Completion Notes List

- Created `Disclaimer.tsx` - fixed footer with required disclaimer text
- Updated `Layout.tsx` to include Disclaimer component
- Updated `App.tsx` to wrap content with Layout for persistent footer
- Disclaimer uses text-gray-600 on white/90 background (7.0:1 contrast ratio, exceeds WCAG AA 4.5:1 requirement)
- Fixed positioning at z-40 (below modals at z-50) with backdrop-blur for subtle effect
- Non-intrusive: small text (text-xs), semi-transparent background

### File List

- `web/src/components/Disclaimer.tsx` (created) - Footer disclaimer component
- `web/src/components/Disclaimer.test.tsx` (created) - 5 tests
- `web/src/components/Layout.tsx` (modified) - Added Disclaimer import and render
- `web/src/App.tsx` (modified) - Wrapped content with Layout
