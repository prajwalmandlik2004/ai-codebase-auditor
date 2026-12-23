"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { Wand2, X } from "lucide-react";
import { Header } from "@/components/layout/Header";
import { FindingsList } from "@/components/audit/FindingsList";
import { RefactorPanel } from "@/components/refactor/RefactorPanel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Finding } from "@/types";

export default function FindingsPage({
  params,
}: {
  params: { repoId: string; auditId: string };
}) {
  const { repoId, auditId } = params;
  const searchParams = useSearchParams();
  const initialFile = searchParams.get("file") ?? "";

  const [selected, setSelected] = useState<Map<string, Finding>>(new Map());

  const addToSelection = (finding: Finding) => {
    setSelected((prev) => {
      const next = new Map(prev);
      next.set(finding.id, finding);
      return next;
    });
    if (typeof window !== "undefined") {
      window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
    }
  };

  const removeFromSelection = (id: string) => {
    setSelected((prev) => {
      const next = new Map(prev);
      next.delete(id);
      return next;
    });
  };

  const selectedIds = Array.from(selected.keys());

  return (
    <>
      <Header
        breadcrumbs={[
          { label: "Dashboard", href: "/dashboard" },
          { label: "Repository", href: `/dashboard/repos/${repoId}` },
          { label: "Audit", href: `/dashboard/repos/${repoId}/audit/${auditId}` },
          { label: "Findings" },
        ]}
      />
      <main className="flex-1 space-y-6 p-4 md:p-8">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Findings</h1>
          <p className="text-sm text-muted-foreground">
            Filter, inspect, and select findings to generate automated fixes.
          </p>
        </div>

        <FindingsList
          auditId={auditId}
          initialFile={initialFile}
          onGenerateFix={addToSelection}
        />

        {selected.size > 0 && (
          <Card className="border-primary/30">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Wand2 className="h-4 w-4" />
                Refactor selection ({selected.size})
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap gap-2">
                {Array.from(selected.values()).map((finding) => (
                  <Badge
                    key={finding.id}
                    variant="secondary"
                    className="max-w-xs gap-1"
                  >
                    <span className="truncate">{finding.title}</span>
                    <button
                      onClick={() => removeFromSelection(finding.id)}
                      className="shrink-0"
                      aria-label="Remove"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </Badge>
                ))}
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setSelected(new Map())}
                >
                  Clear all
                </Button>
              </div>
              <RefactorPanel auditId={auditId} selectedFindingIds={selectedIds} />
            </CardContent>
          </Card>
        )}
      </main>
    </>
  );
}
