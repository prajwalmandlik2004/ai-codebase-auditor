"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ExternalLink, Loader2, Play } from "lucide-react";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn, scoreColor, timeAgo } from "@/lib/utils";
import type { AuditTriggerResponse, Repo } from "@/types";

export function RepoCard({ repo, onChanged }: { repo: Repo; onChanged?: () => void }) {
  const router = useRouter();
  const [running, setRunning] = useState(false);
  const summary = repo.audit_summary;
  const score = summary?.last_score ?? null;

  const runAudit = async () => {
    setRunning(true);
    try {
      const res = await api.post<AuditTriggerResponse>(`/repos/${repo.id}/audit`);
      router.push(`/dashboard/repos/${repo.id}/audit/${res.data.audit_run_id}`);
    } catch {
      setRunning(false);
      onChanged?.();
    }
  };

  return (
    <Card className="flex flex-col transition-shadow hover:shadow-md">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-2">
          <button
            onClick={() => router.push(`/dashboard/repos/${repo.id}`)}
            className="min-w-0 text-left"
          >
            <div className="truncate font-semibold hover:underline">
              {repo.full_name}
            </div>
            <div className="mt-1 flex flex-wrap items-center gap-2">
              {repo.language && <Badge variant="secondary">{repo.language}</Badge>}
              <span className="text-xs text-muted-foreground">
                {repo.default_branch}
              </span>
            </div>
          </button>
          <div
            className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full border-2 text-sm font-bold tabular-nums"
            style={{ borderColor: scoreColor(score), color: scoreColor(score) }}
          >
            {score ?? "—"}
          </div>
        </div>
      </CardHeader>
      <CardContent className="mt-auto flex items-center justify-between gap-2 pt-0">
        <div className="text-xs text-muted-foreground">
          {summary?.last_audit_at
            ? `Audited ${timeAgo(summary.last_audit_at)}`
            : "Never audited"}
          {summary?.last_status && summary.last_status !== "complete" && (
            <Badge
              variant="outline"
              className={cn(
                "ml-2",
                summary.last_status === "failed" && "border-red-500 text-red-500"
              )}
            >
              {summary.last_status}
            </Badge>
          )}
        </div>
        <div className="flex gap-1">
          <Button
            variant="ghost"
            size="icon"
            onClick={() =>
              window.open(`https://github.com/${repo.full_name}`, "_blank")
            }
            aria-label="Open on GitHub"
          >
            <ExternalLink className="h-4 w-4" />
          </Button>
          <Button size="sm" onClick={runAudit} disabled={running}>
            {running ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Play className="h-4 w-4" />
            )}
            Run Audit
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
