import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { KeyRound, Lock, Mail, Sparkles, User as UserIcon } from "lucide-react";
import { Button } from "../components/common/Button";
import { useAppContext } from "../hooks/useAppContext";
import { AuthLayout } from "../layouts/AuthLayout";
import { authService } from "../services/authService";
import logoUrl from "../assets/logo.svg";

type AuthTab = "login" | "register" | "recover";

export function LoginPage() {
  const navigate = useNavigate();
  const { user, login, register } = useAppContext();

  const [tab, setTab] = useState<AuthTab>("login");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("Gestor Energético");
  const [email, setEmail] = useState("andres.montero@datavision.energy");
  const [password, setPassword] = useState("DataVision2026!");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [devResetToken, setDevResetToken] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  function switchTab(nextTab: AuthTab) {
    setTab(nextTab);
    setErrorMsg(null);
    setInfoMsg(null);
  }

  async function handleLoginSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg(null);
    try {
      await login({ email: email.trim(), password });
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Credenciales inválidas.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRegisterSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg(null);
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        role: role.trim() || "Gestor Energético",
      });
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "No se pudo completar el registro.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRecoverRequest(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg(null);
    setInfoMsg(null);
    try {
      const res = await authService.recoverPassword(email.trim());
      setInfoMsg(res.message);
      if (res.dev_reset_token) {
        setDevResetToken(res.dev_reset_token);
        setResetToken(res.dev_reset_token);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error solicitando recuperación.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResetConfirm(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg(null);
    setInfoMsg(null);
    try {
      const res = await authService.resetPassword(resetToken.trim(), newPassword);
      setInfoMsg(res.message);
      setDevResetToken(null);
      setTab("login");
      setPassword(newPassword);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "No se pudo restablecer la contraseña.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout>
      <div className="dv-panel w-full max-w-md p-6 sm:p-8">
        <div className="mb-6 flex items-center gap-3 lg:hidden">
          <img src={logoUrl} alt="DataVision Energy" className="h-9 w-9" />
          <div>
            <p className="text-base font-bold text-slate-100">DataVision Energy</p>
            <p className="text-xs text-emerald-400">Analítica Eléctrica Inteligente</p>
          </div>
        </div>

        <div className="mb-6 grid grid-cols-3 gap-1 rounded-xl border border-subtle bg-surface p-1 text-xs font-medium">
          <button
            type="button"
            onClick={() => switchTab("login")}
            className={`rounded-lg py-2 transition-colors ${
              tab === "login"
                ? "bg-emerald-500 text-slate-950 font-semibold"
                : "text-slate-400 hover:text-slate-100"
            }`}
          >
            Iniciar sesión
          </button>
          <button
            type="button"
            onClick={() => switchTab("register")}
            className={`rounded-lg py-2 transition-colors ${
              tab === "register"
                ? "bg-emerald-500 text-slate-950 font-semibold"
                : "text-slate-400 hover:text-slate-100"
            }`}
          >
            Registrarse
          </button>
          <button
            type="button"
            onClick={() => switchTab("recover")}
            className={`rounded-lg py-2 transition-colors ${
              tab === "recover"
                ? "bg-emerald-500 text-slate-950 font-semibold"
                : "text-slate-400 hover:text-slate-100"
            }`}
          >
            Recuperar
          </button>
        </div>

        {errorMsg && (
          <div
            role="alert"
            className="mb-4 rounded-lg border border-danger/40 bg-danger/10 px-3.5 py-2.5 text-xs text-red-300"
          >
            {errorMsg}
          </div>
        )}

        {infoMsg && (
          <div className="mb-4 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3.5 py-2.5 text-xs text-emerald-300">
            {infoMsg}
          </div>
        )}

        {tab === "login" && (
          <form onSubmit={(e) => void handleLoginSubmit(e)} className="space-y-4">
            <div>
              <h1 className="text-xl font-bold text-slate-50">Acceso a la plataforma</h1>
              <p className="mt-1 text-xs text-slate-400">
                Ingresa con tus credenciales para monitorear tus plantas y circuitos.
              </p>
            </div>

            <div>
              <label htmlFor="login-email" className="mb-1.5 block text-xs font-medium text-slate-300">
                Correo electrónico
              </label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-500" />
                <input
                  id="login-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="dv-input pl-9"
                  placeholder="analista@empresa.com"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="mb-1.5 block text-xs font-medium text-slate-300"
              >
                Contraseña
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-500" />
                <input
                  id="login-password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="dv-input pl-9"
                  placeholder="••••••••"
                />
              </div>
            </div>

            <Button type="submit" variant="primary" size="lg" isLoading={submitting} className="w-full">
              Ingresar al Dashboard
            </Button>

            <button
              type="button"
              onClick={() => {
                setEmail("andres.montero@datavision.energy");
                setPassword("DataVision2026!");
              }}
              className="flex w-full items-center justify-center gap-1.5 rounded-lg border border-subtle bg-surface/70 px-3 py-2 text-xs text-cyan-300 hover:border-cyan-500/40"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Autocompletar cuenta demo (Andrés Montero)
            </button>
          </form>
        )}

        {tab === "register" && (
          <form onSubmit={(e) => void handleRegisterSubmit(e)} className="space-y-4">
            <div>
              <h1 className="text-xl font-bold text-slate-50">Crear cuenta analítica</h1>
              <p className="mt-1 text-xs text-slate-400">
                Registra un perfil para gestionar datasets energéticos y reportes.
              </p>
            </div>

            <div>
              <label htmlFor="reg-name" className="mb-1.5 block text-xs font-medium text-slate-300">
                Nombre completo
              </label>
              <div className="relative">
                <UserIcon className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-500" />
                <input
                  id="reg-name"
                  type="text"
                  required
                  minLength={2}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="dv-input pl-9"
                  placeholder="Laura Gómez"
                />
              </div>
            </div>

            <div>
              <label htmlFor="reg-role" className="mb-1.5 block text-xs font-medium text-slate-300">
                Cargo / Rol
              </label>
              <input
                id="reg-role"
                type="text"
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="dv-input"
                placeholder="Gestor Energético"
              />
            </div>

            <div>
              <label htmlFor="reg-email" className="mb-1.5 block text-xs font-medium text-slate-300">
                Correo electrónico
              </label>
              <input
                id="reg-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="dv-input"
                placeholder="nuevo.analista@datavision.energy"
              />
            </div>

            <div>
              <label
                htmlFor="reg-password"
                className="mb-1.5 block text-xs font-medium text-slate-300"
              >
                Contraseña (mínimo 8 caracteres)
              </label>
              <input
                id="reg-password"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="dv-input"
                placeholder="EnergiaSegura2026!"
              />
            </div>

            <Button type="submit" variant="primary" size="lg" isLoading={submitting} className="w-full">
              Crear cuenta y entrar
            </Button>
          </form>
        )}

        {tab === "recover" && (
          <div className="space-y-5">
            <div>
              <h1 className="text-xl font-bold text-slate-50">Recuperar contraseña</h1>
              <p className="mt-1 text-xs text-slate-400">
                Genera un token temporal de restablecimiento para tu cuenta.
              </p>
            </div>

            <form onSubmit={(e) => void handleRecoverRequest(e)} className="space-y-3">
              <div>
                <label
                  htmlFor="rec-email"
                  className="mb-1.5 block text-xs font-medium text-slate-300"
                >
                  Correo registrado
                </label>
                <input
                  id="rec-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="dv-input"
                />
              </div>
              <Button type="submit" variant="secondary" isLoading={submitting} className="w-full">
                Solicitar token de recuperación
              </Button>
            </form>

            {devResetToken && (
              <div className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 p-3 text-xs text-cyan-200">
                <p className="font-semibold">Token temporal (modo desarrollo):</p>
                <p className="mt-1 break-all font-mono text-[11px]">{devResetToken}</p>
              </div>
            )}

            <form
              onSubmit={(e) => void handleResetConfirm(e)}
              className="space-y-3 border-t border-subtle pt-4"
            >
              <div>
                <label
                  htmlFor="reset-token"
                  className="mb-1.5 block text-xs font-medium text-slate-300"
                >
                  Token de restablecimiento
                </label>
                <div className="relative">
                  <KeyRound className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-500" />
                  <input
                    id="reset-token"
                    type="text"
                    required
                    value={resetToken}
                    onChange={(e) => setResetToken(e.target.value)}
                    className="dv-input pl-9 font-mono text-xs"
                    placeholder="Pega el token temporal"
                  />
                </div>
              </div>
              <div>
                <label
                  htmlFor="new-password"
                  className="mb-1.5 block text-xs font-medium text-slate-300"
                >
                  Nueva contraseña
                </label>
                <input
                  id="new-password"
                  type="password"
                  required
                  minLength={8}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="dv-input"
                  placeholder="NuevaClave2026!"
                />
              </div>
              <Button type="submit" variant="primary" isLoading={submitting} className="w-full">
                Confirmar nueva contraseña
              </Button>
            </form>
          </div>
        )}
      </div>
    </AuthLayout>
  );
}
