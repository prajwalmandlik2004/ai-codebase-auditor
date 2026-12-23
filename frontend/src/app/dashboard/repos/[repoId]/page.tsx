"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  ExternalLink,
  GitBranch,
  Loader2,
  Play,
  TrendingUp,
} from "lucide-react";
import { api } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Skeleton } from "@/components/ui/skeleton";
import { TrendChart } from "@/components/charts/TrendChart";
import {
  cn,
  formatDateTime,
  scoreColor,
  truncateSha,
} from "@/lib/utils";
import type { AuditList, AuditTriggerResponse, Repo, TrendsResponse } from "@/types";

export default function RepoDetailPage({
  params,
}: {
  params: { repoId: string };
}) {
  const { repoId } = params;
  const router = useRouter();
  const [repo, setRepo] = useState<Repo | null>(null);
  const [audits, setAudits] = useState<AuditList | null>(null);
  const [trends, setTrends] = useState<TrendsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [repoRes, auditRes, trendRes] = await Promise.all([
        api.get<Repo>(`/repos/${repoId}`),
        api.get<AuditList>(`/repos/${repoId}/audits`, { params: { per_page: 20 } }),
        api.get<TrendsResponse>(`/repos/${repoId}/trends`),
      ]);
      setRepo(repoRes.data);
      setAudits(auditRes.data);
      setTrends(trendRes.data);
    } catch {
      setRepo(null);
    } finally {
      setLoading(false);
    }
  }, [repoId]);

  useEffect(() => {
    load();
  }, [load]);

  const runAudit = async () => {
    setRunning(true);
    try {
      const res = await api.post<AuditTriggerResponse>(`/repos/${repoId}/audit`);
      router.push(`/dashboard/repos/${repoId}/audit/${res.data.audit_run_id}`);
    } catch {
      setRunning(false);
    }
  };

  const summary = repo?.audit_summary;
  const TrendIcon =
    trends?.trend_direction === "up"
      ? ArrowUpRight
      : trends?.trend_direction === "down"
      ? ArrowDownRight
      : ArrowRight;

  return (
    <>
      <Header
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: repo?.full_name ?? "Repository" },
        ]}
      />
      <main className="flex-1 space-y-6 p-4 md:p-8">
        {loading ? (
          <Skeleton className="h-24 w-full rounded-xl" />
        ) : !repo ? (
          <div className="rounded-xl border border-dashed py-16 text-center text-muted-foreground">
            Repository not found.
          </div>
        ) : (
          <>
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-2xl font-bold tracking-tight">{repo.full_name}</h1>
                  <a
                    href={repo.html_url ?? `https://github.com/${repo.full_name}`}
                    target="_blank"
                    rel="noreferrer"
                    className="text-muted-foreground hover:text-foreground"
                  >
                    <ExternalLink className="h-4 w-4" />
                  </a>
                </div>
                <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
                  {repo.language && <Badge variant="secondary">{repo.language}</Badge>}
                  <span className="inline-flex items-center gap-1">
                    <GitBranch className="h-3.5 w-3.5" />
                    {repo.default_branch}
                  </span>
                  <span>Connected {formatDateTime(repo.created_at)}</span>
                </div>
              </div>
              <Button onClick={runAudit} disabled={running}>
                {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                Run New Audit
              </Button>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard label="Total Audits" value={summary?.total_audits ?? 0} />
              <StatCard
                label="Last Score"
                value={summary?.last_score ?? "—"}
                color={scoreColor(summary?.last_score)}
              />
              <StatCard label="Total Findings" value={summary?.total_findings ?? 0} />
              <Card>
                <CardContent className="pt-6">
                  <div className="text-sm text-muted-foreground">Trend</div>
                  <div
                    className={cn(
                      "mt-1 flex items-center gap-1 text-2xl font-bold",
                      trends?.trend_direction === "up" && "text-emerald-500",
                      trends?.trend_direction === "down" && "text-red-500"
                    )}
                  >
                    <TrendIcon className="h-5 w-5" />
                    {trends ? (trends.delta > 0 ? `+${trends.delta}` : trends.delta) : 0}
                  </div>
                </CardContent>
              </Card>
            </div>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <TrendingUp className="h-4 w-4" />
                  Score history
                </CardTitle>
              </CardHeader>
              <CardContent>
                <TrendChart points={trends?.points ?? []} height={220} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex-row items-center justify-between">
                <CardTitle className="text-base">Audit history</CardTitle>
                <Link
                  href={`/dashboard/repos/${repoId}/trends`}
                  className="text-sm text-muted-foreground hover:text-foreground"
                >
                  View trends →
                </Link>
              </CardHeader>
              <CardContent>
                {!audits || audits.items.length === 0 ? (
                  <p className="py-8 text-center text-sm text-muted-foreground">
                    No audits yet. Run your first audit to see results here.
                  </p>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Date</TableHead>
                        <TableHead>Commit</TableHead>
                        <TableHead>Trigger</TableHead>
                        <TableHead>Score</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead />
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {audits.items.map((audit) => (
                        <TableRow key={audit.id}>
                          <TableCell>{formatDateTime(audit.created_at)}</TableCell>
                          <TableCell className="font-mono text-xs">
                            {truncateSha(audit.commit_sha)}
                          </TableCell>
                          <TableCell>
                            <Badge variant="outline">{audit.trigger_type}</Badge>
                          </TableCell>
                          <TableCell
                            className="font-bold tabular-nums"
                            style={{ color: scoreColor(audit.overall_score) }}
                          >
                            {audit.overall_score ?? "—"}
                          </TableCell>
                          <TableCell>
                            <StatusBadge status={audit.status} />
                          </TableCell>
                          <TableCell className="text-right">
                            <Button asChild variant="ghost" size="sm">
                              <Link
                                href={`/dashboard/repos/${repoId}/audit/${audit.id}`}
                              >
                                View Results
                              </Link>
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </>
        )}
      </main>
    </>
  );
}

function StatCard({
  label,
  value,
  color,
}: {
  label: string;
  value: number | string;
  color?: string;
}) {
  return (
    <Card>
      <CardContent className="pt-6">
        <div className="text-sm text-muted-foreground">{label}</div>
        <div className="mt-1 text-2xl font-bold tabular-nums" style={{ color }}>
          {value}
        </div>
      </CardContent>
    </Card>
  );
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    complete: "border-emerald-500 text-emerald-600",
    failed: "border-red-500 text-red-600",
    analyzing: "border-sky-500 text-sky-600",
    parsing: "border-sky-500 text-sky-600",
    cloning: "border-sky-500 text-sky-600",
    queued: "border-muted-foreground text-muted-foreground",
  };
  return (
    <Badge variant="outline" className={cn("capitalize", map[status])}>
      {status}
    </Badge>
  );
}
