export interface UserProfile {
  id: number;
  full_name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: UserProfile;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
  role?: string;
}

export interface PasswordRecoverResponse {
  message: string;
  dev_reset_token: string | null;
}

export interface MessageResponse {
  message: string;
}

export interface ColumnSchemaInfo {
  name: string;
  dtype: string;
  semantic_type: "datetime" | "numeric" | "categorical";
  non_null_count: number;
  null_count: number;
  null_pct: number;
  sample_values: unknown[];
}

export interface DatasetSchemaSummary {
  total_cells: number;
  missing_cells: number;
  duplicate_rows: number;
  outlier_cells: number;
  canonical_columns_matched: string[];
  canonical_columns_missing: string[];
  columns: ColumnSchemaInfo[];
  external_enrichment?: Record<string, unknown> | null;
}

export interface DatasetRecord {
  id: number;
  user_id: number;
  name: string;
  source_type: string;
  row_count: number;
  column_count: number;
  completeness_pct: number;
  status: string;
  schema_summary: DatasetSchemaSummary | Record<string, unknown>;
  created_at: string;
}

export type TabularRow = Record<string, string | number | boolean | null>;

export interface DatasetPreviewResponse {
  dataset_id: number;
  version_used: "raw" | "processed";
  total_rows: number;
  offset: number;
  limit: number;
  columns: string[];
  rows: TabularRow[];
}

export interface DatasetUploadResponse {
  dataset: DatasetRecord;
  preview: TabularRow[];
}

export interface ExternalSyncRequest {
  latitude: number;
  longitude: number;
  sync_weather: boolean;
  enrich_tariffs: boolean;
}

export interface ExternalSyncResponse {
  dataset: DatasetRecord;
  weather_source: string;
  weather_nulls_filled: number;
  tariffs_updated: boolean;
  message: string;
}

export interface VariableProfileItem {
  name: string;
  dtype: string;
  semantic_type: "datetime" | "numeric" | "categorical";
  null_count: number;
  null_pct: number;
  unique_count: number;
  mean: number | null;
  std: number | null;
  min: number | null;
  median: number | null;
  max: number | null;
  outlier_count: number;
  range_or_top: string;
  quality_status: string;
}

export interface DatasetProfileResponse {
  dataset_id: number;
  name: string;
  status: string;
  version_profiled: "raw" | "processed";
  row_count: number;
  column_count: number;
  completeness_pct: number;
  missing_cells_total: number;
  duplicate_rows: number;
  outlier_cells_total: number;
  variables: VariableProfileItem[];
}

export interface CleaningOptionsRequest {
  impute_missing: boolean;
  numeric_imputation: "interpolate" | "median" | "mean";
  remove_duplicates: boolean;
  handle_outliers: boolean;
  iqr_multiplier: number;
  normalize_timestamps_and_tariffs: boolean;
  prepare_ml_features: boolean;
}

export interface CleaningJobSummary {
  id: number;
  dataset_id: number;
  rules_applied: Record<string, unknown>;
  missing_filled_count: number;
  duplicates_removed: number;
  outliers_handled: number;
  completeness_after: number;
  status: string;
  created_at: string;
}

export interface CleaningExecutionResponse {
  job: CleaningJobSummary;
  rows_before: number;
  rows_after: number;
  completeness_before: number;
  completeness_after: number;
  columns_added: string[];
  preview_after: TabularRow[];
}

export interface EnergyKpis {
  total_kwh: number;
  avg_daily_kwh: number;
  avg_hourly_kwh: number;
  peak_demand_kw: number;
  peak_timestamp: string | null;
  peak_zone: string | null;
  estimated_cost_usd: number;
  avg_tariff_usd_kwh: number;
  avg_power_factor: number | null;
  estimated_co2_kg: number;
  phantom_waste_kwh: number;
  potential_savings_usd: number;
  thermal_correlation_r: number | null;
  period_delta_pct: number;
  active_anomalies_count: number;
  critical_anomalies_count: number;
}

