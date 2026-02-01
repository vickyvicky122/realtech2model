/**
 * LSOA feature types
 * Types for LSOA detail panel and summary data
 */

import type { InvestmentSignal } from '../map/types';

/** SIR compartment classification */
export type Compartment = 'S' | 'I' | 'R';

/**
 * LSOA summary response from /lsoa/{code} endpoint
 * Contains all metrics for a single LSOA
 */
export interface LsoaSummaryResponse {
  /** LSOA code identifier */
  lsoa_code: string;
  /** Predicted property price in GBP */
  predicted_price: number;
  /** 80% confidence interval [lower, upper] in GBP */
  confidence_interval: [number, number];
  /** Confidence score from 0 (low) to 1 (high) */
  confidence: number;
  /** SIR compartment: S (Susceptible), I (Infected), R (Recovered) */
  compartment: Compartment;
  /** S→I transition probability (0-1) */
  transition_prob: number;
  /** Estimated rental yield as percentage */
  yield_pct: number;
  /** Deviation between actual and predicted prices (negative = undervalued) */
  anomaly_score: number;
  /** Investment signal recommendation */
  signal: InvestmentSignal;
  /** Explanation for the investment signal */
  signal_reason: string;
}

/** Props for LsoaDetail component */
export interface LsoaDetailProps {
  /** LSOA code to display details for */
  lsoaCode: string;
  /** Callback when panel is closed */
  onClose: () => void;
}

/** Props for CompartmentIndicator component */
export interface CompartmentIndicatorProps {
  /** SIR compartment classification */
  compartment: Compartment;
}

/** Props for SignalBadge component */
export interface SignalBadgeProps {
  /** Investment signal */
  signal: InvestmentSignal;
}

/** Props for ConfidenceBar component */
export interface ConfidenceBarProps {
  /** Confidence score (0-1) */
  confidence: number;
}

/** Props for MetricRow component */
export interface MetricRowProps {
  /** Label for the metric */
  label: string;
  /** Formatted value to display */
  value: string;
}

/** Compartment display information */
export interface CompartmentInfo {
  /** Background color class */
  color: string;
  /** Short label */
  label: string;
  /** Tooltip description */
  tooltip: string;
}

/** Signal display styling */
export interface SignalStyle {
  /** Background color class */
  bg: string;
  /** Text color class */
  text: string;
  /** Display label */
  label: string;
}
