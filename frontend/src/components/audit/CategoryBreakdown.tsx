"use client";

import { Bug, GitBranch, Trash2, Wrench, Gauge } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { CATEGORY_LABELS } from "@/lib/utils";

const CATEGORY_META: Record<
  string,
  { icon: typeof Bug; color: string; bg: string }
> = {
  smell: { icon: Wrench, color: "text-violet-500", bg: "bg-violet-500/10" },
  vulnerability: { icon: Bug, color: "text-red-500", bg: "bg-red-500/10" },
  dead_code: { icon: Trash2, color: "text-zinc-500", bg: "bg-zinc-500/10" },
  circular_dep: { icon: GitBranch, color: "text-amber-500", bg: "bg-amber-500/10" },
  complexity: { icon: Gauge, color: "text-sky-500", bg: "bg-sky-500/10" },
};

const ORDER = ["smell", "vulnerability", "dead_code", "circular_dep"];

export function CategoryBreakdown({
  counts,
}: {
  counts: Record<string, number>;
}) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {ORDER.map((category) => {
        const meta = CATEGORY_META[category];
        const Icon = meta.icon;
        const count = counts[category] ?? 0;
        return (
          <Card key={category}>
            <CardContent className="flex items-center gap-4 pt-6">
              <div className={`rounded-lg p-3 ${meta.bg}`}>
                <Icon className={`h-6 w-6 ${meta.color}`} />
              </div>
              <div>
                <div className="text-2xl font-bold tabular-nums">{count}</div>
                <div className="text-sm text-muted-foreground">
                  {CATEGORY_LABELS[category]}
                </div>
              </div>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}
