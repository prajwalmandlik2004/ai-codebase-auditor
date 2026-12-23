"use client";

import Link from "next/link";
import { Activity } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { scoreColor, timeAgo } from "@/lib/utils";
import type { Repo } from "@/types";

export function RecentActivity({ repos }: { repos: Repo[] }) {
  const activity = repos
    .filter((r) => r.audit_summary?.last_audit_at)
    .sort(
      (a, b) =>
        new Date(b.audit_summary!.last_audit_at!).getTime() -
        new Date(a.audit_summary!.last_audit_at!).getTime()
    )
    .slice(0, 8);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <Activity className="h-4 w-4" />
          Recent Activity
        </CardTitle>
      </CardHeader>
      <CardContent>
        {activity.length === 0 ? (
          <p className="py-6 text-center text-sm text-muted-foreground">
            No audits yet. Run your first audit to see activity here.
          </p>
        ) : (
          <ul className="space-y-3">
            {activity.map((repo) => {
              const s = repo.audit_summary!;
              return (
                <li key={repo.id}>
                  <Link
                    href={
                      s.last_audit_id
                        ? `/dashboard/repos/${repo.id}/audit/${s.last_audit_id}`
                        : `/dashboard/repos/${repo.id}`
                    }
                    className="flex items-center justify-between gap-3 rounded-lg px-2 py-2 transition-colors hover:bg-accent"
                  >
                    <div className="min-w-0">
                      <div className="truncate text-sm font-medium">{repo.full_name}</div>
                      <div className="text-xs text-muted-foreground">
                        {timeAgo(s.last_audit_at)} · {s.last_status}
                      </div>
                    </div>
                    <span
                      className="shrink-0 text-sm font-bold tabular-nums"
                      style={{ color: scoreColor(s.last_score) }}
                    >
                      {s.last_score ?? "—"}
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
