"use client";

import { ScoreGauge } from "@/components/audit/ScoreGauge";
import { CategoryBreakdown } from "@/components/audit/CategoryBreakdown";
import { Card, CardContent } from "@/components/ui/card";
import type { AuditSummary as AuditSummaryType } from "@/types";

const SEVERITY_CARDS = [
  { key: "critical", label: "Critical", cls: "text-red-500", bg: "bg-red-500/10" },
  { key: "warning", label: "Warning", cls: "text-amber-500", bg: "bg-amber-500/10" },
  { key: "info", label: "Info", cls: "text-blue-500", bg: "bg-blue-500/10" },
];

export function AuditSummary({
  score,
  summary,
}: {
  score: number | null | undefined;
  summary: AuditSummaryType | null | undefined;
}) {
  const severityCounts = summary?.severity_counts ?? {};
  const categoryCounts = summary?.category_counts ?? {};

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardContent className="flex flex-col items-center justify-center py-8">
            <ScoreGauge score={score} />
          </CardContent>
        </Card>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 lg:col-span-2">
          {SEVERITY_CARDS.map((card) => (
            <Card key={card.key}>
              <CardContent className="flex h-full flex-col justify-center pt-6">
                <div className={`mb-2 inline-flex w-fit rounded-lg p-2 ${card.bg}`}>
                  <span className={`text-xs font-semibold uppercase ${card.cls}`}>
                    {card.label}
                  </span>
                </div>
                <div className="text-3xl font-bold tabular-nums">
                  {severityCounts[card.key] ?? 0}
                </div>
                <div className="text-sm text-muted-foreground">findings</div>
              </CardContent>
            </Card>
          ))}
          <Card className="sm:col-span-3">
            <CardContent className="flex items-center justify-between pt-6">
              <div>
                <div className="text-sm text-muted-foreground">Total files analyzed</div>
                <div className="text-2xl font-bold tabular-nums">
                  {summary?.total_files ?? 0}
                </div>
              </div>
              <div className="text-right">
                <div className="text-sm text-muted-foreground">Total findings</div>
                <div className="text-2xl font-bold tabular-nums">
                  {summary?.total_findings ?? 0}
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      <div>
        <h3 className="mb-4 text-lg font-semibold">Category breakdown</h3>
        <CategoryBreakdown counts={categoryCounts} />
      </div>
    </div>
  );
}
