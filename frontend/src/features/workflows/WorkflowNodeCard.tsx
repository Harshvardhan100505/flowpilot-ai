import React from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";
import { AlertCircle, CheckCircle2, Loader2, SkipForward } from "lucide-react";
import { NODE_META } from "./nodeMeta";
import type { NodeType } from "@/types";
import { cn } from "@/lib/utils";

export interface FlowNodeData extends Record<string, unknown> {
  label: string;
  nodeType: NodeType;
  config: Record<string, unknown>;
  input_mapping: Record<string, unknown>;
  output_mapping: Record<string, unknown>;
  status?: string;
  last_error?: string | null;
}

export const WorkflowNodeCard: React.FC<NodeProps> = ({ data, selected }) => {
  const nd = data as FlowNodeData;
  const meta = NODE_META[nd.nodeType] || NODE_META.data_transformation;
  const Icon = meta.icon;

  const statusIcon = () => {
    switch (nd.status) {
      case "succeeded":
        return <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />;
      case "failed":
        return <AlertCircle className="h-3.5 w-3.5 text-rose-500" />;
      case "running":
        return <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-500" />;
      case "skipped":
        return <SkipForward className="h-3.5 w-3.5 text-slate-400" />;
      default:
        return null;
    }
  };

  return (
    <div
      className={cn(
        "w-[228px] rounded-2xl border border-t-4 bg-white p-3.5 shadow-node transition-all",
        meta.borderAccent,
        selected
          ? "border-indigo-500 ring-4 ring-indigo-500/15"
          : "border-slate-200/90 hover:border-indigo-300"
      )}
    >
      {nd.nodeType !== "trigger" && (
        <Handle
          type="target"
          position={Position.Left}
          className="!h-3 !w-3 !border-2 !border-white !bg-indigo-500"
        />
      )}

      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className={cn("flex h-8 w-8 shrink-0 items-center justify-center rounded-xl", meta.accentBg, meta.accentText)}>
            <Icon className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              {meta.label}
            </div>
            <div className="truncate text-[13px] font-semibold text-slate-900">{nd.label}</div>
          </div>
        </div>
        {statusIcon()}
      </div>

      {nd.last_error && (
        <div className="mt-2.5 truncate rounded-lg bg-rose-50 px-2 py-1 text-[10px] text-rose-700" title={nd.last_error}>
          {nd.last_error}
        </div>
      )}

      {!nd.last_error && (
        <div className="mt-2.5 truncate text-[11px] text-slate-500">
          {meta.shortDesc}
        </div>
      )}

      {nd.nodeType !== "end" && (
        <Handle
          type="source"
          position={Position.Right}
          className="!h-3 !w-3 !border-2 !border-white !bg-indigo-500"
        />
      )}
    </div>
  );
};
