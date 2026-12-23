import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(value?: string | Date | null): string {
  if (!value) return "—";
  const date = typeof value === "string" ? new Date(value) : value;
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function formatDateTime(value?: string | Date | null): string {
  if (!value) return "—";
  const date = typeof value === "string" ? new Date(value) : value;
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function timeAgo(value?: string | Date | null): string {
  if (!value) return "never";
  const date = typeof value === "string" ? new Date(value) : value;
  const seconds = Math.floor((Date.now() - date.getTime()) / 1000);
  if (Number.isNaN(seconds)) return "never";
  const intervals: [number, string][] = [
    [31536000, "year"],
    [2592000, "month"],
    [86400, "day"],
    [3600, "hour"],
    [60, "minute"],
  ];
  for (const [secs, label] of intervals) {
    const count = Math.floor(seconds / secs);
    if (count >= 1) return `${count} ${label}${count > 1 ? "s" : ""} ago`;
  }
  return "just now";
}

export function truncateSha(sha?: string | null): string {
  if (!sha) return "—";
  return sha.slice(0, 7);
}

export function scoreColor(score: number | null | undefined): string {
  if (score == null) return "hsl(var(--muted-foreground))";
  if (score >= 70) return "#10b981"; // emerald-500
  if (score >= 40) return "#f59e0b"; // amber-500
  return "#ef4444"; // red-500
}

export function severityColor(severity: string): {
  text: string;
  bg: string;
  ring: string;
} {
  switch (severity) {
    case "critical":
      return { text: "text-red-600 dark:text-red-400", bg: "bg-red-50 dark:bg-red-950/40", ring: "ring-red-500/30" };
    case "warning":
      return { text: "text-amber-600 dark:text-amber-400", bg: "bg-amber-50 dark:bg-amber-950/40", ring: "ring-amber-500/30" };
    default:
      return { text: "text-blue-600 dark:text-blue-400", bg: "bg-blue-50 dark:bg-blue-950/40", ring: "ring-blue-500/30" };
  }
}

export const CATEGORY_LABELS: Record<string, string> = {
  smell: "Code Smell",
  vulnerability: "Vulnerability",
  dead_code: "Dead Code",
  circular_dep: "Circular Dependency",
  complexity: "Complexity",
};

export const NODE_TYPE_COLORS: Record<string, string> = {
  python: "#3b82f6",
  javascript: "#f59e0b",
  typescript: "#0ea5e9",
  config: "#9ca3af",
  other: "#a78bfa",
};
