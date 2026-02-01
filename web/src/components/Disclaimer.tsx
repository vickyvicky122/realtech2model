/**
 * Disclaimer footer component
 * Displays legal disclaimer about predictions being for informational purposes
 * Meets WCAG AA contrast requirements
 */

export function Disclaimer() {
  return (
    <footer
      className="pointer-events-none fixed bottom-0 left-0 right-0 z-40 bg-white/90 px-4 py-2 text-center text-xs text-gray-600 backdrop-blur-sm"
      role="contentinfo"
    >
      <p>
        For informational purposes only. Not financial advice. Model predictions
        involve uncertainty.
      </p>
    </footer>
  );
}
