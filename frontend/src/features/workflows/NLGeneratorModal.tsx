import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, Loader2, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input, Textarea } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { aiApi, workflowsApi } from "@/services/api";
import type { GenerateWorkflowResponse, WorkflowDefinition } from "@/types";
import { extractErrorMessage } from "@/lib/utils";

interface NLGeneratorModalProps {
  open: boolean;
  onClose: () => void;
  onApply: (definition: WorkflowDefinition) => void;
}

const EXAMPLE_PROMPT =
  "Whenever a new customer submits a support request, retrieve their customer information, analyze the issue using AI, classify its priority, and send a notification to the support team.";

export const NLGeneratorModal: React.FC<NLGeneratorModalProps> = ({ open, onClose, onApply }) => {
  const [name, setName] = useState("");
  const [prompt, setPrompt] = useState(EXAMPLE_PROMPT);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [generated, setGenerated] = useState<GenerateWorkflowResponse | null>(null);

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    setGenerated(null);
    try {
      const res = await aiApi.generateWorkflow(prompt, name || undefined);
      setGenerated(res);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to generate workflow."));
    } finally {
      setLoading(false);
    }
  };

  const handleLoadTemplate = async () => {
    setLoading(true);
    setError(null);
    try {
      const tpl = await workflowsApi.demoTemplate();
      onApply(tpl.workflow);
      onClose();
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load blueprint."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Generate Workflow with AI"
      description="Describe your automation in natural language. Output is strictly schema-validated before reaching the canvas."
    >
      <div className="space-y-4">
        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-700">
            Workflow Name (optional)
          </label>
          <Input
            placeholder="e.g. Support Request Triage"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-medium text-slate-700">
            Describe the business task
          </label>
          <Textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            className="min-h-[120px]"
            placeholder="Describe trigger, lookups, AI reasoning, conditions, and actions..."
          />
        </div>

        {error && (
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900">
            <div className="flex items-start gap-2">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
              <div className="space-y-2">
                <div className="font-semibold">AI Generation Unavailable</div>
                <p>{error}</p>
                <Button variant="outline" size="sm" onClick={handleLoadTemplate} disabled={loading}>
                  Load Pre-Built Support Blueprint (Non-LLM Template)
                </Button>
              </div>
            </div>
          </div>
        )}

        {generated && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4 text-xs">
            <div className="flex items-center gap-2 font-semibold text-emerald-800">
              <CheckCircle2 className="h-4 w-4" />
              Validated AI Workflow Ready ({generated.model_used})
            </div>
            <div className="mt-2 text-slate-700">
              <strong>{generated.workflow.name}</strong> — {generated.workflow.nodes.length} nodes,{" "}
              {generated.workflow.edges.length} edges
            </div>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {generated.validation.execution_order.map((step, i) => (
                <span
                  key={step}
                  className="rounded-md border border-emerald-200 bg-white px-2 py-0.5 font-mono text-[11px] text-emerald-700"
                >
                  {i + 1}. {step}
                </span>
              ))}
            </div>
          </div>
        )}

        <div className="flex items-center justify-end gap-2 pt-2">
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          {generated ? (
            <Button
              variant="gradient"
              onClick={() => {
                onApply(generated.workflow);
                onClose();
              }}
            >
              Load onto Canvas
            </Button>
          ) : (
            <Button variant="gradient" onClick={handleGenerate} disabled={loading || prompt.trim().length < 10}>
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Generate & Validate
            </Button>
          )}
        </div>
      </div>
    </Modal>
  );
};
