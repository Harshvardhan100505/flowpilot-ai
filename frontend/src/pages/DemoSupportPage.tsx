import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, Info, Loader2, Send, Webhook } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import { executionsApi, integrationsApi } from "@/services/api";
import type { ExecutionDetail, SampleCustomer } from "@/types";
import { extractErrorMessage, formatDuration } from "@/lib/utils";

export const DemoSupportPage: React.FC = () => {
  const navigate = useNavigate();
  const [customers, setCustomers] = useState<SampleCustomer[]>([]);
  const [email, setEmail] = useState("maya.patel@northstarlogistics.io");
  const [subject, setSubject] = useState("Urgent: duplicate charge on April enterprise invoice");
  const [message, setMessage] = useState(
    "Our finance team noticed we were charged twice for our Enterprise subscription renewal. Please investigate urgently and confirm refund timing."
  );
  const [channel, setChannel] = useState("web_portal");
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<ExecutionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    integrationsApi
      .sampleCustomers()
      .then(setCustomers)
      .catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setError(null);
    setResult(null);
    try {
      const ex = await executionsApi.triggerDemoSupport({
        customer_email: email,
        subject,
        message,
        channel,
      });
      setResult(ex);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
          AI Customer Support Automation Demo
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Trigger the end-to-end support triage webhook: extract fields → lookup customer DB →
          retrieve FAISS policy docs → classify priority → conditional branch → notify support.
        </p>
      </div>

      <div className="flex items-start gap-2.5 rounded-2xl border border-blue-200/80 bg-blue-50/70 p-4 text-xs text-blue-900">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-600" />
        <div>
          <strong>Transparent Dev Mode:</strong> When <code>OPENAI_API_KEY</code> is not configured,
          the demo workflow uses a clearly labeled rule-based fallback classifier, and notifications
          use the <strong>Local Mock Email Provider</strong> (<code>delivered_externally: false</code>).
          Configure OpenAI or SMTP in Integrations for live external calls.
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Webhook className="h-4 w-4 text-indigo-600" />
              Simulate Inbound Support Webhook
            </CardTitle>
            <CardDescription>POST /api/executions/demo/support-webhook</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Customer Email
                </label>
                <Input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
                {customers.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {customers.map((c) => (
                      <button
                        key={c.id}
                        type="button"
                        onClick={() => setEmail(c.email)}
                        className="rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600 hover:border-indigo-300 hover:bg-indigo-50"
                      >
                        {c.full_name} ({c.plan_tier})
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                <div className="sm:col-span-2">
                  <label className="mb-1.5 block text-xs font-medium text-slate-700">Subject</label>
                  <Input
                    required
                    value={subject}
                    onChange={(e) => setSubject(e.target.value)}
                  />
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-medium text-slate-700">Channel</label>
                  <Select value={channel} onChange={(e) => setChannel(e.target.value)}>
                    <option value="web_portal">Web Portal</option>
                    <option value="email">Email</option>
                    <option value="slack">Slack</option>
                    <option value="api">API</option>
                  </Select>
                </div>
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Support Message
                </label>
                <Textarea
                  required
                  className="min-h-[120px]"
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                />
              </div>

              {error && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                  {error}
                </div>
              )}

              <Button type="submit" variant="gradient" className="w-full" disabled={running}>
                {running ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
                Execute Support Workflow
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Execution Result</CardTitle>
            <CardDescription>Live node-by-node execution output persisted in PostgreSQL</CardDescription>
          </CardHeader>
          <CardContent>
            {!result ? (
              <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 p-6 text-center text-xs text-slate-400">
                Submit a support request on the left to execute the full multi-step workflow.
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex items-center justify-between rounded-xl bg-emerald-50/70 p-3.5 text-xs">
                  <div className="flex items-center gap-2 font-semibold text-emerald-800">
                    <CheckCircle2 className="h-4 w-4" />
                    Execution {result.status} ({formatDuration(result.duration_ms)})
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => navigate(`/executions?selected=${result.id}`)}
                  >
                    Open Full Logs
                  </Button>
                </div>

                <div className="space-y-2 max-h-[420px] overflow-y-auto pr-1">
                  {result.steps.map((step) => (
                    <div
                      key={step.id}
                      className="rounded-xl border border-slate-200/80 p-3 text-xs"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-slate-900">
                          {step.step_order}. {step.node_label}
                        </span>
                        <Badge status={step.status}>{step.status}</Badge>
                      </div>
                      {step.output_data && (
                        <pre className="mt-2 max-h-32 overflow-auto rounded-lg bg-slate-950 p-2 font-mono text-[10px] text-slate-200">
                          {JSON.stringify(step.output_data, null, 2)}
                        </pre>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
