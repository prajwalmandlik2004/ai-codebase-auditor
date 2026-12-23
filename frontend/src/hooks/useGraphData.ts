"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { DependencyGraph } from "@/types";

interface GraphDataState {
  graph: DependencyGraph | null;
  loading: boolean;
  error: string | null;
}

/**
 * Fetch and hold the dependency graph for an audit, ready for the D3 simulation.
 */
export function useGraphData(auditId: string): GraphDataState {
  const [graph, setGraph] = useState<DependencyGraph | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    api
      .get<DependencyGraph>(`/audits/${auditId}/graph`)
      .then((res) => {
        if (cancelled) return;
        // Clone edges so d3 can mutate source/target without touching React state objects.
        setGraph({
          nodes: res.data.nodes.map((n) => ({ ...n })),
          edges: res.data.edges.map((e) => ({ ...e })),
        });
      })
      .catch((err) => {
        if (!cancelled) setError(err.message ?? "Failed to load graph");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [auditId]);

  return { graph, loading, error };
}
