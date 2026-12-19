import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Download, Loader2, RefreshCw, RotateCcw, Search } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { ExecutionDetailDrawer } from "@/features/executions/ExecutionDetailDrawer";
import { executionsApi } from "@/services/api";
import type { ExecutionDetail, ExecutionSummary } from "@/types";
import { extractErrorMessage, formatDateTime, formatDuration } from "@/lib/utils";

export const ExecutionsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [items, setItems] = useState<ExecutionSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [selected, setSelected] = useState<ExecutionDetail | null>(null);
  const [retrying, setRetrying] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await executionsApi.list({
        status: statusFilter,
        search: search || undefined,
      });
      setItems(list);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [statusFilter]);

  useEffect(() => {
    const selectedId = searchParams.get("selected");
    if (selectedId) {
      executionsApi
        .get(selectedId)
        .then(setSelected)
        .catch(() => {});
    }
  }, [searchParams]);

  const openDetail = async (id: string) => {
    try {
      const detail = await executionsApi.get(id);
      setSelected(detail);
      setSearchParams({ selected: id });
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleRetry = async (id: string) => {
    setRetrying(true);
    try {
      const retried = await executionsApi.retry(id);
      setSelected(retried);
      setSearchParams({ selected: retried.id });
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setRetrying(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Execution Logs & Monitoring
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Inspect step-by-step outputs, redacted logs, error diagnostics, and retry failed runs.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={load}>
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </Button>
      </div>

      <Card>
        <CardContent className="flex flex-wrap items-center gap-3 p-4">
          <div className="relative min-w-[220px] flex-1">
            <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <Input
              className="pl-9"
              placeholder="Search by workflow name, ID, or trigger..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load()}
            />
          </div>
          <Select
            className="w-40"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="all">All Statuses</option>
            <option value="succeeded">Succeeded</option>
            <option value="failed">Failed</option>
            <option value="running">Running</option>
            <option value="pending">Pending</option>
          </Select>
          <Button variant="secondary" onClick={load}>
            Apply
          </Button>
        </CardContent>
      </Card>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      <Card>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex h-48 items-center justify-center gap-2 text-sm text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
              Loading execution history...
            </div>
          ) : items.length === 0 ? (
            <div className="p-10 text-center text-sm text-slate-500">
              No executions match the current filter.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-medium text-slate-500">
                  <tr>
                    <th className="px-5 py-3">Workflow</th>
                    <th className="px-4 py-3">Execution ID</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Started</th>
                    <th className="px-4 py-3">Duration</th>
                    <th className="px-5 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {items.map((ex) => (
                    <tr
                      key={ex.id}
                      className="cursor-pointer transition-colors hover:bg-slate-50/80"
                      onClick={() => openDetail(ex.id)}
                    >
                      <td className="px-5 py-3.5">
                        <div className="font-medium text-slate-900">{ex.workflow_name_snapshot}</div>
                        <div className="text-[11px] capitalize text-slate-400">
                          trigger: {ex.trigger_source}
                        </div>
                      </td>
                      <td className="px-4 py-3.5 font-mono text-xs text-slate-500">
                        {ex.id.slice(0, 8)}…
                      </td>
                      <td className="px-4 py-3.5">
                        <Badge status={ex.status}>{ex.status}</Badge>
                      </td>
                      <td className="px-4 py-3.5 text-xs text-slate-600">
                        {formatDateTime(ex.started_at)}
                      </td>
                      <td className="px-4 py-3.5 text-xs text-slate-600">
                        {formatDuration(ex.duration_ms)}
                      </td>
                      <td
                        className="px-5 py-3.5 text-right"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <div className="inline-flex items-center gap-1">
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8"
                            title="Download JSON report"
                            onClick={() => executionsApi.downloadReport(ex.id)}
                          >
                            <Download className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8"
                            title="Retry execution"
                            onClick={() => handleRetry(ex.id)}
                          >
                            <RotateCcw className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <ExecutionDetailDrawer
        execution={selected}
        onClose={() => {
          setSelected(null);
          setSearchParams({});
        }}
        onRetry={handleRetry}
        onDownload={executionsApi.downloadReport}
        retrying={retrying}
      />
    </div>
  );
};
