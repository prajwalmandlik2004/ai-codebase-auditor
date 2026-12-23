"use client";

import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import type { FileTrend } from "@/types";

function heatColor(value: number): string {
  // 0 (low complexity, green) -> 100 (high, red)
  const clamped = Math.max(0, Math.min(100, value));
  const hue = 140 - (clamped / 100) * 140; // 140=green -> 0=red
  return `hsl(${hue}, 70%, 45%)`;
}

export function FileHeatmap({ files }: { files: FileTrend[] }) {
  const rows = files.slice(0, 20);
  const maxCols = Math.max(1, ...rows.map((f) => f.points.length));

  if (rows.length === 0) {
    return (
      <div className="flex h-40 items-center justify-center rounded-lg border border-dashed text-sm text-muted-foreground">
        Not enough audit history to build a heatmap.
      </div>
    );
  }

  return (
    <div className="space-y-1 overflow-x-auto">
      {rows.map((file) => (
        <div key={file.file_path} className="flex items-center gap-2">
          <div
            className="w-48 shrink-0 truncate text-right font-mono text-xs text-muted-foreground"
            title={file.file_path}
          >
            {file.file_path.split("/").pop()}
          </div>
          <div className="flex gap-1">
            {Array.from({ length: maxCols }).map((_, col) => {
              const point = file.points[col];
              if (!point) {
                return (
                  <div
                    key={col}
                    className="h-5 w-5 rounded-sm bg-muted/40"
                  />
                );
              }
              return (
                <Tooltip key={col}>
                  <TooltipTrigger asChild>
                    <div
                      className="h-5 w-5 rounded-sm"
                      style={{ backgroundColor: heatColor(point.complexity_score) }}
                    />
                  </TooltipTrigger>
                  <TooltipContent>
                    Complexity {Math.round(point.complexity_score)} ·{" "}
                    {new Date(point.date).toLocaleDateString()}
                  </TooltipContent>
                </Tooltip>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
}
