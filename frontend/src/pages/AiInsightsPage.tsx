import { useEffect, useState, type FormEvent } from "react";
import {
  Bot,
  Check,
  Copy,
  ExternalLink,
  KeyRound,
  Leaf,
  MessageSquare,
  PlugZap,
  Plus,
  RefreshCw,
  Send,
  Sparkles,
  TrendingDown,
} from "lucide-react";
import { KpiCard } from "../components/cards/KpiCard";
import { Badge } from "../components/common/Badge";
import { Button } from "../components/common/Button";
import { EmptyDatasetState } from "../components/common/EmptyDatasetState";
import { Spinner } from "../components/common/Spinner";
import { useAppContext } from "../hooks/useAppContext";
import type {
  AiAnalysisMode,
  AiChatMessage,
  AiConnectionTestResponse,
  AiConversationSummary,
  AiInsightsResponse,
  AiModelOption,
  AiStatusResponse,
} from "../interfaces";
import { DashboardLayout } from "../layouts/DashboardLayout";
import { aiService } from "../services/aiService";

const SESSION_OR_KEY = "datavision_openrouter_key";
const SESSION_OR_MODEL = "datavision_openrouter_model";

const FALLBACK_MODELS: AiModelOption[] = [
  { id: "openrouter/free", label: "OpenRouter Free Router (Automático)", tier: "free" },
  {
    id: "meta-llama/llama-3.3-70b-instruct:free",
    label: "Llama 3.3 70B Instruct (Gratis)",
    tier: "free",
  },
  { id: "google/gemma-3-27b-it:free", label: "Gemma 3 27B IT (Gratis)", tier: "free" },
  { id: "deepseek/deepseek-chat-v3-0324:free", label: "DeepSeek V3 0324 (Gratis)", tier: "free" },
  { id: "google/gemini-2.5-flash", label: "Gemini 2.5 Flash (OpenRouter)", tier: "pro" },
  { id: "openai/gpt-4o-mini", label: "GPT-4o Mini (OpenRouter)", tier: "pro" },
];

const ANALYSIS_MODES: Array<{ id: AiAnalysisMode; label: string }> = [
  { id: "general", label: "General" },
  { id: "audit", label: "Auditoría" },
  { id: "savings", label: "Plan de Ahorro" },
  { id: "forecast", label: "Pronóstico ML" },
  { id: "executive", label: "Gerencial" },
];

function readSessionValue(key: string, fallback = ""): string {
  try {
    return sessionStorage.getItem(key) ?? fallback;
  } catch {
    return fallback;
  }
}

function writeSessionValue(key: string, value: string): void {
  try {
    if (value.trim()) {
      sessionStorage.setItem(key, value.trim());
    } else {
      sessionStorage.removeItem(key);
    }
  } catch {
    // Ignorar fallo de sessionStorage en entornos restringidos
  }
}

function renderFormattedText(content: string) {
  const lines = content.split("\n");
  return (
    <div className="space-y-1.5">
      {lines.map((line, lineIdx) => {
        const parts = line.split(/(\*\*[^*]+\*\*)/g);
        return (
          <p key={lineIdx} className="leading-relaxed">
            {parts.map((part, partIdx) => {
              if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
                return (
                  <strong key={partIdx} className="font-semibold text-slate-50">
                    {part.slice(2, -2)}
                  </strong>
                );
              }
              return <span key={partIdx}>{part}</span>;
            })}
          </p>
        );
      })}
    </div>
  );
}