export interface TrendSeriesPoint {
  date: string;
  kwh_consumo: number;
  costo_usd: number;
  temperatura_c?: number | null;
  demanda_kw?: number | null;
}

export interface ZoneBreakdownItem {
  zona_circuito: string;
  kwh_consumo: number;
  share_pct: number;
  costo_usd: number;
  avg_power_factor: number | null;
  efficiency_tag: string;
}

export interface TariffBreakdownItem {
  franja: string;
  kwh_consumo: number;
  share_pct: number;
  costo_usd: number;
}

export interface AnomalyItem {
  timestamp: string;
  zona_circuito: string;
  kwh_consumo: number;
  demanda_kw: number | null;
  ocupacion_pct: number | null;
  severity: "crítica" | "advertencia";
  category: string;
  anomaly_score: number;
  excess_kwh: number;
  estimated_waste_usd: number;
  description: string;
}

export interface ForecastPoint {
  timestamp: string;
  predicted_kwh: number;
  lower_kwh: number;
  upper_kwh: number;
  is_peak_warning: boolean;
}

export interface ClusterProfileItem {
  cluster_id?: number;
  label?: string;
  days_count?: number;
  avg_daily_kwh?: number;
}

export interface ForecastSummary {
  horizon_days: number;
  granularity: string;
  predicted_total_kwh: number;
  predicted_peak_kw: number;
  predicted_peak_timestamp: string | null;
  peak_alert_message: string;
  points: ForecastPoint[];
  daily_points: ForecastPoint[];
  cluster_profiles: ClusterProfileItem[];
}

export interface HeatmapPayload {
  days: string[];
  time_blocks: string[];
  matrix_kwh: number[][];
  hotspot_summary: string;
}

export interface ModelMetrics {
  anomaly_model: string;
  forecast_model: string;
  r2: number | null;
  mae_kwh: number | null;
  rmse_kwh: number | null;
  train_samples: number;
  validation_samples: number;
}

export interface AnalyticsDashboardResponse {
  analysis_id: number;
  dataset_id: number;
  dataset_name: string;
  version_analyzed: string;
  filters_applied: Record<string, string | null>;
  kpis: EnergyKpis;
  trend_series: TrendSeriesPoint[];
  zone_breakdown: ZoneBreakdownItem[];
  tariff_breakdown: TariffBreakdownItem[];
  heatmap: HeatmapPayload;
  anomalies: AnomalyItem[];
  forecast: ForecastSummary;
  model_metrics: ModelMetrics;
  created_at: string;
}

export interface AnalyticsFilterParams {
  horizon_days?: number;
  start_date?: string;
  end_date?: string;
  sede_id?: string;
  zona_circuito?: string;
  franja_tarifaria?: string;
}

export type AiAnalysisMode = "general" | "audit" | "savings" | "forecast" | "executive";

export interface AiModelOption {
  id: string;
  label: string;
  tier: "free" | "pro";
}

export interface AiStatusResponse {
  active_provider: string;
  openrouter_configured: boolean;
  gemini_configured: boolean;
  default_model: string;
  recommended_models: AiModelOption[];
}

export interface AiConnectionTestResponse {
  connected: boolean;
  provider: string;
  model_used: string;
  latency_ms: number;
  message: string;
}

export interface AiRuntimeConfig {
  openRouterKey?: string;
  model?: string;
}

export interface AiRecommendationItem {
  priority: number;
  title: string;
  description: string;
  category: string;
  estimated_savings_kwh_month: number;
  estimated_savings_usd_month: number;
  estimated_co2_reduction_kg: number;
}

export interface AiImpactHighlights {
  monthly_savings_usd: number;
  monthly_savings_kwh: number;
  monthly_co2_reduction_kg: number;
}

