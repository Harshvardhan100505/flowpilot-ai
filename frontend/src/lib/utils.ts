import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDuration(ms?: number | null): string {
  if (ms === null || ms === undefined) return "—";
  if (ms < 1000) return `${Math.round(ms)} ms`;
  return `${(ms / 1000).toFixed(2)} s`;
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function extractErrorMessage(err: unknown, fallback = "Something went wrong."): string {
  if (typeof err === "object" && err !== null) {
    const anyErr = err as { response?: { data?: { error?: { message?: string }; detail?: string } }; message?: string };
    const apiMsg = anyErr.response?.data?.error?.message || anyErr.response?.data?.detail;
    if (apiMsg) return apiMsg;
    if (anyErr.message) return anyErr.message;
  }
  return fallback;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function statusBadgeTone(status?: string | null): string {
  switch ((status || "").toLowerCase()) {
    case "succeeded":
    case "connected":
    case "active":
    case "indexed":
      return "bg-emerald-50 text-emerald-700 border-emerald-200/80";
    case "mock_ready":
    case "configured":
    case "running":
    case "pending":
      return "bg-blue-50 text-blue-700 border-blue-200/80";
    case "failed":
    case "error":
      return "bg-rose-50 text-rose-700 border-rose-200/80";
    case "paused":
    case "skipped":
    case "draft":
    case "disconnected":
    default:
      return "bg-slate-100 text-slate-600 border-slate-200";
  }
}
