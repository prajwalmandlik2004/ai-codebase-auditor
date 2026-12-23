"use client";

import { useEffect, useState } from "react";
import { ArrowDownRight, ArrowUpRight } from "lucide-react";
import { api } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { TrendChart } from "@/components/charts/TrendChart";
import { FileHeatmap } from "@/components/charts/FileHeatmap";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import type { FileTrendsResponse, TrendsResponse } from "@/types";

export default function TrendsPage({
  params,
}: {
  params: { repoId: string };
}) {
  const { repoId } = params;
  const [trends, setTrends] = useState<TrendsResponse | null>(null);
  const [fileTrends, setFileTrends] = useState<FileTrendsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [t, f] = await Promise.all([
          api.get<TrendsResponse>(`/repos/${repoId}/trends`),
          api.get<FileTrendsResponse>(`/repos/${repoId}/trends/files`),
        ]);
        if (cancelled) return;
        setTrends(t.data);
        setFileTrends(f.data);
      } catch {
        if (!cancelled) {
          setTrends(null);
          setFileTrends(null);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [repoId]);

  return (
    <>
      <Header
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: "Repository", href: `/dashboard/repos/${repoId}` },
          { label: "Trends" },
        ]}
      />
      <main className="flex-1 space-y-6 p-4 md:p-8">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Trends</h1>
          <p className="text-sm text-muted-foreground">
            Health score and file complexity over time.
          </p>
        </div>

        {loading ? (
          <Skeleton className="h-72 w-full rounded-xl" />
        ) : (
          <>
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Overall score over time</CardTitle>
              </CardHeader>
              <CardContent>
                <TrendChart points={trends?.points ?? []} height={300} />
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">
                  File complexity heatmap (recent audits)
                </CardTitle>
              </CardHeader>
              <CardContent>
                <FileHeatmap files={fileTrends?.files ?? []} />
              </CardContent>
            </Card>

            <div className="grid gap-6 md:grid-cols-2">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base text-emerald-600">
                    <ArrowDownRight className="h-4 w-4" />
                    Most improved files
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <FileList files={fileTrends?.most_improved ?? []} empty="No improvements yet." />
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base text-red-600">
                    <ArrowUpRight className="h-4 w-4" />
                    Most degraded files
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <FileList files={fileTrends?.most_degraded ?? []} empty="No degradations yet." />
                </CardContent>
              </Card>
            </div>
          </>
        )}
      </main>
    </>
  );
}

function FileList({ files, empty }: { files: string[]; empty: string }) {
  if (files.length === 0) {
    return <p className="text-sm text-muted-foreground">{empty}</p>;
  }
  return (
    <ul className="space-y-2">
      {files.map((file) => (
        <li key={file} className="truncate font-mono text-sm" title={file}>
          {file}
        </li>
      ))}
    </ul>
  );
}
