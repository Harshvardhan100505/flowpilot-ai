import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { Badge } from "@/components/ui/badge";
import { NodePalette } from "@/features/workflows/NodePalette";
import { LoginPage } from "@/pages/LoginPage";
import { AuthProvider } from "@/hooks/useAuth";

describe("FlowPilot AI UI Components", () => {
  it("renders status badges with expected text", () => {
    render(<Badge status="succeeded">succeeded</Badge>);
    expect(screen.getByText("succeeded")).toBeInTheDocument();
  });

  it("renders all 8 workflow node types in NodePalette", () => {
    render(<NodePalette onAddNode={() => {}} />);
    expect(screen.getByText("Trigger")).toBeInTheDocument();
    expect(screen.getByText("AI Agent")).toBeInTheDocument();
    expect(screen.getByText("API Request")).toBeInTheDocument();
    expect(screen.getByText("Database Query")).toBeInTheDocument();
    expect(screen.getByText("Conditional Branch")).toBeInTheDocument();
    expect(screen.getByText("Data Transform")).toBeInTheDocument();
    expect(screen.getByText("Notification")).toBeInTheDocument();
    expect(screen.getByText("End")).toBeInTheDocument();
  });

  it("renders LoginPage sign-in form", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>
    );
    expect(screen.getByText("Sign in to your workspace")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument();
  });
});
