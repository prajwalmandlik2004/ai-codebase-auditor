"use client";

import { AlertTriangle, FileDiff as FileDiffIcon, GitBranch } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import type { RefactorResponse } from "@/types";

export function PRPreview({ refactor }: { refactor: RefactorResponse }) {
  const stats = refactor.diff_stats ?? {};
  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="text-base">{refactor.title}</CardTitle>
          <Badge variant="outline" className="font-mono">
            <GitBranch className="mr-1 h-3 w-3" />
            {refactor.branch_name}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex flex-wrap gap-3 text-sm">
          <span className="inline-flex items-center gap-1 text-muted-foreground">
            <FileDiffIcon className="h-4 w-4" />
            {stats.files_changed ?? refactor.file_diffs.length} file(s)
          </span>
          <span className="text-emerald-600">+{stats.additions ?? 0}</span>
          <span className="text-red-600">-{stats.deletions ?? 0}</span>
        </div>

        {refactor.file_diffs.some((d) => d.breaking_change) && (
          <div className="flex items-center gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-sm text-amber-700 dark:text-amber-400">
            <AlertTriangle className="h-4 w-4" />
            This PR may contain breaking changes — review carefully.
          </div>
        )}

        <div className="prose prose-sm max-w-none whitespace-pre-wrap rounded-lg border bg-muted/30 p-4 text-sm dark:prose-invert">
          {refactor.body}
        </div>
      </CardContent>
    </Card>
  );
}
