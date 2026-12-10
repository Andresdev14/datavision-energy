import { useEffect, useState, type FormEvent } from "react";
import { Bot, Leaf, MessageSquare, Plus, Send, Sparkles, TrendingDown } from "lucide-react";
import { KpiCard } from "../components/cards/KpiCard";
import { Badge } from "../components/common/Badge";
import { Button } from "../components/common/Button";
import { EmptyDatasetState } from "../components/common/EmptyDatasetState";
import { Spinner } from "../components/common/Spinner";
import { useAppContext } from "../hooks/useAppContext";
import type {
  AiChatMessage,
  AiConversationSummary,
  AiInsightsResponse,
} from "../interfaces";
import { DashboardLayout } from "../layouts/DashboardLayout";
import { aiService } from "../services/aiService";

export function AiInsightsPage() {
  const { activeDatasetId, activeDataset } = useAppContext();

  const [insights, setInsights] = useState<AiInsightsResponse | null>(null);
  const [conversations, setConversations] = useState<AiConversationSummary[]>([]);
  const [conversationId, setConversationId] = useState<number | undefined>(undefined);
  const [messages, setMessages] = useState<AiChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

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
        const [ins, convs] = await Promise.all([
          aiService.getInsights(activeDatasetId),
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
  }, [activeDatasetId]);

  async function submitQuestion(text: string) {
    if (!activeDatasetId || text.trim().length < 2) return;
    const trimmed = text.trim();
    setSending(true);
    setErrorMsg(null);
    setQuestion("");

    try {
      const res = await aiService.sendChat(activeDatasetId, trimmed, conversationId);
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

  return (
    <DashboardLayout
      title="DataVision AI · Interpretación y Consultas"
      subtitle="Resúmenes automáticos, recomendaciones cuantificadas y consultas en lenguaje natural"
    >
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
                <div className="mb-3 flex items-center justify-between gap-2">
                  <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
                    <Bot className="h-4 w-4 text-violet-400" />
                    Resumen Ejecutivo Automático
                  </h2>
                  <Badge variant="violet">{insights.provider}</Badge>
                </div>
                <div className="whitespace-pre-line text-xs leading-relaxed text-slate-300">
                  {insights.executive_summary}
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

            <div className="dv-panel flex min-h-[540px] flex-col p-5 lg:col-span-3">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-subtle pb-3">
                <div>
                  <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
                    <MessageSquare className="h-4 w-4 text-violet-400" />
                    Asistente Conversacional Energético
                  </h2>
                  <p className="text-xs text-slate-400">
                    Pregunta en lenguaje natural sobre anomalías, costos, zonas o pronóstico ML.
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
                      Haz clic en una pregunta sugerida arriba o escribe tu consulta específica abajo.
                    </p>
                  </div>
                ) : (
                  messages.map((msg, idx) => (
                    <div
                      key={`${msg.timestamp}-${idx}`}
                      className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                    >
                      <div
                        className={`max-w-[85%] rounded-2xl px-4 py-3 text-xs leading-relaxed ${
                          msg.role === "user"
                            ? "bg-emerald-500/20 text-emerald-100 border border-emerald-500/30"
                            : "bg-card text-slate-200 border border-violet-500/30"
                        }`}
                      >
                        <p className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                          {msg.role === "user" ? "Tú" : "DataVision AI"}
                        </p>
                        <p className="whitespace-pre-line">{msg.content}</p>
                      </div>
                    </div>
                  ))
                )}
              </div>

              <form onSubmit={handleFormSubmit} className="mt-4 flex gap-2">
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
