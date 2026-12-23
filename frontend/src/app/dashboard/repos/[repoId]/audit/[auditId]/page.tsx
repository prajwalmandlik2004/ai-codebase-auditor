"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { GitGraph, ListChecks, Wand2 } from "lucide-react";
import { api } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { AuditProgress } from "@/components/audit/AuditProgress";
import { AuditSummary } from "@/components/audit/AuditSummary";
import { FindingCard } from "@/components/audit/FindingCard";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { AuditRun, Finding, FindingList } from "@/types";

export default function AuditResultsPage({
  params,
}: {
  params: { repoId: string; auditId: string };
}) {
  const { repoId, auditId } = params;
  const [audit, setAudit] = useState<AuditRun | null>(null);
  const [topFindings, setTopFindings] = useState<Finding[]>([]);
  const [loading, setLoading] = useState(true);

  const loadAudit = useCallback(async () => {
    try {
      const res = await api.get<AuditRun>(`/audits/${auditId}`);
      setAudit(res.data);
      if (res.data.status === "complete") {
        const findingsRes = await api.get<FindingList>(
          `/audits/${auditId}/findings`,
          { params: { severity: "critical", per_page: 5 } }
        );
        setTopFindings(findingsRes.data.items);
      }
    } catch {
      setAudit(null);
    } finally {
      setLoading(false);
    }
  }, [auditId]);

  useEffect(() => {
    loadAudit();
  }, [loadAudit]);

  const base = `/dashboard/repos/${repoId}/audit/${auditId}`;
  const inProgress =
    audit && !["complete", "failed"].includes(audit.status);

  return (
    <>
      <Header
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: "Repository", href: `/dashboard/repos/${repoId}` },
          { label: "Audit" },
        ]}
      />
      <main className="flex-1 space-y-6 p-4 md:p-8">
        {loading ? (
          <Skeleton className="mx-auto h-64 max-w-2xl rounded-xl" />
        ) : !audit ? (
          <div className="rounded-xl border border-dashed py-16 text-center text-muted-foreground">
            Audit not found.
          </div>
        ) : inProgress ? (
          <div className="py-8">
            <h1 className="mb-6 text-center text-xl font-semibold">
              Audit in progress
            </h1>
            <AuditProgress
              auditId={audit.id}
              initialStatus={audit.status}
              initialProgress={audit.progress}
              onComplete={loadAudit}
            />
          </div>
        ) : audit.status === "failed" ? (
          <div className="mx-auto max-w-2xl rounded-xl border border-red-500/30 bg-red-500/5 p-8 text-center">
            <h1 className="text-xl font-semibold text-red-600">Audit failed</h1>
            <p className="mt-2 text-sm text-muted-foreground">
              {audit.error_message ?? "An unexpected error occurred."}
            </p>
            <Button asChild className="mt-4" variant="outline">
              <Link href={`/dashboard/repos/${repoId}`}>Back to repository</Link>
            </Button>
          </div>
        ) : (
          <>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h1 className="text-2xl font-bold tracking-tight">Audit Results</h1>
              <div className="flex flex-wrap gap-2">
                <Button asChild variant="outline">
                  <Link href={`${base}/findings`}>
                    <ListChecks className="h-4 w-4" />
                    View Findings
                  </Link>
                </Button>
                <Button asChild variant="outline">
                  <Link href={`${base}/graph`}>
                    <GitGraph className="h-4 w-4" />
                    Dependency Graph
                  </Link>
                </Button>
                <Button asChild>
                  <Link href={`${base}/findings`}>
                    <Wand2 className="h-4 w-4" />
                    Generate Fixes
                  </Link>
                </Button>
              </div>
            </div>

            <AuditSummary score={audit.overall_score} summary={audit.summary} />

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Top critical findings</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {topFindings.length === 0 ? (
                  <p className="py-6 text-center text-sm text-muted-foreground">
                    No critical findings. Nice work! 🎉
                  </p>
                ) : (
                  topFindings.map((finding) => (
                    <FindingCard key={finding.id} finding={finding} />
                  ))
                )}
                {topFindings.length > 0 && (
                  <Button asChild variant="ghost" className="w-full">
                    <Link href={`${base}/findings`}>View all findings →</Link>
                  </Button>
                )}
              </CardContent>
            </Card>
          </>
        )}
      </main>
    </>
  );
}
