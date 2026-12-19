export type NodeType =
  | "trigger"
  | "ai_agent"
  | "api_request"
  | "database_query"
  | "conditional_branch"
  | "data_transformation"
  | "notification"
  | "end";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface WorkflowNodeDTO {
  id: string;
  type: NodeType;
  label: string;
  position_x: number;
  position_y: number;
  config: Record<string, unknown>;
  input_mapping: Record<string, unknown>;
  output_mapping: Record<string, unknown>;
  status?: string;
  last_error?: string | null;
}

export interface WorkflowEdgeDTO {
  id: string;
  source: string;
  target: string;
  source_handle?: string | null;
  target_handle?: string | null;
  condition_label?: string | null;
}

export interface WorkflowSummary {
  id: string;
  name: string;
  description: string;
  status: "draft" | "active" | "paused" | "archived";
  is_active: boolean;
  version: number;
  trigger_type: string;
  tags: string[];
  node_count: number;
  edge_count: number;
  last_execution_status?: string | null;
  last_execution_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface WorkflowDetail extends WorkflowSummary {
  nodes: WorkflowNodeDTO[];
  edges: WorkflowEdgeDTO[];
}

export interface WorkflowDefinition {
  name: string;
  description: string;
  trigger_type: string;
  tags: string[];
  nodes: WorkflowNodeDTO[];
  edges: WorkflowEdgeDTO[];
}

export interface WorkflowValidationResponse {
  valid: boolean;
  errors: string[];
  warnings: string[];
  execution_order: string[];
}

export interface GenerateWorkflowResponse {
  workflow: WorkflowDefinition;
  validation: WorkflowValidationResponse;
  model_used: string;
  provider: string;
  warnings: string[];
}

export interface ExecutionStep {
  id: string;
  node_key: string;
  node_type: string;
  node_label: string;
  step_order: number;
  status: string;
  input_data?: Record<string, unknown> | null;
  output_data?: Record<string, unknown> | null;
  error_message?: string | null;
  started_at?: string | null;
  ended_at?: string | null;
  duration_ms?: number | null;
}

export interface ExecutionLog {
  id: string;
  node_key?: string | null;
  level: string;
  message: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface ExecutionSummary {
  id: string;
  workflow_id: string;
  workflow_name_snapshot: string;
  trigger_source: string;
  status: string;
  error_message?: string | null;
  retry_of_execution_id?: string | null;
  started_at?: string | null;
  ended_at?: string | null;
  duration_ms?: number | null;
  created_at: string;
}

export interface ExecutionDetail extends ExecutionSummary {
  input_payload: Record<string, unknown>;
  output_payload?: Record<string, unknown> | null;
  steps: ExecutionStep[];
  logs: ExecutionLog[];
}

export interface IntegrationItem {
  id: string;
  provider: "rest_api" | "postgresql" | "openai" | "webhook" | "email";
  name: string;
  description: string;
  status: string;
  config_public: Record<string, unknown>;
  has_secrets: boolean;
  secret_keys_configured: string[];
  last_tested_at?: string | null;
  last_success_at?: string | null;
  last_error?: string | null;
  usage_count: number;
  created_at: string;
  updated_at: string;
}

export interface IntegrationTestResult {
  integration_id: string;
  status: string;
  connected: boolean;
  message: string;
  mock_mode: boolean;
  checked_at: string;
  details: Record<string, unknown>;
}

export interface KnowledgeDocument {
  id: string;
  filename: string;
  content_type: string;
  file_size_bytes: number;
  chunk_count: number;
  embedding_model: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeSearchResult {
  chunk_id: string;
  document_id: string;
  source_document: string;
  chunk_index: number;
  content: string;
  similarity_score: number;
  metadata: Record<string, unknown>;
}

export interface KnowledgeSearchResponse {
  query: string;
  top_k: number;
  vector_backend: string;
  embedding_model: string;
  results: KnowledgeSearchResult[];
}

export interface DashboardAnalytics {
  total_workflows: number;
  active_workflows: number;
  total_executions: number;
  successful_executions: number;
  failed_executions: number;
  running_executions: number;
  success_rate_pct: number;
  avg_execution_duration_ms: number;
  knowledge_documents_count: number;
  connected_integrations_count: number;
  execution_trend: {
    date: string;
    succeeded: number;
    failed: number;
    total: number;
    success_rate: number;
  }[];
  top_integrations: {
    name: string;
    provider: string;
    status: string;
    usage_count: number;
  }[];
  recent_activity: {
    execution_id: string;
    workflow_id: string;
    workflow_name: string;
    status: string;
    trigger_source: string;
    duration_ms?: number | null;
    created_at: string;
  }[];
}

export interface SampleCustomer {
  id: string;
  email: string;
  full_name: string;
  company: string;
  plan_tier: string;
  account_status: string;
  lifetime_value: number;
  open_tickets: number;
}
