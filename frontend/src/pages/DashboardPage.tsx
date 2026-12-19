import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  ArrowUpRight,
  CheckCircle2,
  Clock,
  GitBranch,
  Loader2,
  PlugZap,
  Plus,
  XCircle,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { analyticsApi } from "@/services/api";
import type { DashboardAnalytics } from "@/types";
import { extractErrorMessage, formatDateTime, formatDuration } from "@/lib/utils";

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await analyticsApi.dashboard();
      setData(res);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load dashboard metrics."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center gap-2 text-sm text-slate-500">
        <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
        Loading live metrics from backend...
      </div>
    );
  }

  if (error || !data) {
    return (
      <Card className="p-6 text-center">
        <p className="text-sm text-rose-600">{error || "Unable to fetch analytics."}</p>
        <Button className="mt-4" variant="outline" onClick={load}>
          Retry
        </Button>
      </Card>
    );
  }

  const kpis = [
    {
      label: "Total Workflows",
      value: data.total_workflows,
      sub: `${data.active_workflows} active`,
      icon: GitBranch,
      tone: "bg-indigo-50 text-indigo-600",
    },
    {
      label: "Successful Executions",
      value: data.successful_executions,
      sub: `${data.success_rate_pct}% success rate`,
      icon: CheckCircle2,
      tone: "bg-emerald-50 text-emerald-600",
    },
    {
      label: "Failed Executions",
      value: data.failed_executions,
      sub: `${data.running_executions} running`,
      icon: XCircle,
      tone: "bg-rose-50 text-rose-600",
    },
    {
      label: "Avg Execution Time",
      value: formatDuration(data.avg_execution_duration_ms),
      sub: `${data.total_executions} total runs`,
      icon: Clock,
      tone: "bg-violet-50 text-violet-600",
    },
  ];

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Automation Overview
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Real-time metrics aggregated directly from your PostgreSQL workflow and execution records.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Button variant="outline" onClick={() => navigate("/demo")}>
            Trigger Support Demo
          </Button>
          <Button variant="gradient" onClick={() => navigate("/builder")}>
            <Plus className="h-4 w-4" />
            Create Workflow
          </Button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <Card key={kpi.label} className="transition-shadow hover:shadow-card">
              <CardContent className="p-5">
                <div className="flex items-start justify-between">
                  <div>
                    <div className="text-xs font-medium text-slate-500">{kpi.label}</div>
                    <div className="mt-2 text-2xl font-bold tracking-tight text-slate-900">
                      {kpi.value}
                    </div>
                    <div className="mt-1 text-xs text-slate-500">{kpi.sub}</div>
                  </div>
                  <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${kpi.tone}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Execution Success Rate (Last 7 Days)</CardTitle>
            <CardDescription>Daily succeeded vs. failed runs from execution history</CardDescription>
          </CardHeader>
          <CardContent className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.execution_trend} margin={{ top: 10, right: 12, left: -16, bottom: 0 }}>
                <defs>
                  <linearGradient id="fpSuccess" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#4f46e5" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="#4f46e5" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="fpFail" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#f43f5e" stopOpacity={0.22} />
                    <stop offset="95%" stopColor="#f43f5e" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis
                  dataKey="date"
                  tick={{ fontSize: 11, fill: "#64748b" }}
                  tickFormatter={(v: string) => v.slice(5)}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 11, fill: "#64748b" }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    borderRadius: 12,
                    border: "1px solid #e2e8f0",
                    boxShadow: "0 8px 24px rgba(15,23,42,0.08)",
                    fontSize: 12,
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="succeeded"
                  name="Succeeded"
                  stroke="#4f46e5"
                  strokeWidth={2}
                  fill="url(#fpSuccess)"
                />
                <Area
                  type="monotone"
                  dataKey="failed"
                  name="Failed"
                  stroke="#f43f5e"
                  strokeWidth={2}
                  fill="url(#fpFail)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <PlugZap className="h-4 w-4 text-indigo-600" />
              Top Integrations
            </CardTitle>
            <CardDescription>
              {data.connected_integrations_count} ready • {data.knowledge_documents_count} KB docs
            </CardDescription>
          </CardHeader>
          <CardContent className="h-[280px]">
            {data.top_integrations.every((i) => i.usage_count === 0) ? (
              <div className="flex h-full flex-col items-center justify-center text-center text-xs text-slate-400">
                No tool invocations recorded yet. Run a workflow to populate integration usage.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={data.top_integrations}
                  layout="vertical"
                  margin={{ top: 8, right: 16, left: 0, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "#64748b" }} />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={110}
                    tick={{ fontSize: 11, fill: "#334155" }}
                  />
                  <Tooltip
                    contentStyle={{
                      borderRadius: 12,
                      border: "1px solid #e2e8f0",
                      fontSize: 12,
                    }}
                  />
                  <Bar dataKey="usage_count" name="Calls" fill="#6366f1" radius={[0, 8, 8, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Recent Activity */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-indigo-600" />
              Recent Workflow Activity
            </CardTitle>
            <CardDescription>Latest executions across all owned workflows</CardDescription>
          </div>
          <Button variant="ghost" size="sm" onClick={() => navigate("/executions")}>
            View all
            <ArrowUpRight className="h-3.5 w-3.5" />
          </Button>
        </CardHeader>
        <CardContent>
          {data.recent_activity.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-200 p-8 text-center text-sm text-slate-500">
              No executions yet. Run the <strong>AI Customer Support Automation</strong> workflow to see live logs here.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-100 text-xs font-medium text-slate-400">
                    <th className="pb-2.5">Workflow</th>
                    <th className="pb-2.5">Execution ID</th>
                    <th className="pb-2.5">Trigger</th>
                    <th className="pb-2.5">Status</th>
                    <th className="pb-2.5">Duration</th>
                    <th className="pb-2.5 text-right">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.recent_activity.map((item) => (
                    <tr
                      key={item.execution_id}
                      onClick={() => navigate(`/executions?selected=${item.execution_id}`)}
                      className="cursor-pointer transition-colors hover:bg-slate-50"
                    >
                      <td className="py-3 font-medium text-slate-900">{item.workflow_name}</td>
                      <td className="py-3 font-mono text-xs text-slate-500">
                        {item.execution_id.slice(0, 8)}…
                      </td>
                      <td className="py-3 text-xs capitalize text-slate-600">{item.trigger_source}</td>
                      <td className="py-3">
                        <Badge status={item.status}>{item.status}</Badge>
                      </td>
                      <td className="py-3 text-xs text-slate-600">
                        {formatDuration(item.duration_ms)}
                      </td>
                      <td className="py-3 text-right text-xs text-slate-500">
                        {formatDateTime(item.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};
