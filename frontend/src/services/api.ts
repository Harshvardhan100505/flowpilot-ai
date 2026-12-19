import axios from "axios";
import type {
  AuthResponse,
  DashboardAnalytics,
  ExecutionDetail,
  ExecutionSummary,
  GenerateWorkflowResponse,
  IntegrationItem,
  IntegrationTestResult,
  KnowledgeDocument,
  KnowledgeSearchResponse,
  SampleCustomer,
  User,
  WorkflowDefinition,
  WorkflowDetail,
  WorkflowSummary,
  WorkflowValidationResponse,
} from "@/types";

const TOKEN_KEY = "flowpilot_access_token";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
  timeout: 45000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && !window.location.pathname.startsWith("/login")) {
      localStorage.removeItem(TOKEN_KEY);
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export const tokenStorage = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export const authApi = {
  login: async (email: string, password: string) =>
    (await api.post<AuthResponse>("/auth/login", { email, password })).data,
  register: async (full_name: string, email: string, password: string) =>
    (await api.post<AuthResponse>("/auth/register", { full_name, email, password })).data,
  me: async () => (await api.get<User>("/auth/me")).data,
};

export const analyticsApi = {
  dashboard: async () => (await api.get<DashboardAnalytics>("/analytics/dashboard")).data,
};

export const workflowsApi = {
  list: async () => (await api.get<WorkflowSummary[]>("/workflows")).data,
  get: async (id: string) => (await api.get<WorkflowDetail>(`/workflows/${id}`)).data,
  create: async (payload: Partial<WorkflowDetail>) =>
    (await api.post<WorkflowDetail>("/workflows", payload)).data,
  update: async (id: string, payload: Partial<WorkflowDetail>) =>
    (await api.put<WorkflowDetail>(`/workflows/${id}`, payload)).data,
  remove: async (id: string) => {
    await api.delete(`/workflows/${id}`);
  },
  validate: async (definition: WorkflowDefinition) =>
    (await api.post<WorkflowValidationResponse>("/workflows/validate", definition)).data,
  demoTemplate: async () =>
    (await api.get<{ source: string; llm_generated: boolean; workflow: WorkflowDefinition }>(
      "/workflows/templates/support-demo"
    )).data,
};

export const aiApi = {
  generateWorkflow: async (prompt: string, workflow_name?: string) =>
    (await api.post<GenerateWorkflowResponse>("/ai/generate-workflow", { prompt, workflow_name })).data,
  chat: async (message: string, use_knowledge_base = true) =>
    (await api.post<{ reply: string; model_used: string; tool_calls: unknown[]; sources: unknown[] }>(
      "/ai/chat",
      { message, use_knowledge_base }
    )).data,
};

export const executionsApi = {
  list: async (params?: { status?: string; search?: string; workflow_id?: string }) =>
    (await api.get<ExecutionSummary[]>("/executions", { params })).data,
  get: async (id: string) => (await api.get<ExecutionDetail>(`/executions/${id}`)).data,
  run: async (workflow_id: string, input_payload: Record<string, unknown> = {}, trigger_source = "manual") =>
    (await api.post<ExecutionDetail>("/executions/run", { workflow_id, input_payload, trigger_source })).data,
  retry: async (id: string) => (await api.post<ExecutionDetail>(`/executions/${id}/retry`)).data,
  downloadReport: async (id: string) => {
    const resp = await api.get(`/executions/${id}/report`, { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([resp.data], { type: "application/json" }));
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `flowpilot-execution-${id.slice(0, 8)}.json`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
  triggerDemoSupport: async (payload: {
    customer_email: string;
    subject: string;
    message: string;
    channel: string;
  }) => (await api.post<ExecutionDetail>("/executions/demo/support-webhook", payload)).data,
};

export const integrationsApi = {
  list: async () => (await api.get<IntegrationItem[]>("/integrations")).data,
  save: async (payload: {
    provider: IntegrationItem["provider"];
    name: string;
    description: string;
    config_public: Record<string, unknown>;
    secrets: Record<string, unknown>;
  }) => (await api.post<IntegrationItem>("/integrations", payload)).data,
  test: async (id: string) => (await api.post<IntegrationTestResult>(`/integrations/${id}/test`)).data,
  sampleCustomers: async () =>
    (await api.get<{ customers: SampleCustomer[] }>("/integrations/customers/sample")).data.customers,
};

export const knowledgeApi = {
  list: async () => (await api.get<KnowledgeDocument[]>("/knowledge/documents")).data,
  upload: async (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return (
      await api.post<KnowledgeDocument>("/knowledge/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      })
    ).data;
  },
  search: async (query: string, top_k = 5) =>
    (await api.post<KnowledgeSearchResponse>("/knowledge/search", { query, top_k })).data,
  remove: async (id: string) => {
    await api.delete(`/knowledge/documents/${id}`);
  },
};
