import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { AppProvider } from "../hooks/useAppContext";
import type {
  AiChatResponse,
  AiConversationSummary,
  AiInsightsResponse,
  AnalyticsDashboardResponse,
  DatasetRecord,
  EfficiencyScoreResponse,
  ReportItemResponse,
  ReportListResponse,
  TokenResponse,
  UserProfile,
  WhatIfSimulationResponse,
} from "../interfaces";

vi.mock("react-chartjs-2", () => ({
  Line: () => <div data-testid="mock-line-chart" />,
  Doughnut: () => <div data-testid="mock-doughnut-chart" />,
  Bar: () => <div data-testid="mock-bar-chart" />,
}));

const MOCK_USER: UserProfile = {
  id: 1,
  full_name: "Andrés Montero",
  email: "andres.montero@datavision.energy",
  role: "Gestor Energético",
  is_active: true,
  created_at: "2026-12-01T08:00:00Z",
};

const MOCK_TOKEN: TokenResponse = {
  access_token: "mock-jwt-token-d5",
  token_type: "bearer",
  expires_in_minutes: 1440,
  user: MOCK_USER,
};

const MOCK_DATASET: DatasetRecord = {
  id: 10,
  user_id: 1,
  name: "Planta Norte 2026",
  source_type: "sample",
  row_count: 1200,
  column_count: 12,
  completeness_pct: 100.0,
  status: "analyzed",
  schema_summary: { canonical_columns_matched: ["timestamp", "kwh_consumo", "zona_circuito"] },
  created_at: "2026-12-01T08:10:00Z",
};

const MOCK_DASHBOARD: AnalyticsDashboardResponse = {
  analysis_id: 1,
  dataset_id: 10,
  dataset_name: "Planta Norte 2026",
  version_analyzed: "processed",
  filters_applied: {},
  kpis: {
    total_kwh: 18450.5,
    avg_daily_kwh: 1845.0,
    avg_hourly_kwh: 76.9,
    peak_demand_kw: 98.4,
    peak_timestamp: "2026-11-12T14:00:00",
    peak_zone: "HVAC Central",
    estimated_cost_usd: 3120.75,
    avg_tariff_usd_kwh: 0.169,
    avg_power_factor: 0.92,
    estimated_co2_kg: 3321.0,
    phantom_waste_kwh: 412.6,
    potential_savings_usd: 215.4,
    thermal_correlation_r: 0.78,
    period_delta_pct: -3.2,
    active_anomalies_count: 6,
    critical_anomalies_count: 2,
  },
  trend_series: [
    { date: "2026-11-10", kwh_consumo: 1800, costo_usd: 305 },
    { date: "2026-11-11", kwh_consumo: 1890, costo_usd: 320 },
  ],
  zone_breakdown: [
    {
      zona_circuito: "HVAC Central",
      kwh_consumo: 9200,
      share_pct: 49.9,
      costo_usd: 1620,
      avg_power_factor: 0.89,
      efficiency_tag: "Alto impacto · Revisar desperdicio",
    },
  ],
  tariff_breakdown: [{ franja: "Pico", kwh_consumo: 7200, share_pct: 39.0, costo_usd: 1728 }],
  heatmap: {
    days: ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"],
    time_blocks: ["00–04h", "04–08h", "08–12h", "12–16h", "16–20h", "20–24h"],
    matrix_kwh: Array.from({ length: 7 }, () => [12, 18, 45, 58, 40, 20]),
    hotspot_summary: "Mayor intensidad en Mar 12–16h",
  },
  anomalies: [
    {
      timestamp: "2026-11-12T02:00:00",
      zona_circuito: "HVAC Central",
      kwh_consumo: 62.4,
      demanda_kw: 78.2,
      ocupacion_pct: 0,
      severity: "crítica",
      category: "Consumo fantasma nocturno",
      anomaly_score: -0.21,
      excess_kwh: 48.4,
      estimated_waste_usd: 5.32,
      description: "Carga nocturna inusual con 0% ocupación.",
    },
  ],
  forecast: {
    horizon_days: 7,
    granularity: "daily",
    predicted_total_kwh: 12950,
    predicted_peak_kw: 94.5,
    predicted_peak_timestamp: "2026-11-20T14:00:00",
    peak_alert_message: "Pico proyectado el 20/11 entre 12:00 y 16:00.",
    points: [],
    daily_points: [
      {
        timestamp: "2026-11-19T00:00:00",
        predicted_kwh: 1850,
        lower_kwh: 1720,
        upper_kwh: 1980,
        is_peak_warning: false,
      },
    ],
    cluster_profiles: [],
  },
  model_metrics: {
    anomaly_model: "IsolationForest",
    forecast_model: "GradientBoostingRegressor",
    r2: 0.91,
    mae_kwh: 4.1,
    rmse_kwh: 5.8,
    train_samples: 190,
    validation_samples: 50,
  },
  created_at: "2026-12-01T08:15:00Z",
};