export function AiInsightsPage() {
  const { activeDatasetId, activeDataset } = useAppContext();

  const [aiStatus, setAiStatus] = useState<AiStatusResponse | null>(null);
  const [openRouterKey, setOpenRouterKey] = useState(() => readSessionValue(SESSION_OR_KEY));
  const [selectedModel, setSelectedModel] = useState(() =>
    readSessionValue(SESSION_OR_MODEL, "openrouter/free")
  );
  const [analysisMode, setAnalysisMode] = useState<AiAnalysisMode>("general");
  const [testingConn, setTestingConn] = useState(false);
  const [connResult, setConnResult] = useState<AiConnectionTestResponse | null>(null);

  const [insights, setInsights] = useState<AiInsightsResponse | null>(null);
  const [conversations, setConversations] = useState<AiConversationSummary[]>([]);
  const [conversationId, setConversationId] = useState<number | undefined>(undefined);
  const [messages, setMessages] = useState<AiChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [sending, setSending] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    async function loadStatus() {
      try {
        const statusRes = await aiService.getStatus();
        if (!mounted) return;
        setAiStatus(statusRes);
        if (!readSessionValue(SESSION_OR_MODEL) && statusRes.default_model) {
          setSelectedModel(statusRes.default_model);
        }
      } catch {
        // Opcional en entornos con mocks reducidos
      }
    }
    void loadStatus();
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    async function loadAiModule() {
      if (!activeDatasetId) {
        setInsights(null);
        setConversations([]);
        setMessages([]);
        setConversationId(undefined);
        return;
      }
      setLoading(true);
      setErrorMsg(null);
      setConversationId(undefined);
      setMessages([]);
      try {
        const runtimeConfig = {
          openRouterKey: openRouterKey || undefined,
          model: selectedModel || undefined,
        };
        const [ins, convs] = await Promise.all([
          aiService.getInsights(activeDatasetId, runtimeConfig),
          aiService.listConversations(activeDatasetId),
        ]);
        if (mounted) {
          setInsights(ins);
          setConversations(convs);
        }
      } catch (err) {
        if (mounted) {
          setErrorMsg(
            err instanceof Error ? err.message : "No se pudieron generar los insights de IA."
          );
        }
      } finally {
        if (mounted) setLoading(false);
      }
    }
    void loadAiModule();
    return () => {
      mounted = false;
    };
    // openRouterKey y selectedModel se aplican mediante "Probar conexión" y "Regenerar Resumen IA"
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeDatasetId]);

  function handleKeyChange(val: string) {
    setOpenRouterKey(val);
    writeSessionValue(SESSION_OR_KEY, val);
    setConnResult(null);
  }

  function handleModelChange(val: string) {
    setSelectedModel(val);
    writeSessionValue(SESSION_OR_MODEL, val);
    setConnResult(null);
  }

  async function handleTestConnection() {
    setTestingConn(true);
    setConnResult(null);
    try {
      const res = await aiService.testConnection({
        openRouterKey: openRouterKey || undefined,
        model: selectedModel || undefined,
      });
      setConnResult(res);
    } catch (err) {
      setConnResult({
        connected: false,
        provider: "openrouter",
        model_used: selectedModel,
        latency_ms: 0,
        message: err instanceof Error ? err.message : "No se pudo probar la conexión.",
      });
    } finally {
      setTestingConn(false);
    }
  }

  async function handleRegenerateInsights() {
    if (!activeDatasetId) return;
    setRegenerating(true);
    setErrorMsg(null);
    try {
      const res = await aiService.getInsights(activeDatasetId, {
        openRouterKey: openRouterKey || undefined,
        model: selectedModel || undefined,
      });
      setInsights(res);
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "No se pudo regenerar el resumen ejecutivo."
      );
    } finally {
      setRegenerating(false);
    }
  }

  async function submitQuestion(text: string) {
    if (!activeDatasetId || text.trim().length < 2) return;
    const trimmed = text.trim();
    setSending(true);
    setErrorMsg(null);
    setQuestion("");

    try {
      const res = await aiService.sendChat(
        activeDatasetId,
        trimmed,
        conversationId,
        analysisMode,
        {
          openRouterKey: openRouterKey || undefined,
          model: selectedModel || undefined,
        }
      );
      setConversationId(res.conversation_id);
      setMessages(res.messages);
      const convs = await aiService.listConversations(activeDatasetId);
      setConversations(convs);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error enviando consulta a DataVision AI.");
    } finally {
      setSending(false);
    }
  }

  function handleFormSubmit(e: FormEvent) {
    e.preventDefault();
    void submitQuestion(question);
  }

  async function handleSelectConversation(convId: number) {
    if (!activeDatasetId) return;
    setSending(true);
    setErrorMsg(null);
    try {
      const conv = await aiService.getConversation(activeDatasetId, convId);
      setConversationId(conv.conversation_id);
      setMessages(conv.messages);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "No se pudo cargar la conversación.");
    } finally {
      setSending(false);
    }
  }

  function handleNewConversation() {
    setConversationId(undefined);
    setMessages([]);
    setErrorMsg(null);
  }

  async function handleCopyMessage(content: string, idx: number) {
    try {
      await navigator.clipboard.writeText(content);
      setCopiedIdx(idx);
      setTimeout(() => setCopiedIdx(null), 1800);
    } catch {
      // Ignorar si clipboard no está disponible
    }
  }

  const modelOptions =
    aiStatus && aiStatus.recommended_models.length > 0 ? aiStatus.recommended_models : FALLBACK_MODELS;
  const openRouterActive = Boolean(
    openRouterKey.trim() ||
      aiStatus?.openrouter_configured ||
      insights?.provider.startsWith("openrouter:")
  );

  return (
    <DashboardLayout
      title="DataVision AI · Interpretación y Consultas"
      subtitle="Integración LLM con OpenRouter (modelos gratuitos y Pro), modos expertos y respaldo analítico local"
    >
      <section className="dv-panel border-violet-500/30 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-subtle">
          <div className="flex flex-wrap items-center gap-2">
            <PlugZap className="h-4 w-4 text-violet-400" />
            <span className="text-sm font-semibold text-slate-100">Motor LLM · OpenRouter AI</span>
            <Badge variant={openRouterActive ? "emerald" : "amber"}>
              {openRouterActive ? "OpenRouter Listo" : "Motor Analítico Local · Opcional OpenRouter"}
            </Badge>
          </div>
          <a
            href="https://openrouter.ai/keys"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-xs font-medium text-cyan-400 hover:underline"
          >
            Obtener API Key gratis en OpenRouter
            <ExternalLink className="h-3 w-3" />
          </a>
        </div>

        <div className="mt-3 grid gap-3 md:grid-cols-[1.2fr_1fr_auto_auto]">
          <div>
            <label htmlFor="or-model-select" className="mb-1 block text-xs text-slate-400">
              Modelo OpenRouter
            </label>
            <select
              id="or-model-select"
              value={selectedModel}
              onChange={(e) => handleModelChange(e.target.value)}
              className="dv-input py-2 text-xs"
            >
              {modelOptions.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="or-api-key" className="mb-1 block text-xs text-slate-400">
              OpenRouter API Key (solo sesión actual, opcional si ya está en servidor)
            </label>
            <div className="relative">
              <KeyRound className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-500" />
              <input
                id="or-api-key"
                type="password"
                value={openRouterKey}
                onChange={(e) => handleKeyChange(e.target.value)}
                placeholder="sk-or-v1-..."
                className="dv-input py-2 pl-8 font-mono text-xs"
              />
            </div>
          </div>

          <div className="flex items-end">
            <Button
              type="button"
              variant="secondary"
              size="sm"
              isLoading={testingConn}
              onClick={() => void handleTestConnection()}
            >
              Probar conexión
            </Button>
          </div>

          <div className="flex items-end">
            <Button
              type="button"
              variant="ai"
              size="sm"
              isLoading={regenerating}
              disabled={!activeDatasetId}
              icon={<RefreshCw className="h-3.5 w-3.5" />}
              onClick={() => void handleRegenerateInsights()}
            >
              Regenerar Resumen IA
            </Button>
          </div>
        </div>

        {connResult && (
          <div
            className={`mt-3 rounded-lg border px-3 py-2 text-xs ${
              connResult.connected
                ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-200"
                : "border-amber-500/40 bg-amber-500/10 text-amber-200"
            }`}
          >
            {connResult.message}
          </div>
        )}
      </section>

      {!activeDataset ? (
        <EmptyDatasetState />
      ) : loading ? (
        <Spinner fullHeight label="Sintetizando hallazgos energéticos con DataVision AI..." />
      ) : errorMsg && !insights ? (
        <div className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-red-300">
          {errorMsg}
        </div>
      ) : insights ? (
        <>
          <section className="grid gap-4 sm:grid-cols-3">
            <KpiCard
              title="Ahorro Mensual Potencial"
              value={`$${insights.impact_highlights.monthly_savings_usd.toFixed(2)}`}
              subtitle="Aplicando las 3 recomendaciones"
              accent="emerald"
              icon={<TrendingDown className="h-5 w-5" />}
            />
            <KpiCard
              title="Energía Recuperable"
              value={`${insights.impact_highlights.monthly_savings_kwh.toFixed(1)} kWh/mes`}
              subtitle="Eliminación de carga fantasma y picos"
              accent="cyan"
              icon={<Sparkles className="h-5 w-5" />}
            />
            <KpiCard
              title="Reducción de Huella CO₂"
              value={`${insights.impact_highlights.monthly_co2_reduction_kg.toFixed(1)} kg`}
              subtitle="Impacto ambiental mensual estimado"
              accent="violet"
              icon={<Leaf className="h-5 w-5" />}
            />
          </section>

          <section className="grid gap-6 lg:grid-cols-5">
            <div className="space-y-6 lg:col-span-2">
              <div className="dv-panel border-violet-500/30 p-5">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
                    <Bot className="h-4 w-4 text-violet-400" />
                    Resumen Ejecutivo Automático
                  </h2>
                  <Badge variant="violet">{insights.provider}</Badge>
                </div>
                <div className="text-xs text-slate-300">
                  {renderFormattedText(insights.executive_summary)}
                </div>
              </div>

              <div className="dv-panel space-y-3 p-5">
                <h2 className="text-base font-semibold text-slate-100">
                  Recomendaciones Priorizadas
                </h2>
                {insights.recommendations.map((rec) => (
                  <div
                    key={rec.priority}
                    className="rounded-xl border border-subtle bg-surface/75 p-4 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <Badge variant="emerald">Prioridad #{rec.priority}</Badge>
                      <span className="font-mono text-emerald-300">
                        {`-$${rec.estimated_savings_usd_month.toFixed(2)}/mes`}
                      </span>
                    </div>
                    <h3 className="mt-2 text-sm font-semibold text-slate-100">{rec.title}</h3>
                    <p className="mt-1 leading-relaxed text-slate-400">{rec.description}</p>
                    <p className="mt-2 font-mono text-[11px] text-cyan-300">
                      {rec.estimated_savings_kwh_month.toFixed(1)} kWh ·{" "}
                      {rec.estimated_co2_reduction_kg.toFixed(1)} kg CO₂
                    </p>
                  </div>
                ))}
              </div>
            </div>

            <div className="dv-panel flex min-h-[560px] flex-col p-5 lg:col-span-3">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-subtle pb-3">
                <div>
                  <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
                    <MessageSquare className="h-4 w-4 text-violet-400" />
                    Asistente Conversacional Energético
                  </h2>
                  <p className="text-xs text-slate-400">
                    Pregunta en lenguaje natural sobre anomalías, costos, zonas, ROI o pronóstico ML.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {conversations.length > 0 && (
                    <Badge variant="neutral">{conversations.length} guardadas</Badge>
                  )}
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    icon={<Plus className="h-3.5 w-3.5" />}
                    onClick={handleNewConversation}
                  >
                    Nueva conversación
                  </Button>
                </div>
              </div>

              {conversations.length > 0 && (
                <div className="mb-3 flex flex-wrap gap-1.5">
                  {conversations.slice(0, 5).map((conv) => (
                    <button
                      key={conv.id}
                      type="button"
                      onClick={() => void handleSelectConversation(conv.id)}
                      className={`rounded-lg border px-2.5 py-1 text-[11px] transition-colors ${
                        conversationId === conv.id
                          ? "border-violet-400 bg-violet-500/20 text-violet-100"
                          : "border-subtle bg-surface text-slate-300 hover:border-strong"
                      }`}
                    >
                      {conv.title} ({conv.message_count})
                    </button>
                  ))}
                </div>
              )}

              {errorMsg && (
                <div className="mb-3 rounded-lg border border-danger/40 bg-danger/10 px-3 py-2 text-xs text-red-300">
                  {errorMsg}
                </div>
              )}

              <div className="mb-4 flex flex-wrap gap-2">
                {insights.suggested_questions.map((q) => (
                  <button
                    key={q}
                    type="button"
                    disabled={sending}
                    onClick={() => void submitQuestion(q)}
                    className="rounded-full border border-violet-500/30 bg-violet-500/10 px-3 py-1.5 text-left text-xs text-violet-200 transition-colors hover:bg-violet-500/20 disabled:opacity-50"
                  >
                    {q}
                  </button>
                ))}
              </div>

              <div className="flex-1 space-y-3 overflow-y-auto rounded-xl border border-subtle bg-surface/70 p-4">
                {messages.length === 0 ? (
                  <div className="flex h-full flex-col items-center justify-center py-12 text-center text-slate-400">
                    <Bot className="mb-3 h-8 w-8 text-violet-400" />
                    <p className="text-sm font-medium text-slate-200">
                      Listo para analizar "{activeDataset.name}"
                    </p>
                    <p className="mt-1 max-w-md text-xs">
                      Selecciona el modo de análisis abajo, haz clic en una pregunta sugerida o escribe tu consulta.
                    </p>
                  </div>
                ) : (
                  messages.map((msg, idx) => (
                    <div
                      key={`${msg.timestamp}-${idx}`}
                      className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                    >
                      <div
                        className={`max-w-[85%] rounded-2xl px-4 py-3 text-xs ${
                          msg.role === "user"
                            ? "border border-emerald-500/30 bg-emerald-500/20 text-emerald-100"
                            : "border border-violet-500/30 bg-card text-slate-200"
                        }`}
                      >
                        <div className="mb-1.5 flex items-center justify-between gap-4">
                          <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                            {msg.role === "user" ? "Tú" : "DataVision AI"}
                          </span>
                          {msg.role === "assistant" && (
                            <button
                              type="button"
                              onClick={() => void handleCopyMessage(msg.content, idx)}
                              className="inline-flex items-center gap-1 text-[10px] text-slate-400 hover:text-slate-100"
                            >
                              {copiedIdx === idx ? (
                                <>
                                  <Check className="h-3 w-3 text-emerald-400" />
                                  Copiado
                                </>
                              ) : (
                                <>
                                  <Copy className="h-3 w-3" />
                                  Copiar
                                </>
                              )}
                            </button>
                          )}
                        </div>
                        {renderFormattedText(msg.content)}
                      </div>
                    </div>
                  ))
                )}
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-1.5">
                <span className="text-[11px] font-medium text-slate-400 mr-1">Modo:</span>
                {ANALYSIS_MODES.map((m) => (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => setAnalysisMode(m.id)}
                    className={`rounded-md border px-2.5 py-1 text-[11px] font-medium transition-colors ${
                      analysisMode === m.id
                        ? "border-violet-400 bg-violet-500/25 text-violet-100"
                        : "border-subtle bg-surface text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {m.label}
                  </button>
                ))}
              </div>

              <form onSubmit={handleFormSubmit} className="mt-3 flex gap-2">
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ej. ¿Cuánto ahorro si apago el circuito HVAC fuera de horario?"
                  className="dv-input flex-1"
                  disabled={sending}
                />
                <Button
                  type="submit"
                  variant="ai"
                  isLoading={sending}
                  disabled={question.trim().length < 2}
                  icon={<Send className="h-4 w-4" />}
                >
                  Consultar
                </Button>
              </form>
            </div>
          </section>
        </>
      ) : null}
    </DashboardLayout>
  );
}
