import React, { useEffect, useState } from "react";
import type { Node } from "@xyflow/react";
import { Trash2, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Textarea } from "@/components/ui/input";
import type { FlowNodeData } from "./WorkflowNodeCard";

interface NodeConfigPanelProps {
  node: Node | null;
  onClose: () => void;
  onUpdate: (nodeId: string, patch: Partial<FlowNodeData>) => void;
  onDelete: (nodeId: string) => void;
}

export const NodeConfigPanel: React.FC<NodeConfigPanelProps> = ({
  node,
  onClose,
  onUpdate,
  onDelete,
}) => {
  const [label, setLabel] = useState("");
  const [configText, setConfigText] = useState("{}");
  const [inputMapText, setInputMapText] = useState("{}");
  const [outputMapText, setOutputMapText] = useState("{}");
  const [jsonError, setJsonError] = useState<string | null>(null);

  useEffect(() => {
    if (!node) return;
    const nd = node.data as FlowNodeData;
    setLabel(nd.label || "");
    setConfigText(JSON.stringify(nd.config || {}, null, 2));
    setInputMapText(JSON.stringify(nd.input_mapping || {}, null, 2));
    setOutputMapText(JSON.stringify(nd.output_mapping || {}, null, 2));
    setJsonError(null);
  }, [node]);

  if (!node) return null;
  const nd = node.data as FlowNodeData;

  const applyChanges = () => {
    try {
      const config = JSON.parse(configText || "{}");
      const input_mapping = JSON.parse(inputMapText || "{}");
      const output_mapping = JSON.parse(outputMapText || "{}");
      setJsonError(null);
      onUpdate(node.id, { label: label.trim() || nd.label, config, input_mapping, output_mapping });
    } catch (err) {
      setJsonError(err instanceof Error ? err.message : "Invalid JSON");
    }
  };

  return (
    <div className="flex h-full w-80 shrink-0 flex-col border-l border-slate-200/80 bg-white">
      <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
        <div>
          <div className="text-xs font-semibold text-slate-900">Node Configuration</div>
          <div className="text-[11px] font-mono text-slate-400">{node.id}</div>
        </div>
        <button
          onClick={onClose}
          className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        <div className="flex items-center gap-2">
          <Badge status={nd.status || "idle"}>{nd.status || "idle"}</Badge>
          <Badge>{nd.nodeType}</Badge>
        </div>

        {nd.last_error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            <div className="font-semibold">Last Error</div>
            <div className="mt-1">{nd.last_error}</div>
          </div>
        )}

        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-700">Label</label>
          <Input value={label} onChange={(e) => setLabel(e.target.value)} />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-700">
            Configuration (JSON)
          </label>
          <Textarea
            value={configText}
            onChange={(e) => setConfigText(e.target.value)}
            className="min-h-[150px] font-mono text-xs"
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-700">
            Input Mapping (JSON)
          </label>
          <Textarea
            value={inputMapText}
            onChange={(e) => setInputMapText(e.target.value)}
            className="min-h-[72px] font-mono text-xs"
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-700">
            Output Mapping (JSON)
          </label>
          <Textarea
            value={outputMapText}
            onChange={(e) => setOutputMapText(e.target.value)}
            className="min-h-[72px] font-mono text-xs"
          />
        </div>

        {jsonError && (
          <div className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
            Invalid JSON: {jsonError}
          </div>
        )}
      </div>

      <div className="flex items-center justify-between gap-2 border-t border-slate-100 p-4">
        <Button variant="ghost" size="sm" onClick={() => onDelete(node.id)} className="text-rose-600 hover:bg-rose-50 hover:text-rose-700">
          <Trash2 className="h-3.5 w-3.5" />
          Remove
        </Button>
        <Button variant="gradient" size="sm" onClick={applyChanges}>
          Apply Changes
        </Button>
      </div>
    </div>
  );
};
