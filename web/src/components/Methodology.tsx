/**
 * Methodology content component
 * Explains how predictions work in plain language
 */

export function Methodology() {
  return (
    <div className="space-y-6 text-gray-700">
      <section>
        <h3 className="mb-2 text-lg font-semibold text-gray-900">
          How Predictions Work
        </h3>
        <p className="text-sm leading-relaxed">
          Our predictions combine two complementary approaches to estimate
          property values:
        </p>
        <ul className="mt-2 list-inside list-disc space-y-1 text-sm">
          <li>
            <strong>Spatial Analysis</strong>: Accounts for how property values
            relate to nearby areas and local market conditions
          </li>
          <li>
            <strong>Market Factors</strong>: Considers property characteristics,
            local amenities, and transport connectivity
          </li>
        </ul>
      </section>

      <section>
        <h3 className="mb-2 text-lg font-semibold text-gray-900">
          Understanding Confidence
        </h3>
        <p className="text-sm leading-relaxed">
          Each prediction includes a confidence score (0-100%) indicating how
          reliable the estimate is:
        </p>
        <ul className="mt-2 list-inside list-disc space-y-1 text-sm">
          <li>
            <strong>High (70%+)</strong>: Strong data coverage in this area,
            reliable prediction
          </li>
          <li>
            <strong>Medium (50-70%)</strong>: Moderate certainty, use with
            caution
          </li>
          <li>
            <strong>Low (&lt;50%)</strong>: Limited data available, treat as a
            rough estimate
          </li>
        </ul>
      </section>

      <section>
        <h3 className="mb-2 text-lg font-semibold text-gray-900">
          Market Compartments (S/I/R)
        </h3>
        <p className="text-sm leading-relaxed">
          Areas are classified by their stage in the market cycle:
        </p>
        <ul className="mt-2 list-inside list-disc space-y-1 text-sm">
          <li>
            <strong>S (Susceptible)</strong>: Stable area with potential for
            future growth
          </li>
          <li>
            <strong>I (Infected)</strong>: Active price growth currently
            underway
          </li>
          <li>
            <strong>R (Recovered)</strong>: Growth cycle complete, market
            stabilizing or cooling
          </li>
        </ul>
      </section>

      <section>
        <h3 className="mb-2 text-lg font-semibold text-gray-900">Data Sources</h3>
        <p className="text-sm leading-relaxed">
          Predictions are based on publicly available data:
        </p>
        <ul className="mt-2 list-inside list-disc space-y-1 text-sm">
          <li>
            <strong>Land Registry</strong>: Price Paid Data updated quarterly
          </li>
          <li>
            <strong>Amenities</strong>: Local shops, services, and facilities
          </li>
          <li>
            <strong>Transport</strong>: Proximity to tube stations and
            connectivity
          </li>
        </ul>
      </section>
    </div>
  );
}
