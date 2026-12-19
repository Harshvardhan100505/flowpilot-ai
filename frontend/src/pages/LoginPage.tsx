import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, CheckCircle2, Loader2, ShieldCheck, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/hooks/useAuth";
import { extractErrorMessage } from "@/lib/utils";

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("admin@flowpilot.ai");
  const [password, setPassword] = useState("FlowPilot!2026");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(fullName, email, password);
      }
      navigate("/");
    } catch (err) {
      setError(extractErrorMessage(err, "Authentication failed."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid min-h-screen bg-[#F7F8FC] lg:grid-cols-2">
      {/* Left Brand Panel */}
      <div className="relative hidden flex-col justify-between overflow-hidden bg-slate-950 p-12 text-white lg:flex">
        <div
          className="pointer-events-none absolute -right-24 -top-24 h-96 w-96 rounded-full opacity-30 blur-3xl"
          style={{ background: "linear-gradient(135deg, #4f46e5, #7c3aed, #2563eb)" }}
        />
        <div
          className="pointer-events-none absolute -bottom-24 -left-24 h-96 w-96 rounded-full opacity-25 blur-3xl"
          style={{ background: "linear-gradient(135deg, #2563eb, #6366f1)" }}
        />

        <div className="relative flex items-center gap-3">
          <div className="flowpilot-gradient flex h-10 w-10 items-center justify-center rounded-xl">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="text-lg font-bold tracking-tight">FlowPilot AI</div>
            <div className="text-xs text-slate-400">Enterprise Workflow Automation</div>
          </div>
        </div>

        <div className="relative space-y-6">
          <h1 className="text-4xl font-semibold leading-tight tracking-tight">
            Turn natural language into{" "}
            <span className="bg-gradient-to-r from-indigo-400 via-violet-400 to-blue-400 bg-clip-text text-transparent">
              validated AI workflows.
            </span>
          </h1>
          <p className="max-w-md text-sm leading-relaxed text-slate-300">
            Design DAG-based automations visually, ground AI agents in FAISS knowledge retrieval,
            enforce explicit tool permissions, and audit every execution step in PostgreSQL.
          </p>
          <div className="space-y-3 pt-2 text-sm text-slate-200">
            {[
              "Strict JSON schema & DAG validation before execution",
              "User-isolated credentials encrypted at rest with Fernet",
              "Real execution logs, conditional branching & safe retries",
            ].map((item) => (
              <div key={item} className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                <span>{item}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="relative flex items-center gap-2 text-xs text-slate-400">
          <ShieldCheck className="h-4 w-4 text-indigo-400" />
          JWT auth • Role-based access • Secret-redacted telemetry
        </div>
      </div>

      {/* Right Auth Form */}
      <div className="flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md rounded-2xl border border-slate-200/80 bg-white p-8 shadow-card">
          <div className="mb-6 flex items-center gap-2.5 lg:hidden">
            <div className="flowpilot-gradient flex h-9 w-9 items-center justify-center rounded-xl text-white">
              <Sparkles className="h-4 w-4" />
            </div>
            <div className="text-base font-bold text-slate-900">FlowPilot AI</div>
          </div>

          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            {mode === "login" ? "Sign in to your workspace" : "Create your workspace"}
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            {mode === "login"
              ? "Default local demo account is pre-filled for quick exploration."
              : "Each new account receives isolated integrations and sample data."}
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {mode === "register" && (
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">Full Name</label>
                <Input
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Ada Lovelace"
                />
              </div>
            )}
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">Work Email</label>
              <Input
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
              />
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">Password</label>
              <Input
                required
                type="password"
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>

            {error && (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {error}
              </div>
            )}

            <Button type="submit" variant="gradient" size="lg" className="w-full" disabled={loading}>
              {loading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <>
                  {mode === "login" ? "Sign In" : "Create Account"}
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </Button>
          </form>

          <div className="mt-6 text-center text-xs text-slate-500">
            {mode === "login" ? (
              <>
                New to FlowPilot AI?{" "}
                <button
                  onClick={() => {
                    setMode("register");
                    setError(null);
                  }}
                  className="font-semibold text-indigo-600 hover:underline"
                >
                  Create an account
                </button>
              </>
            ) : (
              <>
                Already have an account?{" "}
                <button
                  onClick={() => {
                    setMode("login");
                    setError(null);
                  }}
                  className="font-semibold text-indigo-600 hover:underline"
                >
                  Sign in
                </button>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
