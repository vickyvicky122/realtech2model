/**
 * API response types matching backend schema
 * These types mirror the Pydantic models in the FastAPI backend
 */

/** Investment signal enum values */
export type InvestmentSignal = 'STRONG_BUY' | 'BUY' | 'HOLD' | 'AVOID' | 'SELL' | 'FILTERED';

/** SIR compartment classification */
export type SirCompartment = 'S' | 'I' | 'R';

/** Prediction response from /predict endpoint */
export interface PredictionResponse {
  lsoa_code: string;
  predicted_price: number;
  confidence_interval: [number, number];
  confidence: number;
}

/** LSOA summary response from /lsoa/{code} endpoint */
export interface LsoaSummaryResponse {
  lsoa_code: string;
  predicted_price: number;
  confidence_interval: [number, number];
  confidence: number;
  compartment: SirCompartment;
  transition_prob: number;
  yield_pct: number;
  anomaly_score: number;
  signal: InvestmentSignal;
  signal_reason: string;
}

/** Health check response from /health endpoint */
export interface HealthResponse {
  status: 'healthy' | 'degraded';
  model_loaded: boolean;
}

/** Standard API error response */
export interface ApiErrorResponse {
  error: string;
  code: string;
  details?: Record<string, unknown>;
}
