import { NODE_TYPE_COLORS } from "@/lib/utils";

const TYPES: { key: string; label: string }[] = [
  { key: "python", label: "Python" },
  { key: "typescript", label: "TypeScript" },
  { key: "javascript", label: "JavaScript" },
  { key: "config", label: "Config" },
  { key: "other", label: "Other" },
];

export function GraphLegend() {
  return (
    <div className="rounded-lg border bg-card/90 p-3 text-xs shadow-sm backdrop-blur">
      <div className="mb-2 font-semibold">Legend</div>
      <div className="space-y-1.5">
        {TYPES.map((t) => (
          <div key={t.key} className="flex items-center gap-2">
            <span
              className="h-3 w-3 rounded-full"
              style={{ backgroundColor: NODE_TYPE_COLORS[t.key] }}
            />
            <span className="text-muted-foreground">{t.label}</span>
          </div>
        ))}
        <div className="flex items-center gap-2 pt-1">
          <span className="h-3 w-3 rounded-full ring-2 ring-red-500" />
          <span className="text-muted-foreground">Has findings</span>
        </div>
        <div className="flex items-center gap-2">
          <svg width="22" height="6">
            <line
              x1="0"
              y1="3"
              x2="22"
              y2="3"
              stroke="#ef4444"
              strokeWidth="2"
              strokeDasharray="4 3"
            />
          </svg>
          <span className="text-muted-foreground">Circular dependency</span>
        </div>
      </div>
    </div>
  );
}
