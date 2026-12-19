import React, { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  addEdge,
  Background,
  BackgroundVariant,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  useEdgesState,
  useNodesState,
  type Connection,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Play,
  Save,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NLGeneratorModal } from "@/features/workflows/NLGeneratorModal";
import { NodeConfigPanel } from "@/features/workflows/NodeConfigPanel";
import { NODE_META } from "@/features/workflows/nodeMeta";
import { NodePalette } from "@/features/workflows/NodePalette";
import { WorkflowNodeCard, type FlowNodeData } from "@/features/workflows/WorkflowNodeCard";
import { executionsApi, workflowsApi } from "@/services/api";
import type {
  NodeType,
  WorkflowDefinition,
  WorkflowEdgeDTO,
  WorkflowNodeDTO,
  WorkflowValidationResponse,
} from "@/types";
import { extractErrorMessage } from "@/lib/utils";

const nodeTypes = {
  workflowNode: WorkflowNodeCard,
};

function dtoToFlowNodes(nodes: WorkflowNodeDTO[]): Node[] {
  return nodes.map((n) => ({
    id: n.id,
    type: "workflowNode",
    position: { x: n.position_x, y: n.position_y },
    data: {
      label: n.label,
      nodeType: n.type,
      config: n.config || {},
      input_mapping: n.input_mapping || {},
      output_mapping: n.output_mapping || {},
      status: n.status || "idle",
      last_error: n.last_error || null,
    } satisfies FlowNodeData,
  }));
}

function dtoToFlowEdges(edges: WorkflowEdgeDTO[]): Edge[] {
  return edges.map((e) => ({
    id: e.id,
    source: e.source,
    target: e.target,
    sourceHandle: e.source_handle || undefined,
    targetHandle: e.target_handle || undefined,
    label: e.condition_label || undefined,
    data: { condition_label: e.condition_label || null },
    animated: true,
    markerEnd: { type: MarkerType.ArrowClosed, color: "#6366f1" },
    style: { stroke: "#6366f1", strokeWidth: 2 },
  }));
}

function flowToDefinition(
  name: string,
  description: string,
  triggerType: string,
  nodes: Node[],
  edges: Edge[]
): WorkflowDefinition {
  return {
    name: name.trim() || "Untitled Workflow",
    description,
    trigger_type: triggerType,
    tags: [],
    nodes: nodes.map((n) => {
      const nd = n.data as FlowNodeData;
      return {
        id: n.id,
        type: nd.nodeType,
        label: nd.label,
        position_x: Math.round(n.position.x),
        position_y: Math.round(n.position.y),
        config: nd.config || {},
        input_mapping: nd.input_mapping || {},
        output_mapping: nd.output_mapping || {},
      };
    }),
    edges: edges.map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      source_handle: e.sourceHandle || null,
      target_handle: e.targetHandle || null,
      condition_label: (e.label as string) || ((e.data as { condition_label?: string } | undefined)?.condition_label ?? null),
    })),
  };
}