const MOCK_INSIGHTS: AiInsightsResponse = {
  dataset_id: 10,
  provider: "datavision-analytical-engine",
  executive_summary: "Se identificaron 412.6 kWh de consumo fantasma nocturno en HVAC Central.",
  recommendations: [
    {
      priority: 1,
      title: "Programar apagado automático HVAC nocturno",
      description: "Cortar manejadoras entre 00:00 y 05:00 con ocupación 0%.",
      category: "Eliminación de Desperdicio",
      estimated_savings_kwh_month: 412.6,
      estimated_savings_usd_month: 145.2,
      estimated_co2_reduction_kg: 74.3,
    },
  ],
  impact_highlights: {
    monthly_savings_usd: 215.4,
    monthly_savings_kwh: 610.0,
    monthly_co2_reduction_kg: 109.8,
  },
  model_metrics: { r2: 0.91 },
  suggested_questions: ["¿Dónde está el mayor desperdicio nocturno?"],
};

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("Flujo E2E Frontend DataVision Energy", () => {
  const createdReport: ReportItemResponse = {
    id: 55,
    report_code: "RPT-20261209-001",
    dataset_id: 10,
    dataset_name: "Planta Norte 2026",
    title: "Auditoría E2E PDF",
    model_summary: "IsolationForest + GradientBoosting",
    export_format: "pdf",
    sections_included: ["kpis", "zones", "anomalies", "forecast", "ai_recommendations"],
    status: "ready",
    created_at: "2026-12-09T19:25:00Z",
  };

  let reportsList: ReportItemResponse[] = [];

  beforeEach(() => {
    localStorage.clear();
    reportsList = [];

    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
      const url = typeof input === "string" ? input : input.toString();
      const method = (init?.method ?? "GET").toUpperCase();

      if (url.endsWith("/api/v1/auth/login") && method === "POST") {
        return jsonResponse(MOCK_TOKEN);
      }
      if (url.endsWith("/api/v1/auth/me")) {
        return jsonResponse(MOCK_USER);
      }
      if (url.endsWith("/api/v1/datasets/")) {
        return jsonResponse([MOCK_DATASET]);
      }
      if (url.includes("/api/v1/analytics/10/dashboard")) {
        return jsonResponse(MOCK_DASHBOARD);
      }
      if (url.includes("/api/v1/analytics/10/efficiency-score")) {
        const scoreResp: EfficiencyScoreResponse = {
          dataset_id: 10,
          dataset_name: "Planta Norte 2026",
          overall_score: 76.5,
          grade: "B",
          monthly_projected_kwh: 55350,
          monthly_projected_cost_usd: 9362,
          monthly_budget_usd: 3500,
          budget_utilization_pct: 267.5,
          budget_status: "excedido",
          breakdown: [
            { metric: "Control de Carga Nocturna", score: 17.5, max_score: 25, status: "Óptimo" },
          ],
          alerts: [
            {
              level: "critical",
              title: "Presupuesto mensual proyectado excedido",
              detail: "Supera la meta mensual definida.",
            },
          ],
        };
        return jsonResponse(scoreResp);
      }
      if (url.endsWith("/api/v1/analytics/10/simulate") && method === "POST") {
        const simResp: WhatIfSimulationResponse = {
          dataset_id: 10,
          baseline_monthly_kwh: 55350,
          projected_monthly_kwh: 38200,
          saved_monthly_kwh: 17150,
          savings_pct: 31.0,
          baseline_monthly_cost_usd: 9362,
          projected_monthly_cost_usd: 6150,
          saved_monthly_usd: 3212,
          reactive_penalty_avoided_usd: 145,
          annual_savings_usd: 38544,
          co2_avoided_monthly_kg: 6345.5,
          equivalent_trees_planted: 3626,
          payback_months: 5.8,
          roi_3yr_pct: 525.1,
          hourly_profile: [
            { hour_label: "00:00", baseline_kwh: 60, optimized_kwh: 42, solar_offset_kwh: 0 },
            { hour_label: "12:00", baseline_kwh: 95, optimized_kwh: 45, solar_offset_kwh: 40 },
          ],
          levers: [
            {
              lever: "Autogeneración Solar Fotovoltaica",
              saved_kwh_month: 11200,
              saved_usd_month: 1980,
            },
          ],
        };
        return jsonResponse(simResp);
      }
      if (url.endsWith("/api/v1/ai/status")) {
        return jsonResponse({
          active_provider: "datavision-analytical-engine",
          openrouter_configured: false,
          gemini_configured: false,
          default_model: "openrouter/free",
          recommended_models: [
            { id: "openrouter/free", label: "OpenRouter Free Router (Automático)", tier: "free" },
          ],
        });
      }
      if (url.includes("/api/v1/ai/10/insights")) {
        return jsonResponse(MOCK_INSIGHTS);
      }
      if (url.endsWith("/api/v1/ai/10/conversations")) {
        const empty: AiConversationSummary[] = [];
        return jsonResponse(empty);
      }
      if (url.endsWith("/api/v1/ai/10/chat") && method === "POST") {
        const chatResp: AiChatResponse = {
          conversation_id: 7,
          dataset_id: 10,
          provider: "datavision-analytical-engine",
          answer: "El circuito HVAC Central concentra 412.6 kWh de desperdicio nocturno.",
          impact_highlights: MOCK_INSIGHTS.impact_highlights,
          suggested_questions: MOCK_INSIGHTS.suggested_questions,
          messages: [
            {
              role: "user",
              content: "¿Qué circuito desperdicia energía de noche?",
              timestamp: "2026-12-09T19:24:00Z",
            },
            {
              role: "assistant",
              content: "El circuito HVAC Central concentra 412.6 kWh de desperdicio nocturno.",
              timestamp: "2026-12-09T19:24:01Z",
            },
          ],
        };
        return jsonResponse(chatResp);
      }
      if (url.startsWith("/api/v1/reports/") && method === "GET") {
        const listResp: ReportListResponse = {
          total_reports: reportsList.length,
          documented_savings_usd: 215.4,
          last_export_format: reportsList[0]?.export_format ?? null,
          last_export_at: reportsList[0]?.created_at ?? null,
          items: reportsList,
        };
        return jsonResponse(listResp);
      }
      if (url.endsWith("/api/v1/reports/10/generate") && method === "POST") {
        reportsList = [createdReport];
        return jsonResponse(createdReport, 201);
      }

      return jsonResponse({ detail: `Endpoint no mockeado: ${method} ${url}` }, 404);
    });

    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("completa Login y renderiza Dashboard Principal con KPIs y anomalías", async () => {
    render(
      <AppProvider>
        <MemoryRouter initialEntries={["/login"]}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    const submitBtn = await screen.findByRole("button", { name: "Ingresar al Dashboard" });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText("Dashboard Principal")).toBeInTheDocument();
    });
    expect(screen.getByText("Consumo Total")).toBeInTheDocument();
    expect(screen.getByText("Desperdicio Fantasma Nocturno")).toBeInTheDocument();
    expect(screen.getAllByText("HVAC Central").length).toBeGreaterThan(0);
  });

  it("envía una consulta en lenguaje natural en DataVision AI y muestra la respuesta", async () => {
    localStorage.setItem("datavision_energy_jwt", "mock-jwt-token-d5");
    localStorage.setItem("datavision_active_dataset_id", "10");

    render(
      <AppProvider>
        <MemoryRouter initialEntries={["/ai"]}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    const chatInput = await screen.findByPlaceholderText(
      /¿Cuánto ahorro si apago el circuito HVAC fuera de horario\?/i
    );
    expect(screen.getByText(/Motor LLM · OpenRouter AI/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Auditoría" })).toBeInTheDocument();
    fireEvent.change(chatInput, {
      target: { value: "¿Qué circuito desperdicia energía de noche?" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Consultar" }));

    await waitFor(() => {
      expect(
        screen.getByText(/El circuito HVAC Central concentra 412.6 kWh de desperdicio nocturno\./i)
      ).toBeInTheDocument();
    });
  });

  it("genera un informe PDF en Informes e Historial y confirma código RPT", async () => {
    localStorage.setItem("datavision_energy_jwt", "mock-jwt-token-d5");
    localStorage.setItem("datavision_active_dataset_id", "10");

    render(
      <AppProvider>
        <MemoryRouter initialEntries={["/reports"]}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    const generateBtn = await screen.findByRole("button", {
      name: "Generar y guardar informe",
    });
    fireEvent.click(generateBtn);

    await waitFor(() => {
      expect(screen.getByText(/RPT-20261209-001/i)).toBeInTheDocument();
    });
  });

  it("renderiza Simulador What-If & ROI Solar con ahorros y payback calculados", async () => {
    localStorage.setItem("datavision_energy_jwt", "mock-jwt-token-d5");
    localStorage.setItem("datavision_active_dataset_id", "10");

    render(
      <AppProvider>
        <MemoryRouter initialEntries={["/simulator"]}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Ahorro Económico Proyectado")).toBeInTheDocument();
    });
    expect(screen.getByText(/3212\.00\/mes/i)).toBeInTheDocument();
    expect(screen.getByText(/5\.8 meses/i)).toBeInTheDocument();
  });
});
