"use client";

import { CheckCircle2, GitBranch, Loader2, ScanSearch, Sparkles, XCircle } from "lucide-react";
import { useAuditProgress } from "@/hooks/useAuditProgress";
import { Progress } from "@/components/ui/progress";
import { cn } from "@/lib/utils";
import type { AuditStatus } from "@/types";

const STEPS: { key: AuditStatus[]; label: string; icon: typeof GitBranch }[] = [
  { key: ["queued", "cloning"], label: "Clone", icon: GitBranch },
  { key: ["parsing"], label: "Parse", icon: ScanSearch },
  { key: ["analyzing"], label: "Analyze", icon: Sparkles },
  { key: ["complete"], label: "Complete", icon: CheckCircle2 },
];

function stepIndex(status: AuditStatus): number {
  if (status === "queued" || status === "cloning") return 0;
  if (status === "parsing") return 1;
  if (status === "analyzing") return 2;
  return 3;
}

export function AuditProgress({
  auditId,
  initialStatus,
  initialProgress,
  onComplete,
}: {
  auditId: string;
  initialStatus: AuditStatus;
  initialProgress: number;
  onComplete?: () => void;
}) {
  const { status, progress, message, currentFile, isTerminal } = useAuditProgress(
    auditId,
    initialStatus,
    initialProgress
  );

  const failed = status === "failed";
  const activeStep = stepIndex(status);

  if (isTerminal && status === "complete" && onComplete) {
    // Defer to avoid setState during render.
    setTimeout(onComplete, 50);
  }

  return (
    <div className="mx-auto max-w-2xl rounded-xl border bg-card p-8 shadow-sm">
      <div className="mb-8 flex items-center justify-between">
        {STEPS.map((step, idx) => {
          const Icon = step.icon;
          const done = idx < activeStep || (status === "complete" && idx <= activeStep);
          const active = idx === activeStep && !failed && status !== "complete";
          return (
            <div key={step.label} className="flex flex-1 flex-col items-center">
              <div
                className={cn(
                  "flex h-11 w-11 items-center justify-center rounded-full border-2 transition-colors",
                  done && "border-emerald-500 bg-emerald-500 text-white",
                  active && "border-primary bg-primary/10 text-primary",
                  !done && !active && "border-muted bg-muted/30 text-muted-foreground",
                  failed && idx === activeStep && "border-red-500 bg-red-500 text-white"
                )}
              >
                {failed && idx === activeStep ? (
                  <XCircle className="h-5 w-5" />
                ) : active ? (
                  <Loader2 className="h-5 w-5 animate-spin" />
                ) : (
                  <Icon className="h-5 w-5" />
                )}
              </div>
              <span
                className={cn(
                  "mt-2 text-xs font-medium",
                  (done || active) ? "text-foreground" : "text-muted-foreground"
                )}
              >
                {step.label}
              </span>
            </div>
          );
        })}
      </div>

      <Progress value={failed ? 100 : progress} className={cn(failed && "[&>div]:bg-red-500")} />

      <div className="mt-4 flex items-center justify-between text-sm">
        <span className={cn("font-medium", failed ? "text-red-600" : "text-foreground")}>
          {failed ? "Audit failed" : `${progress}%`}
        </span>
        <span className="truncate pl-4 text-muted-foreground">
          {message || (status === "queued" ? "Queued…" : "")}
        </span>
      </div>

      {currentFile && !failed && (
        <div className="mt-3 truncate rounded-md bg-muted/50 px-3 py-2 font-mono text-xs text-muted-foreground">
          {currentFile}
        </div>
      )}
    </div>
  );
}
