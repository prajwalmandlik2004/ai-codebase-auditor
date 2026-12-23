"use client";

import { FolderGit2, ListChecks, AlertTriangle, Gauge } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { scoreColor } from "@/lib/utils";
import type { Repo } from "@/types";

export function StatsOverview({ repos }: { repos: Repo[] }) {
  const totalRepos = repos.length;
  const totalAudits = repos.reduce(
    (sum, r) => sum + (r.audit_summary?.total_audits ?? 0),
    0
  );
  const totalFindings = repos.reduce(
    (sum, r) => sum + (r.audit_summary?.total_findings ?? 0),
    0
  );
  const scored = repos
    .map((r) => r.audit_summary?.last_score)
    .filter((s): s is number => s != null);
  const avgScore =
    scored.length > 0
      ? Math.round(scored.reduce((a, b) => a + b, 0) / scored.length)
      : null;

  const stats = [
    { label: "Connected Repos", value: totalRepos, icon: FolderGit2, color: "text-sky-500", bg: "bg-sky-500/10" },
    { label: "Total Audits", value: totalAudits, icon: ListChecks, color: "text-violet-500", bg: "bg-violet-500/10" },
    { label: "Total Findings", value: totalFindings, icon: AlertTriangle, color: "text-amber-500", bg: "bg-amber-500/10" },
  ];

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {stats.map((stat) => {
        const Icon = stat.icon;
        return (
          <Card key={stat.label}>
            <CardContent className="flex items-center gap-4 pt-6">
              <div className={`rounded-lg p-3 ${stat.bg}`}>
                <Icon className={`h-6 w-6 ${stat.color}`} />
              </div>
              <div>
                <div className="text-2xl font-bold tabular-nums">{stat.value}</div>
                <div className="text-sm text-muted-foreground">{stat.label}</div>
              </div>
            </CardContent>
          </Card>
        );
      })}
      <Card>
        <CardContent className="flex items-center gap-4 pt-6">
          <div className="rounded-lg bg-emerald-500/10 p-3">
            <Gauge className="h-6 w-6 text-emerald-500" />
          </div>
          <div>
            <div
              className="text-2xl font-bold tabular-nums"
              style={{ color: avgScore != null ? scoreColor(avgScore) : undefined }}
            >
              {avgScore ?? "—"}
            </div>
            <div className="text-sm text-muted-foreground">Avg Health Score</div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
