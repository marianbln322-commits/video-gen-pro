export type DecimalValue = string | number;
export type EventWindow = "today" | "next_24h";

export interface DashboardData {
  upcoming_events: number;
  active_opportunities: number;
  sports: number;
  competitions: number;
  bookmakers: number;
  latest_provider_update: string | null;
  provider_status: string;
}

export interface EventSummary {
  id: string;
  sport: string;
  competition: string;
  name: string;
  starts_at: string;
  status: string;
  mapping_confidence: DecimalValue;
  bookmaker_count: number;
  market_types: string[];
  last_update: string | null;
}

export interface OddsSelection {
  bookmaker: string;
  selection_id: string;
  selection: string;
  selection_key: string;
  decimal_odds: DecimalValue;
  suspended: boolean;
  provider_timestamp: string;
  last_seen_at: string;
}

export interface Market {
  id: string;
  bookmaker: string;
  market_type: string;
  period: string;
  settlement_scope: string;
  line: DecimalValue | null;
  metadata: Record<string, unknown>;
  selections: OddsSelection[];
}

export interface EventDetail extends EventSummary {
  providers: string[];
  metadata: Record<string, unknown>;
  markets: Market[];
}

export interface Opportunity {
  id: string;
  event_id: string;
  event: string;
  sport: string;
  competition: string;
  starts_at: string;
  bookmaker: string;
  market_type: string;
  selection: string;
  decimal_odds: DecimalValue;
  consensus_probability: DecimalValue;
  expected_value: DecimalValue;
  edge: DecimalValue;
  score: DecimalValue;
  score_components: Record<string, unknown>;
  review_required: boolean;
  last_seen_at: string;
}

export interface ProviderStatus {
  provider: string;
  status: string;
  last_attempt_at: string | null;
  last_success_at: string | null;
  last_payload_at: string | null;
  next_due_at: string | null;
  consecutive_failures: number;
  latency_ms: number | null;
  quota_remaining: number | null;
  quota_reset_at: string | null;
}

export interface SportCoverage {
  sport: string;
  events: number;
  competitions: number;
  supported_markets: string[];
  persisted_markets: string[];
  coverage_percentage: number;
}

export interface ProviderCapabilities {
  provider?: string;
  sports?: Record<string, string[]>;
  periods?: string[];
  settlement_scopes?: string[];
  supports_live?: boolean;
  supports_historical?: boolean;
  supports_player_props?: boolean;
  supports_multiple_regions?: boolean;
  quota_requests?: number | null;
  quota_window_seconds?: number | null;
  unsupported_features?: string[];
  [key: string]: unknown;
}

export interface ProviderCoverage {
  provider: string;
  synthetic_data: boolean;
  bookmaker_availability_claimed: boolean;
  books: number;
  bookmakers: string[];
  sports: number;
  competitions: number;
  competition_names: string[];
  events: number;
  markets: number;
  market_types: string[];
  last_update: string | null;
  coverage_percentage: number;
  sport_coverage: SportCoverage[];
  capabilities: ProviderCapabilities;
  unsupported_features: string[];
}

export type ApiResult<T> =
  | { ok: true; data: T; source: string }
  | { ok: false; error: string; status?: number; source: string };
