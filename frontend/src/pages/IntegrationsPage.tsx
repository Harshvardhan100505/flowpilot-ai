import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  Database,
  Globe,
  Loader2,
  Mail,
  PlugZap,
  Settings2,
  Sparkles,
  Webhook,
  XCircle,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { integrationsApi } from "@/services/api";
import type { IntegrationItem, IntegrationTestResult } from "@/types";
import { extractErrorMessage, formatDateTime } from "@/lib/utils";

const PROVIDER_ICONS = {
  openai: Sparkles,
  postgresql: Database,
  rest_api: Globe,
  webhook: Webhook,
  email: Mail,
};

export const IntegrationsPage: React.FC = () => {
  const [items, setItems] = useState<IntegrationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [testingId, setTestingId] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, IntegrationTestResult>>({});
  const [editing, setEditing] = useState<IntegrationItem | null>(null);
  const [configText, setConfigText] = useState("{}");
  const [secretKeyName, setSecretKeyName] = useState("api_key");
  const [secretValue, setSecretValue] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setItems(await integrationsApi.list());
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openConfigure = (item: IntegrationItem) => {
    setEditing(item);
    setConfigText(JSON.stringify(item.config_public || {}, null, 2));
    setSecretValue("");
    if (item.provider === "postgresql") setSecretKeyName("connection_string");
    else if (item.provider === "email") setSecretKeyName("smtp_password");
    else if (item.provider === "webhook") setSecretKeyName("webhook_secret");
    else setSecretKeyName("api_key");
  };

  const handleSave = async () => {
    if (!editing) return;
    setSaving(true);
    setError(null);
    try {
      const config_public = JSON.parse(configText || "{}");
      const secrets = secretValue.trim() ? { [secretKeyName]: secretValue.trim() } : {};
      await integrationsApi.save({
        provider: editing.provider,
        name: editing.name,
        description: editing.description,
        config_public,
        secrets,
      });
      setEditing(null);
      await load();
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to save integration."));
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async (id: string) => {
    setTestingId(id);
    setError(null);
    try {
      const res = await integrationsApi.test(id);
      setTestResults((prev) => ({ ...prev, [id]: res }));
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setTestingId(null);
    }
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Integrations</h1>
        <p className="mt-1 text-sm text-slate-500">
          Connect external APIs, LLMs, databases, and notification providers. Secrets are encrypted
          server-side and never returned to the browser.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex h-48 items-center justify-center gap-2 text-sm text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
          Loading integrations...
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {items.map((item) => {
            const Icon = PROVIDER_ICONS[item.provider] || PlugZap;
            const testResult = testResults[item.id];
            return (
              <Card key={item.id} className="flex flex-col transition-shadow hover:shadow-card">
                <CardContent className="flex flex-1 flex-col p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                        <Icon className="h-5 w-5" />
                      </div>
                      <div>
                        <h3 className="text-sm font-semibold text-slate-900">{item.name}</h3>
                        <div className="text-[11px] uppercase tracking-wider text-slate-400">
                          {item.provider}
                        </div>
                      </div>
                    </div>
                    <Badge status={item.status}>
                      {item.status === "mock_ready" ? "Mock Ready" : item.status}
                    </Badge>
                  </div>

                  <p className="mt-3 text-xs leading-relaxed text-slate-500">{item.description}</p>

                  <div className="mt-4 space-y-1.5 rounded-xl bg-slate-50 p-3 text-[11px] text-slate-600">
                    <div className="flex justify-between">
                      <span className="text-slate-400">Secrets stored</span>
                      <span className="font-medium">
                        {item.has_secrets ? item.secret_keys_configured.join(", ") : "None"}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Last success</span>
                      <span className="font-medium">{formatDateTime(item.last_success_at)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-400">Total calls</span>
                      <span className="font-medium">{item.usage_count}</span>
                    </div>
                  </div>

                  {testResult && (
                    <div
                      className={`mt-3 flex items-start gap-2 rounded-xl border p-2.5 text-[11px] ${
                        testResult.connected
                          ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                          : "border-rose-200 bg-rose-50 text-rose-700"
                      }`}
                    >
                      {testResult.connected ? (
                        <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      ) : (
                        <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      )}
                      <span>{testResult.message}</span>
                    </div>
                  )}

                  <div className="mt-auto flex items-center gap-2 pt-4">
                    <Button
                      variant="outline"
                      size="sm"
                      className="flex-1"
                      onClick={() => openConfigure(item)}
                    >
                      <Settings2 className="h-3.5 w-3.5" />
                      Configure
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      className="flex-1"
                      disabled={testingId === item.id}
                      onClick={() => handleTest(item.id)}
                    >
                      {testingId === item.id && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                      Test Connection
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      <Modal
        open={Boolean(editing)}
        onClose={() => setEditing(null)}
        title={`Configure ${editing?.name || "Integration"}`}
        description="Public settings are visible here. Secret values are encrypted with Fernet and write-only."
      >
        <div className="space-y-4">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">
              Public Configuration (JSON)
            </label>
            <Textarea
              className="min-h-[140px] font-mono text-xs"
              value={configText}
              onChange={(e) => setConfigText(e.target.value)}
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">Secret Field</label>
              <Select value={secretKeyName} onChange={(e) => setSecretKeyName(e.target.value)}>
                <option value="api_key">api_key</option>
                <option value="connection_string">connection_string</option>
                <option value="smtp_password">smtp_password</option>
                <option value="webhook_secret">webhook_secret</option>
              </Select>
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1.5 block text-xs font-medium text-slate-700">
                New Secret Value (leave blank to keep existing)
              </label>
              <Input
                type="password"
                placeholder="••••••••••••"
                value={secretValue}
                onChange={(e) => setSecretValue(e.target.value)}
              />
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button variant="outline" onClick={() => setEditing(null)}>
              Cancel
            </Button>
            <Button variant="gradient" onClick={handleSave} disabled={saving}>
              {saving && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Save Configuration
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
};
