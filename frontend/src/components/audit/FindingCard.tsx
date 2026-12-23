"use client";

import { useState } from "react";
import { ChevronDown, FileCode2 } from "lucide-react";
import { SeverityBadge } from "@/components/audit/SeverityBadge";
import { FindingDetail } from "@/components/audit/FindingDetail";
import { Badge } from "@/components/ui/badge";
import { cn, CATEGORY_LABELS } from "@/lib/utils";
import type { Finding } from "@/types";

export function FindingCard({
  finding,
  onGenerateFix,
  onDismiss,
  busy,
  defaultOpen = false,
}: {
  finding: Finding;
  onGenerateFix?: (finding: Finding) => void;
  onDismiss?: (finding: Finding) => void;
  busy?: boolean;
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);

  const lineLabel =
    finding.line_start != null
      ? finding.line_end && finding.line_end !== finding.line_start
        ? `:${finding.line_start}-${finding.line_end}`
        : `:${finding.line_start}`
      : "";

  return (
    <div
      className={cn(
        "overflow-hidden rounded-xl border bg-card transition-shadow hover:shadow-sm",
        finding.is_resolved && "opacity-60"
      )}
    >
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-start gap-3 px-4 py-3 text-left"
      >
        <div className="mt-0.5">
          <SeverityBadge severity={finding.severity} />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="truncate font-medium">{finding.title}</span>
            {finding.is_resolved && (
              <Badge variant="secondary" className="shrink-0">
                Resolved
              </Badge>
            )}
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <Badge variant="outline">{CATEGORY_LABELS[finding.category] ?? finding.category}</Badge>
            <span className="inline-flex items-center gap-1 font-mono">
              <FileCode2 className="h-3 w-3" />
              {finding.file_path}
              {lineLabel}
            </span>
          </div>
        </div>
        <ChevronDown
          className={cn(
            "mt-1 h-4 w-4 shrink-0 text-muted-foreground transition-transform",
            open && "rotate-180"
          )}
        />
      </button>

      {open && (
        <FindingDetail
          finding={finding}
          onGenerateFix={onGenerateFix}
          onDismiss={onDismiss}
          busy={busy}
        />
      )}
    </div>
  );
}
