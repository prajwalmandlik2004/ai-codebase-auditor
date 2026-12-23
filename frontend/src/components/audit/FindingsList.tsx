"use client";

import { useEffect, useState } from "react";
import { Search, Inbox, Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { FindingCard } from "@/components/audit/FindingCard";
import type { Finding, FindingList } from "@/types";

const CATEGORIES = [
  { value: "all", label: "All categories" },
  { value: "smell", label: "Code Smell" },
  { value: "vulnerability", label: "Vulnerability" },
  { value: "dead_code", label: "Dead Code" },
  { value: "circular_dep", label: "Circular Dependency" },
  { value: "complexity", label: "Complexity" },
];

const SEVERITIES = [
  { value: "all", label: "All severities" },
  { value: "critical", label: "Critical" },
  { value: "warning", label: "Warning" },
  { value: "info", label: "Info" },
];

export function FindingsList({
  auditId,
  onGenerateFix,
  initialFile = "",
}: {
  auditId: string;
  onGenerateFix?: (finding: Finding) => void;
  initialFile?: string;
}) {
  const [data, setData] = useState<FindingList | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);

  const [category, setCategory] = useState("all");
  const [severity, setSeverity] = useState("all");
  const [fileSearch, setFileSearch] = useState(initialFile);
  const [page, setPage] = useState(1);
  const perPage = 25;

  const fetchFindings = async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, per_page: perPage };
      if (category !== "all") params.category = category;
      if (severity !== "all") params.severity = severity;
      if (fileSearch.trim()) params.file_path = fileSearch.trim();
      const res = await api.get<FindingList>(`/audits/${auditId}/findings`, { params });
      setData(res.data);
    } catch {
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFindings();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [auditId, category, severity, page, fileSearch]);

  const handleDismiss = async (finding: Finding) => {
    setBusyId(finding.id);
    try {
      await api.patch(`/findings/${finding.id}`, { is_resolved: !finding.is_resolved });
      await fetchFindings();
    } finally {
      setBusyId(null);
    }
  };

  const totalPages = data ? Math.max(1, Math.ceil(data.total / perPage)) : 1;

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 rounded-xl border bg-card p-4 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search by file path…"
            value={fileSearch}
            onChange={(e) => setFileSearch(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                setPage(1);
                fetchFindings();
              }
            }}
            className="pl-9"
          />
        </div>
        <Select
          value={category}
          onValueChange={(v) => {
            setCategory(v);
            setPage(1);
          }}
        >
          <SelectTrigger className="sm:w-48">
            <SelectValue placeholder="Category" />
          </SelectTrigger>
          <SelectContent>
            {CATEGORIES.map((c) => (
              <SelectItem key={c.value} value={c.value}>
                {c.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select
          value={severity}
          onValueChange={(v) => {
            setSeverity(v);
            setPage(1);
          }}
        >
          <SelectTrigger className="sm:w-44">
            <SelectValue placeholder="Severity" />
          </SelectTrigger>
          <SelectContent>
            {SEVERITIES.map((s) => (
              <SelectItem key={s.value} value={s.value}>
                {s.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {data && (
        <div className="text-sm text-muted-foreground">
          Showing {data.items.length} of {data.total} finding
          {data.total === 1 ? "" : "s"}
        </div>
      )}

      {loading ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-20 w-full rounded-xl" />
          ))}
        </div>
      ) : !data || data.items.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed py-16 text-center">
          <Inbox className="h-10 w-10 text-muted-foreground" />
          <p className="mt-3 font-medium">No findings match these filters</p>
          <p className="text-sm text-muted-foreground">
            Try clearing filters or running a new audit.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {data.items.map((finding) => (
            <FindingCard
              key={finding.id}
              finding={finding}
              onGenerateFix={onGenerateFix}
              onDismiss={handleDismiss}
              busy={busyId === finding.id}
            />
          ))}
        </div>
      )}

      {data && totalPages > 1 && (
        <div className="flex items-center justify-between pt-2">
          <Button
            variant="outline"
            size="sm"
            disabled={page <= 1 || loading}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
          >
            Previous
          </Button>
          <span className="text-sm text-muted-foreground">
            Page {page} of {totalPages}
          </span>
          <Button
            variant="outline"
            size="sm"
            disabled={page >= totalPages || loading}
            onClick={() => setPage((p) => p + 1)}
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Next"}
          </Button>
        </div>
      )}
    </div>
  );
}
