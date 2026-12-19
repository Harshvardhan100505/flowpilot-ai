import {
  BellRing,
  Bot,
  Database,
  Flag,
  GitBranch,
  Globe,
  Shuffle,
  Zap,
  type LucideIcon,
} from "lucide-react";
import type { NodeType } from "@/types";

export interface NodeMetaItem {
  type: NodeType;
  label: string;
  shortDesc: string;
  icon: LucideIcon;
  accentBg: string;
  accentText: string;
  borderAccent: string;
  defaultConfig: Record<string, unknown>;
}

export const NODE_META: Record<NodeType, NodeMetaItem> = {
  trigger: {
    type: "trigger",
    label: "Trigger",
    shortDesc: "Webhook or manual entry point",
    icon: Zap,
    accentBg: "bg-indigo-50",
    accentText: "text-indigo-600",
    borderAccent: "border-t-indigo-500",
    defaultConfig: { trigger_type: "webhook", endpoint: "/api/webhooks/support" },
  },
  ai_agent: {
    type: "ai_agent",
    label: "AI Agent",
    shortDesc: "Classify, summarize, or reason",
    icon: Bot,
    accentBg: "bg-violet-50",
    accentText: "text-violet-600",
    borderAccent: "border-t-violet-500",
    defaultConfig: {
      task: "classify",
      prompt: "Classify the support request priority and suggest a reply.",
      labels: ["Low", "Medium", "High"],
      allow_rule_based_fallback: true,
    },
  },
  api_request: {
    type: "api_request",
    label: "API Request",
    shortDesc: "Controlled HTTP call with timeout",
    icon: Globe,
    accentBg: "bg-blue-50",
    accentText: "text-blue-600",
    borderAccent: "border-t-blue-500",
    defaultConfig: { method: "GET", url: "https://httpbin.org/get", timeout_seconds: 10 },
  },
  database_query: {
    type: "database_query",
    label: "Database Query",
    shortDesc: "Safe customer or FAISS lookup",
    icon: Database,
    accentBg: "bg-cyan-50",
    accentText: "text-cyan-700",
    borderAccent: "border-t-cyan-500",
    defaultConfig: { operation: "customer_lookup", email: "{{input.customer_email}}" },
  },
  conditional_branch: {
    type: "conditional_branch",
    label: "Conditional Branch",
    shortDesc: "Route true/false execution paths",
    icon: GitBranch,
    accentBg: "bg-amber-50",
    accentText: "text-amber-600",
    borderAccent: "border-t-amber-500",
    defaultConfig: { field: "ai_triage.priority", operator: "equals", value: "High" },
  },
  data_transformation: {
    type: "data_transformation",
    label: "Data Transform",
    shortDesc: "Map & normalize node fields",
    icon: Shuffle,
    accentBg: "bg-teal-50",
    accentText: "text-teal-600",
    borderAccent: "border-t-teal-500",
    defaultConfig: { mapping: { email: "{{input.customer_email}}" } },
  },
  notification: {
    type: "notification",
    label: "Notification",
    shortDesc: "Send email (SMTP or local mock)",
    icon: BellRing,
    accentBg: "bg-fuchsia-50",
    accentText: "text-fuchsia-600",
    borderAccent: "border-t-fuchsia-500",
    defaultConfig: {
      channel: "email",
      to: "support-team@flowpilot.local",
      subject: "Workflow Alert",
      body: "Automated alert triggered by FlowPilot AI.",
    },
  },
  end: {
    type: "end",
    label: "End",
    shortDesc: "Finish run & save output",
    icon: Flag,
    accentBg: "bg-emerald-50",
    accentText: "text-emerald-600",
    borderAccent: "border-t-emerald-500",
    defaultConfig: { summary_fields: [] },
  },
};

export const NODE_TYPE_LIST = Object.values(NODE_META);
