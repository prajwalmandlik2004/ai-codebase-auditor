"use client";

import { useMemo } from "react";
import { cn } from "@/lib/utils";

interface DiffLine {
  type: "add" | "del" | "ctx" | "hunk" | "meta";
  text: string;
}

function parseDiff(diff: string): DiffLine[] {
  return diff.split("\n").map((line) => {
    if (line.startsWith("+++") || line.startsWith("---") || line.startsWith("diff "))
      return { type: "meta", text: line };
    if (line.startsWith("@@")) return { type: "hunk", text: line };
    if (line.startsWith("+")) return { type: "add", text: line };
    if (line.startsWith("-")) return { type: "del", text: line };
    return { type: "ctx", text: line };
  });
}

export function DiffViewer({ diff }: { diff: string }) {
  const lines = useMemo(() => parseDiff(diff), [diff]);

  if (!diff.trim()) {
    return (
      <div className="rounded-lg border border-dashed p-6 text-center text-sm text-muted-foreground">
        No changes to display.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border bg-muted/20 font-mono text-xs">
      <table className="w-full border-collapse">
        <tbody>
          {lines.map((line, i) => (
            <tr
              key={i}
              className={cn(
                line.type === "add" && "bg-emerald-500/10",
                line.type === "del" && "bg-red-500/10",
                line.type === "hunk" && "bg-sky-500/10 text-sky-600 dark:text-sky-400",
                line.type === "meta" && "text-muted-foreground"
              )}
            >
              <td className="w-8 select-none border-r px-2 text-right text-muted-foreground">
                {line.type === "add" ? "+" : line.type === "del" ? "-" : ""}
              </td>
              <td className="whitespace-pre px-3 py-0.5">
                {line.type === "add" || line.type === "del"
                  ? line.text.slice(1)
                  : line.text}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
