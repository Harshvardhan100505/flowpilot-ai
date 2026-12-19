import React from "react";
import { Download, RotateCcw, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { ExecutionDetail } from "@/types";
import { formatDateTime, formatDuration } from "@/lib/utils";

interface ExecutionDetailDrawerProps {
  execution: ExecutionDetail | null;
  onClose: () => void;
  onRetry: (id: string) => void;
  onDownload: (id: string) => void;
  retrying?: boolean;
}

export const ExecutionDetailDrawer: React.FC<ExecutionDetailDrawerProps> = ({
  execution,
  onClose,
  onRetry,
  onDownload,
  retrying,
}) => {
  if (!execution) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/35 backdrop-blur-sm">
      <div className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl">
        <div className="flex items-start justify-between border-b border-slate-100 p-5">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base font-semibold text-slate-900">
                {execution.workflow_name_snapshot}
              </h2>
              <Badge status={execution.status}>{execution.status}</Badge>
            </div>
            <div className="mt-1 font-mono text-[11px] text-slate-400">
              ID: {execution.id}
              {execution.retry_of_execution_id &&
                ` • retry of ${execution.retry_of_execution_id.slice(0, 8)}`}
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto p-5">
          <div className="grid grid-cols-3 gap-3 rounded-xl bg-slate-50 p-3.5 text-xs">
            <div>
              <div className="text-slate-400">Started</div>
              <div className="mt-0.5 font-medium text-slate-800">
                {formatDateTime(execution.started_at)}
              </div>
            </div>
            <div>
              <div className="text-slate-400">Duration</div>
              <div className="mt-0.5 font-medium text-slate-800">
                {formatDuration(execution.duration_ms)}
              </div>
            </div>
            <div>
              <div className="text-slate-400">Trigger</div>
              <div className="mt-0.5 font-medium capitalize text-slate-800">
                {execution.trigger_source}
              </div>
            </div>
          </div>

          {execution.error_message && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-xs text-rose-700">
              <div className="font-semibold">Execution Error</div>
              <div className="mt-1">{execution.error_message}</div>
            </div>
          )}

          <div>
            <h3 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              Step Timeline ({execution.steps.length})
            </h3>
            <div className="space-y-2.5">
              {execution.steps.map((step) => (
                <div
                  key={step.id}
                  className="rounded-xl border border-slate-200/80 bg-white p-3.5 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-[11px] text-slate-400">
                        #{step.step_order}
                      </span>
                      <span className="font-semibold text-slate-900">{step.node_label}</span>
                      <Badge>{step.node_type}</Badge>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-[11px] text-slate-400">
                        {formatDuration(step.duration_ms)}
                      </span>
                      <Badge status={step.status}>{step.status}</Badge>
                    </div>
                  </div>
                  {step.error_message && (
                    <div className="mt-2 rounded-lg bg-rose-50 px-2.5 py-1.5 text-rose-700">
                      {step.error_message}
                    </div>
                  )}
                  {step.output_data && (
                    <pre className="mt-2 max-h-40 overflow-auto rounded-lg bg-slate-950 p-2.5 font-mono text-[11px] text-slate-200">
                      {JSON.stringify(step.output_data, null, 2)}
                    </pre>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div>
            <h3 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              Execution Logs ({execution.logs.length})
            </h3>
            <div className="space-y-1.5 rounded-xl bg-slate-950 p-3.5 font-mono text-[11px] text-slate-200">
              {execution.logs.map((log) => (
                <div key={log.id} className="flex gap-2">
                  <span
                    className={
                      log.level === "ERROR" ? "text-rose-400" : "text-emerald-400"
                    }
                  >
                    [{log.level}]
                  </span>
                  <span className="text-slate-400">{log.node_key || "engine"}:</span>
                  <span className="break-all">{log.message}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-slate-100 p-4">
          <Button variant="outline" size="sm" onClick={() => onDownload(execution.id)}>
            <Download className="h-3.5 w-3.5" />
            Download Report
          </Button>
          <Button
            variant="gradient"
            size="sm"
            disabled={retrying}
            onClick={() => onRetry(execution.id)}
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Retry Execution
          </Button>
        </div>
      </div>
    </div>
  );
};
