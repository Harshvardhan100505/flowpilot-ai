import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { GitBranch, Loader2, Pencil, Play, Plus, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { executionsApi, workflowsApi } from "@/services/api";
import type { WorkflowSummary } from "@/types";
import { extractErrorMessage, formatDateTime } from "@/lib/utils";

export const WorkflowsListPage: React.FC = () => {
  const navigate = useNavigate();
  const [workflows, setWorkflows] = useState<WorkflowSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [runningId, setRunningId] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setWorkflows(await workflowsApi.list());
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleRun = async (wf: WorkflowSummary) => {
    setRunningId(wf.id);
    try {
      const payload =
        wf.name === "AI Customer Support Automation"
          ? {
              customer_email: "alex.chen@brightcart.com",
              subject: "Webhook retries after HTTP 429",
              message: "We are hitting rate limits on our Growth plan and need troubleshooting guidance.",
              channel: "manual_trigger",
            }
          : {};
      const ex = await executionsApi.run(wf.id, payload, "manual");
      navigate(`/executions?selected=${ex.id}`);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setRunningId(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm("Delete this workflow and its execution history?")) return;
    try {
      await workflowsApi.remove(id);
      setWorkflows((prev) => prev.filter((w) => w.id !== id));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Workflows</h1>
          <p className="mt-1 text-sm text-slate-500">
            Manage, validate, edit, and execute your automated AI workflows.
          </p>
        </div>
        <Button variant="gradient" onClick={() => navigate("/builder")}>
          <Plus className="h-4 w-4" />
          New Workflow
        </Button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex h-48 items-center justify-center gap-2 text-sm text-slate-500">
          <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
          Loading workflows...
        </div>
      ) : workflows.length === 0 ? (
        <Card className="p-10 text-center">
          <GitBranch className="mx-auto h-8 w-8 text-slate-300" />
          <p className="mt-3 text-sm font-medium text-slate-700">No workflows created yet</p>
          <p className="mt-1 text-xs text-slate-500">
            Open the Visual Builder to design a workflow or generate one with AI.
          </p>
          <Button className="mt-4" variant="gradient" onClick={() => navigate("/builder")}>
            Create First Workflow
          </Button>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {workflows.map((wf) => (
            <Card key={wf.id} className="flex flex-col transition-shadow hover:shadow-card">
              <CardContent className="flex flex-1 flex-col p-5">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="truncate text-sm font-semibold text-slate-900">{wf.name}</h3>
                    <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                      {wf.description || "No description provided."}
                    </p>
                  </div>
                  <Badge status={wf.status}>{wf.status}</Badge>
                </div>

                <div className="mt-4 flex flex-wrap gap-1.5">
                  <Badge>{wf.trigger_type}</Badge>
                  <Badge>{wf.node_count} nodes</Badge>
                  <Badge>v{wf.version}</Badge>
                  {wf.last_execution_status && (
                    <Badge status={wf.last_execution_status}>last: {wf.last_execution_status}</Badge>
                  )}
                </div>

                <div className="mt-4 border-t border-slate-100 pt-3 text-[11px] text-slate-400">
                  Updated {formatDateTime(wf.updated_at)}
                </div>

                <div className="mt-3 flex items-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    className="flex-1"
                    onClick={() => navigate(`/builder/${wf.id}`)}
                  >
                    <Pencil className="h-3.5 w-3.5" />
                    Edit
                  </Button>
                  <Button
                    variant="gradient"
                    size="sm"
                    className="flex-1"
                    disabled={runningId === wf.id}
                    onClick={() => handleRun(wf)}
                  >
                    {runningId === wf.id ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <Play className="h-3.5 w-3.5" />
                    )}
                    Run
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    onClick={() => handleDelete(wf.id)}
                    aria-label="Delete workflow"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
