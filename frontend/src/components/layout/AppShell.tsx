import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BookOpen,
  GitBranch,
  LayoutDashboard,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  PlugZap,
  Plus,
  Sparkles,
  Webhook,
  Workflow,
  X,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/workflows", label: "Workflows", icon: GitBranch },
  { to: "/builder", label: "Visual Builder", icon: Workflow },
  { to: "/demo", label: "Support Demo", icon: Webhook },
  { to: "/executions", label: "Executions", icon: Activity },
  { to: "/integrations", label: "Integrations", icon: PlugZap },
  { to: "/knowledge", label: "Knowledge Base", icon: BookOpen },
];

export const AppShell: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const renderSidebarContent = (isMobile = false) => (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center justify-between border-b border-slate-100 px-4">
        <div className="flex items-center gap-2.5 overflow-hidden">
          <div className="flowpilot-gradient flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-white shadow-sm">
            <Sparkles className="h-4 w-4" />
          </div>
          {(!collapsed || isMobile) && (
            <div className="min-w-0">
              <div className="truncate text-sm font-bold tracking-tight text-slate-900">
                FlowPilot <span className="flowpilot-gradient-text">AI</span>
              </div>
              <div className="truncate text-[10px] font-medium text-slate-400">
                Enterprise Automation
              </div>
            </div>
          )}
        </div>
        {isMobile ? (
          <button
            onClick={() => setMobileOpen(false)}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100"
          >
            <X className="h-4 w-4" />
          </button>
        ) : (
          <button
            onClick={() => setCollapsed((v) => !v)}
            className="hidden rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 lg:inline-flex"
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? (
              <PanelLeftOpen className="h-4 w-4" />
            ) : (
              <PanelLeftClose className="h-4 w-4" />
            )}
          </button>
        )}
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all",
                isActive
                  ? "bg-indigo-50/90 text-indigo-700 shadow-sm"
                  : "text-slate-600 hover:bg-slate-100/80 hover:text-slate-900",
                collapsed && !isMobile && "justify-center px-2"
              )
            }
            title={collapsed && !isMobile ? label : undefined}
          >
            <Icon className="h-[18px] w-[18px] shrink-0" />
            {(!collapsed || isMobile) && <span className="truncate">{label}</span>}
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-slate-100 p-3">
        {(!collapsed || isMobile) ? (
          <div className="flex items-center justify-between gap-2 rounded-xl bg-slate-50 p-2.5">
            <div className="min-w-0">
              <div className="truncate text-xs font-semibold text-slate-900">
                {user?.full_name || "Operator"}
              </div>
              <div className="truncate text-[11px] text-slate-500">{user?.email}</div>
            </div>
            <button
              onClick={handleLogout}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-white hover:text-rose-600"
              title="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        ) : (
          <button
            onClick={handleLogout}
            className="flex w-full items-center justify-center rounded-xl p-2.5 text-slate-500 hover:bg-slate-100 hover:text-rose-600"
            title="Sign out"
          >
            <LogOut className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F7F8FC]">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden shrink-0 border-r border-slate-200/80 bg-white transition-all duration-200 lg:flex lg:flex-col",
          collapsed ? "w-[72px]" : "w-[248px]"
        )}
      >
        {renderSidebarContent(false)}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/35" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-[260px] bg-white shadow-xl">
            {renderSidebarContent(true)}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200/80 bg-white/90 px-4 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden items-center gap-2 rounded-full border border-emerald-200/70 bg-emerald-50/70 px-3 py-1 text-[11px] font-medium text-emerald-700 sm:flex">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              API Connected
            </div>
          </div>
          <div className="flex items-center gap-2.5">
            <Button variant="outline" size="sm" onClick={() => navigate("/demo")}>
              <Webhook className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Run Demo</span>
            </Button>
            <Button variant="gradient" size="sm" onClick={() => navigate("/builder")}>
              <Plus className="h-3.5 w-3.5" />
              Create Workflow
            </Button>
          </div>
        </header>

        <main className="flex-1 overflow-x-hidden p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
