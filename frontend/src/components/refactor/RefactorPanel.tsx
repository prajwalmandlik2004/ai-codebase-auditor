"use client";

import { useState } from "react";
import { CheckCircle2, ExternalLink, Loader2, Rocket, Wand2 } from "lucide-react";
import { api, type ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "@/components/ui/tabs";
import { PRPreview } from "@/components/refactor/PRPreview";
import { DiffViewer } from "@/components/refactor/DiffViewer";
import type { PushPRResponse, RefactorResponse } from "@/types";

export function RefactorPanel({
  auditId,
  selectedFindingIds,
}: {
  auditId: string;
  selectedFindingIds: string[];
}) {
  const [generating, setGenerating] = useState(false);
  const [pushing, setPushing] = useState(false);
  const [refactor, setRefactor] = useState<RefactorResponse | null>(null);
  const [pushResult, setPushResult] = useState<PushPRResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [activeFile, setActiveFile] = useState(0);

  const generate = async () => {
    if (selectedFindingIds.length === 0) {
      setError("Select at least one finding to generate a fix.");
      return;
    }
    setError(null);
    setGenerating(true);
    setPushResult(null);
    try {
      const res = await api.post<RefactorResponse>(`/audits/${auditId}/refactor`, {
        finding_ids: selectedFindingIds,
      });
      setRefactor(res.data);
      setActiveFile(0);
    } catch (err) {
      setError((err as ApiError).message ?? "Failed to generate fix");
    } finally {
      setGenerating(false);
    }
  };

  const push = async () => {
    if (!refactor) return;
    setPushing(true);
    setError(null);
    try {
      const res = await api.post<PushPRResponse>(`/prs/${refactor.pr_id}/push`);
      setPushResult(res.data);
    } catch (err) {
      setError((err as ApiError).message ?? "Failed to push PR");
    } finally {
      setPushing(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Button onClick={generate} disabled={generating}>
          {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />}
          Generate Fix ({selectedFindingIds.length})
        </Button>
        {refactor && !pushResult && (
          <Button onClick={push} disabled={pushing} variant="default">
            {pushing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Rocket className="h-4 w-4" />}
            Push Pull Request
          </Button>
        )}
      </div>

      {error && <p className="text-sm text-red-500">{error}</p>}

      {pushResult && (
        <div className="flex items-center justify-between rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-3">
          <div className="flex items-center gap-2 text-sm text-emerald-700 dark:text-emerald-400">
            <CheckCircle2 className="h-4 w-4" />
            {pushResult.message}
            {pushResult.github_pr_number ? ` (#${pushResult.github_pr_number})` : ""}
          </div>
          {pushResult.github_pr_url && (
            <Button asChild size="sm" variant="outline">
              <a href={pushResult.github_pr_url} target="_blank" rel="noreferrer">
                View PR <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </Button>
          )}
        </div>
      )}

      {refactor && (
        <div className="space-y-4">
          <PRPreview refactor={refactor} />

          {refactor.file_diffs.length > 0 && (
            <Tabs
              value={String(activeFile)}
              onValueChange={(v) => setActiveFile(Number(v))}
            >
              <TabsList className="flex-wrap">
                {refactor.file_diffs.map((d, i) => (
                  <TabsTrigger key={d.file_path} value={String(i)} className="font-mono text-xs">
                    {d.file_path.split("/").pop()}
                  </TabsTrigger>
                ))}
              </TabsList>
              {refactor.file_diffs.map((d, i) => (
                <TabsContent key={d.file_path} value={String(i)} className="space-y-2">
                  {d.change_summary && (
                    <p className="text-sm text-muted-foreground">{d.change_summary}</p>
                  )}
                  <DiffViewer diff={d.diff} />
                </TabsContent>
              ))}
            </Tabs>
          )}
        </div>
      )}
    </div>
  );
}