export const WorkflowBuilderPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [workflowId, setWorkflowId] = useState<string | null>(id || null);
  const [name, setName] = useState("Untitled AI Workflow");
  const [description, setDescription] = useState("");
  const [triggerType, setTriggerType] = useState("webhook");

  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  const [loading, setLoading] = useState(Boolean(id));
  const [saving, setSaving] = useState(false);
  const [running, setRunning] = useState(false);
  const [nlOpen, setNlOpen] = useState(false);
  const [validation, setValidation] = useState<WorkflowValidationResponse | null>(null);
  const [banner, setBanner] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    if (!id) {
      setNodes([
        {
          id: "trigger_1",
          type: "workflowNode",
          position: { x: 80, y: 180 },
          data: {
            label: "Webhook Trigger",
            nodeType: "trigger",
            config: { trigger_type: "webhook", endpoint: "/api/webhooks/support" },
            input_mapping: {},
            output_mapping: {},
            status: "idle",
          } satisfies FlowNodeData,
        },
        {
          id: "end_1",
          type: "workflowNode",
          position: { x: 420, y: 180 },
          data: {
            label: "End",
            nodeType: "end",
            config: { summary_fields: [] },
            input_mapping: {},
            output_mapping: {},
            status: "idle",
          } satisfies FlowNodeData,
        },
      ]);
      setEdges([
        {
          id: "edge_init",
          source: "trigger_1",
          target: "end_1",
          animated: true,
          markerEnd: { type: MarkerType.ArrowClosed, color: "#6366f1" },
          style: { stroke: "#6366f1", strokeWidth: 2 },
        },
      ]);
      setLoading(false);
      return;
    }

    setLoading(true);
    workflowsApi
      .get(id)
      .then((wf) => {
        setWorkflowId(wf.id);
        setName(wf.name);
        setDescription(wf.description);
        setTriggerType(wf.trigger_type);
        setNodes(dtoToFlowNodes(wf.nodes));
        setEdges(dtoToFlowEdges(wf.edges));
      })
      .catch((err) => setBanner({ type: "error", text: extractErrorMessage(err) }))
      .finally(() => setLoading(false));
  }, [id, setNodes, setEdges]);

  const onConnect = useCallback(
    (connection: Connection) => {
      setEdges((eds) =>
        addEdge(
          {
            ...connection,
            id: `edge_${Date.now()}`,
            animated: true,
            markerEnd: { type: MarkerType.ArrowClosed, color: "#6366f1" },
            style: { stroke: "#6366f1", strokeWidth: 2 },
          },
          eds
        )
      );
    },
    [setEdges]
  );

  const handleAddNode = (nodeType: NodeType) => {
    const meta = NODE_META[nodeType];
    const newId = `${nodeType}_${Date.now().toString().slice(-4)}`;
    const x = 140 + (nodes.length % 5) * 240;
    const y = 100 + Math.floor(nodes.length / 5) * 160;
    setNodes((nds) => [
      ...nds,
      {
        id: newId,
        type: "workflowNode",
        position: { x, y },
        data: {
          label: meta.label,
          nodeType,
          config: { ...meta.defaultConfig },
          input_mapping: {},
          output_mapping: {},
          status: "idle",
        } satisfies FlowNodeData,
      },
    ]);
    setSelectedNodeId(newId);
  };

  const handleUpdateNode = (nodeId: string, patch: Partial<FlowNodeData>) => {
    setNodes((nds) =>
      nds.map((n) => (n.id === nodeId ? { ...n, data: { ...(n.data as FlowNodeData), ...patch } } : n))
    );
    setBanner({ type: "success", text: `Updated configuration for node '${nodeId}'.` });
  };

  const handleDeleteNode = (nodeId: string) => {
    setNodes((nds) => nds.filter((n) => n.id !== nodeId));
    setEdges((eds) => eds.filter((e) => e.source !== nodeId && e.target !== nodeId));
    setSelectedNodeId(null);
  };

  const handleValidate = async () => {
    setBanner(null);
    try {
      const def = flowToDefinition(name, description, triggerType, nodes, edges);
      const res = await workflowsApi.validate(def);
      setValidation(res);
      setBanner({
        type: res.valid ? "success" : "error",
        text: res.valid
          ? `Workflow valid! Execution order: ${res.execution_order.join(" → ")}`
          : res.errors.join(" "),
      });
      return res.valid;
    } catch (err) {
      setBanner({ type: "error", text: extractErrorMessage(err) });
      return false;
    }
  };

  const handleSave = async (): Promise<string | null> => {
    setSaving(true);
    setBanner(null);
    try {
      const def = flowToDefinition(name, description, triggerType, nodes, edges);
      if (workflowId) {
        const updated = await workflowsApi.update(workflowId, def);
        setBanner({ type: "success", text: `Saved workflow '${updated.name}' (v${updated.version}).` });
        return updated.id;
      }
      const created = await workflowsApi.create({ ...def, status: "active", is_active: true });
      setWorkflowId(created.id);
      navigate(`/builder/${created.id}`, { replace: true });
      setBanner({ type: "success", text: `Created workflow '${created.name}'.` });
      return created.id;
    } catch (err) {
      setBanner({ type: "error", text: extractErrorMessage(err) });
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handleExecute = async () => {
    setRunning(true);
    setBanner(null);
    try {
      const valid = await handleValidate();
      if (!valid) {
        setRunning(false);
        return;
      }
      const savedId = await handleSave();
      if (!savedId) {
        setRunning(false);
        return;
      }
      const ex = await executionsApi.run(
        savedId,
        {
          customer_email: "maya.patel@northstarlogistics.io",
          subject: "Billing check from Visual Builder",
          message: "Customer reports a duplicate charge on their latest Enterprise invoice.",
          channel: "builder_test",
        },
        "builder"
      );
      // Reflect live execution statuses back on nodes
      const statusMap = new Map(ex.steps.map((s) => [s.node_key, s]));
      setNodes((nds) =>
        nds.map((n) => {
          const step = statusMap.get(n.id);
          return step
            ? {
                ...n,
                data: {
                  ...(n.data as FlowNodeData),
                  status: step.status,
                  last_error: step.error_message || null,
                },
              }
            : n;
        })
      );
      setBanner({
        type: ex.status === "succeeded" ? "success" : "error",
        text:
          ex.status === "succeeded"
            ? `Execution ${ex.id.slice(0, 8)} succeeded in ${Math.round(ex.duration_ms || 0)}ms.`
            : `Execution failed: ${ex.error_message}`,
      });
    } catch (err) {
      setBanner({ type: "error", text: extractErrorMessage(err) });
    } finally {
      setRunning(false);
    }
  };

  const handleApplyGenerated = (definition: WorkflowDefinition) => {
    setName(definition.name);
    setDescription(definition.description);
    setTriggerType(definition.trigger_type);
    setNodes(dtoToFlowNodes(definition.nodes));
    setEdges(dtoToFlowEdges(definition.edges));
    setSelectedNodeId(null);
    setBanner({
      type: "success",
      text: `Loaded '${definition.name}' onto canvas. Review and validate before executing.`,
    });
  };

  const selectedNode = nodes.find((n) => n.id === selectedNodeId) || null;

  if (loading) {
    return (
      <div className="flex h-[70vh] items-center justify-center gap-2 text-sm text-slate-500">
        <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
        Loading workflow canvas...
      </div>
    );
  }

  return (
    <div className="-m-4 flex h-[calc(100vh-4rem)] flex-col sm:-m-6">
      {/* Builder Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 bg-white px-4 py-3">
        <div className="flex min-w-[220px] flex-1 items-center gap-2">
          <Input
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="h-9 max-w-xs font-semibold"
            placeholder="Workflow name"
          />
          <Button variant="outline" size="sm" onClick={() => setNlOpen(true)}>
            <Sparkles className="h-3.5 w-3.5 text-violet-600" />
            AI Generate
          </Button>
        </div>

        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={handleValidate}>
            <ShieldCheck className="h-3.5 w-3.5" />
            Validate
          </Button>
          <Button variant="outline" size="sm" onClick={handleSave} disabled={saving}>
            {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
            Save
          </Button>
          <Button variant="gradient" size="sm" onClick={handleExecute} disabled={running}>
            {running ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
            Execute
          </Button>
        </div>
      </div>

      {banner && (
        <div
          className={`flex items-center justify-between border-b px-4 py-2 text-xs ${
            banner.type === "success"
              ? "border-emerald-200 bg-emerald-50 text-emerald-800"
              : "border-rose-200 bg-rose-50 text-rose-800"
          }`}
        >
          <div className="flex items-center gap-2">
            {banner.type === "success" ? (
              <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
            ) : (
              <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
            )}
            <span>{banner.text}</span>
          </div>
          {validation && validation.warnings.length > 0 && (
            <span className="text-[11px] opacity-80">{validation.warnings.join(" • ")}</span>
          )}
        </div>
      )}

      {/* Main Canvas Area */}
      <div className="flex min-h-0 flex-1 overflow-hidden">
        <NodePalette onAddNode={handleAddNode} />

        <div className="relative flex-1 bg-[#F4F6FB]">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onNodeClick={(_e, node) => setSelectedNodeId(node.id)}
            onPaneClick={() => setSelectedNodeId(null)}
            nodeTypes={nodeTypes}
            fitView
            fitViewOptions={{ padding: 0.2 }}
          >
            <Background variant={BackgroundVariant.Dots} gap={20} size={1.2} color="#cbd5e1" />
            <Controls position="bottom-left" />
            <MiniMap
              position="bottom-right"
              nodeColor="#6366f1"
              maskColor="rgba(241, 245, 249, 0.72)"
              className="!rounded-xl !border !border-slate-200 !shadow-sm"
            />
          </ReactFlow>
        </div>

        <NodeConfigPanel
          node={selectedNode}
          onClose={() => setSelectedNodeId(null)}
          onUpdate={handleUpdateNode}
          onDelete={handleDeleteNode}
        />
      </div>

      <NLGeneratorModal
        open={nlOpen}
        onClose={() => setNlOpen(false)}
        onApply={handleApplyGenerated}
      />
    </div>
  );
};
