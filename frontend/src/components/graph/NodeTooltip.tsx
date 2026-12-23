"use client";

import type { GraphNode } from "@/types";

export interface TooltipState {
  node: GraphNode;
  x: number;
  y: number;
}

export function NodeTooltip({ state }: { state: TooltipState | null }) {
  if (!state) return null;
  const { node, x, y } = state;
  return (
    <div
      className="pointer-events-none absolute z-20 max-w-xs rounded-lg border bg-popover px-3 py-2 text-xs shadow-md"
      style={{ left: x + 12, top: y + 12 }}
    >
      <div className="font-mono font-medium">{node.label}</div>
      <div className="mt-1 space-y-0.5 text-muted-foreground">
        <div className="capitalize">Type: {node.type}</div>
        <div>{node.lines_of_code} LOC</div>
        <div>
          {node.findings_count} finding{node.findings_count === 1 ? "" : "s"}
        </div>
        {node.in_cycle && (
          <div className="font-medium text-red-500">In circular dependency</div>
        )}
      </div>
    </div>
  );
}