export interface AiInsightsResponse {
  dataset_id: number;
  provider: string;
  executive_summary: string;
  recommendations: AiRecommendationItem[];
  impact_highlights: AiImpactHighlights;
  model_metrics: Partial<ModelMetrics>;
  suggested_questions: string[];
}

export interface AiChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp: string;
}

export interface AiChatResponse {
  conversation_id: number;
  dataset_id: number;
  provider: string;
  answer: string;
  impact_highlights: AiImpactHighlights;
  suggested_questions: string[];
  messages: AiChatMessage[];
}

export interface AiConversationSummary {
  id: number;
  dataset_id: number;
  title: string;
  message_count: number;
  created_at: string;
}

export type ReportExportFormat = "pdf" | "xlsx" | "csv" | "json";

export interface ReportCreateRequest {
  title?: string;
  export_format: ReportExportFormat;
  sections_included: string[];
}

export interface ReportItemResponse {
  id: number;
  report_code: string;
  dataset_id: number;
  dataset_name: string;
  title: string;
  model_summary: string;
  export_format: string;
  sections_included: string[];
  status: string;
  created_at: string;
}

export interface ReportListResponse {
  total_reports: number;
  documented_savings_usd: number;
  last_export_format: string | null;
  last_export_at: string | null;
  items: ReportItemResponse[];
}

export interface EfficiencyBreakdownItem {
  metric: string;
  score: number;
  max_score: number;
  status: string;
}

export interface BudgetAlertItem {
  level: "ok" | "warning" | "critical";
  title: string;
  detail: string;
}

export interface EfficiencyScoreResponse {
  dataset_id: number;
  dataset_name: string;
  overall_score: number;
  grade: "A" | "B" | "C" | "D";
  monthly_projected_kwh: number;
  monthly_projected_cost_usd: number;
  monthly_budget_usd: number;
  budget_utilization_pct: number;
  budget_status: "dentro_presupuesto" | "riesgo" | "excedido";
  breakdown: EfficiencyBreakdownItem[];
  alerts: BudgetAlertItem[];
}

export interface WhatIfSimulationRequest {
  night_hvac_reduction_pct: number;
  peak_load_shift_pct: number;
  solar_pv_capacity_kwp: number;
  target_power_factor: number;
  capex_investment_usd: number;
}

export interface HourlySimulationPoint {
  hour_label: string;
  baseline_kwh: number;
  optimized_kwh: number;
  solar_offset_kwh: number;
}

export interface SimulationLeverImpact {
  lever: string;
  saved_kwh_month: number;
  saved_usd_month: number;
}

export interface WhatIfSimulationResponse {
  dataset_id: number;
  baseline_monthly_kwh: number;
  projected_monthly_kwh: number;
  saved_monthly_kwh: number;
  savings_pct: number;
  baseline_monthly_cost_usd: number;
  projected_monthly_cost_usd: number;
  saved_monthly_usd: number;
  reactive_penalty_avoided_usd: number;
  annual_savings_usd: number;
  co2_avoided_monthly_kg: number;
  equivalent_trees_planted: intOrNumber;
  payback_months: number | null;
  roi_3yr_pct: number;
  hourly_profile: HourlySimulationPoint[];
  levers: SimulationLeverImpact[];
}

type intOrNumber = number;

export interface ZoneComparisonRow {
  zona_circuito: string;
  dataset_a_kwh: number;
  dataset_b_kwh: number;
  delta_pct: number;
}

export interface DatasetComparisonResponse {
  dataset_a_id: number;
  dataset_a_name: string;
  dataset_b_id: number;
  dataset_b_name: string;
  kpis_a: EnergyKpis;
  kpis_b: EnergyKpis;
  kwh_delta_pct: number;
  cost_delta_pct: number;
  peak_kw_delta_pct: number;
  phantom_waste_delta_pct: number;
  efficiency_winner: string;
  executive_verdict: string;
  zone_comparison: ZoneComparisonRow[];
}
