import React from "react";
import { Plus } from "lucide-react";
import { NODE_TYPE_LIST } from "./nodeMeta";
import type { NodeType } from "@/types";
import { cn } from "@/lib/utils";

interface NodePaletteProps {
  onAddNode: (type: NodeType) => void;
}

export const NodePalette: React.FC<NodePaletteProps> = ({ onAddNode }) => {
  return (
    <div className="flex h-full w-56 shrink-0 flex-col border-r border-slate-200/80 bg-white">
      <div className="border-b border-slate-100 px-4 py-3">
        <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          Node Library
        </div>
        <div className="mt-0.5 text-[11px] text-slate-400">Click to add to canvas</div>
      </div>
      <div className="flex-1 space-y-1.5 overflow-y-auto p-3">
        {NODE_TYPE_LIST.map((meta) => {
          const Icon = meta.icon;
          return (
            <button
              key={meta.type}
              onClick={() => onAddNode(meta.type)}
              className="group flex w-full items-center gap-2.5 rounded-xl border border-slate-200/70 bg-slate-50/40 p-2.5 text-left transition-all hover:border-indigo-300 hover:bg-indigo-50/40"
            >
              <div
                className={cn(
                  "flex h-8 w-8 shrink-0 items-center justify-center rounded-lg",
                  meta.accentBg,
                  meta.accentText
                )}
              >
                <Icon className="h-4 w-4" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="truncate text-xs font-semibold text-slate-800">{meta.label}</div>
                <div className="truncate text-[10px] text-slate-500">{meta.shortDesc}</div>
              </div>
              <Plus className="h-3.5 w-3.5 shrink-0 text-slate-300 group-hover:text-indigo-500" />
            </button>
          );
        })}
      </div>
    </div>
  );
};
