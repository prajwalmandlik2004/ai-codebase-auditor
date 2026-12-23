"use client";

import { AlertCircle } from "lucide-react";
import { Header } from "@/components/layout/Header";
import { DependencyGraph } from "@/components/graph/DependencyGraph";
import { useGraphData } from "@/hooks/useGraphData";
import { Skeleton } from "@/components/ui/skeleton";

export default function GraphPage({
  params,
}: {
  params: { repoId: string; auditId: string };
}) {
  const { repoId, auditId } = params;
  const { graph, loading, error } = useGraphData(auditId);

  return (
    <>
      <Header
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: "Repository", href: `/dashboard/repos/${repoId}` },
          { label: "Audit", href: `/dashboard/repos/${repoId}/audit/${auditId}` },
          { label: "Graph" },
        ]}
      />
      <main className="flex-1 space-y-4 p-4 md:p-8">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Dependency Graph</h1>
          <p className="text-sm text-muted-foreground">
            Drag nodes, zoom and pan, search files, and click a node for details. Red rings mark
            files with findings; dashed red edges are circular dependencies.
          </p>
        </div>

        {loading ? (
          <Skeleton className="h-[640px] w-full rounded-xl" />
        ) : error ? (
          <div className="flex h-[640px] flex-col items-center justify-center rounded-xl border border-dashed text-center">
            <AlertCircle className="h-10 w-10 text-muted-foreground" />
            <p className="mt-3 font-medium">Could not load the graph</p>
            <p className="text-sm text-muted-foreground">{error}</p>
          </div>
        ) : (
          <DependencyGraph
            data={graph ?? { nodes: [], edges: [] }}
            repoId={repoId}
            auditId={auditId}
          />
        )}
      </main>
    </>
  );
}
