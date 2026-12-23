"use client";

import { useTheme } from "next-themes";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark, oneLight } from "react-syntax-highlighter/dist/esm/styles/prism";
import { Lightbulb, Wand2, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { CATEGORY_LABELS } from "@/lib/utils";
import type { Finding } from "@/types";

function languageFromPath(path: string): string {
  if (path.endsWith(".py")) return "python";
  if (path.endsWith(".ts") || path.endsWith(".tsx")) return "typescript";
  if (path.endsWith(".js") || path.endsWith(".jsx")) return "javascript";
  return "text";
}

export function FindingDetail({
  finding,
  onGenerateFix,
  onDismiss,
  busy,
}: {
  finding: Finding;
  onGenerateFix?: (finding: Finding) => void;
  onDismiss?: (finding: Finding) => void;
  busy?: boolean;
}) {
  const { resolvedTheme } = useTheme();
  const style = resolvedTheme === "dark" ? oneDark : oneLight;

  return (
    <div className="space-y-4 border-t bg-muted/20 px-4 py-4">
      <div>
        <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
          Explanation · {CATEGORY_LABELS[finding.category] ?? finding.category}
          {finding.cwe_id ? ` · ${finding.cwe_id}` : ""}
        </div>
        <p className="text-sm leading-relaxed">{finding.description}</p>
      </div>

      {finding.code_snippet && (
        <div className="overflow-hidden rounded-lg border text-xs">
          <SyntaxHighlighter
            language={languageFromPath(finding.file_path)}
            style={style}
            customStyle={{ margin: 0, padding: "12px", background: "transparent" }}
            showLineNumbers
            startingLineNumber={finding.line_start ?? 1}
          >
            {finding.code_snippet}
          </SyntaxHighlighter>
        </div>
      )}

      {finding.suggestion && (
        <div className="flex gap-3 rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-3">
          <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" />
          <div>
            <div className="text-xs font-semibold text-emerald-600 dark:text-emerald-400">
              Suggested fix
            </div>
            <p className="mt-1 text-sm leading-relaxed">{finding.suggestion}</p>
          </div>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        {onGenerateFix && (
          <Button
            size="sm"
            onClick={() => onGenerateFix(finding)}
            disabled={busy || finding.is_resolved}
          >
            <Wand2 className="h-4 w-4" />
            Generate Fix
          </Button>
        )}
        {onDismiss && (
          <Button
            size="sm"
            variant="outline"
            onClick={() => onDismiss(finding)}
            disabled={busy}
          >
            <X className="h-4 w-4" />
            {finding.is_resolved ? "Dismissed" : "Dismiss"}
          </Button>
        )}
        <span className="ml-auto text-xs text-muted-foreground">
          Confidence: {Math.round(finding.confidence * 100)}%
        </span>
      </div>
    </div>
  );
}
