import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { AuthProvider } from "@/hooks/useAuth";
import { DashboardPage } from "@/pages/DashboardPage";
import { DemoSupportPage } from "@/pages/DemoSupportPage";
import { ExecutionsPage } from "@/pages/ExecutionsPage";
import { IntegrationsPage } from "@/pages/IntegrationsPage";
import { KnowledgeBasePage } from "@/pages/KnowledgeBasePage";
import { LoginPage } from "@/pages/LoginPage";
import { WorkflowBuilderPage } from "@/pages/WorkflowBuilderPage";
import { WorkflowsListPage } from "@/pages/WorkflowsListPage";

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <AppShell />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="workflows" element={<WorkflowsListPage />} />
            <Route path="builder" element={<WorkflowBuilderPage />} />
            <Route path="builder/:id" element={<WorkflowBuilderPage />} />
            <Route path="demo" element={<DemoSupportPage />} />
            <Route path="executions" element={<ExecutionsPage />} />
            <Route path="integrations" element={<IntegrationsPage />} />
            <Route path="knowledge" element={<KnowledgeBasePage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
