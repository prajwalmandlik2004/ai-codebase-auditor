"use client";

import { Maximize2, Minus, Plus, Search, Tag } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NODE_TYPE_COLORS } from "@/lib/utils";

export interface GraphFilterState {
  search: string;
  showLabels: boolean;
  enabledTypes: Record<string, boolean>;
}

const TYPES = ["python", "typescript", "javascript", "config", "other"];

export function GraphControls({
  filters,
  onChange,
  onZoomIn,
  onZoomOut,
  onReset,
}: {
  filters: GraphFilterState;
  onChange: (next: GraphFilterState) => void;
  onZoomIn: () => void;
  onZoomOut: () => void;
  onReset: () => void;
}) {
  return (
    <div className="w-60 space-y-3 rounded-lg border bg-card/90 p-3 shadow-sm backdrop-blur">
      <div className="relative">
        <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          placeholder="Search file…"
          value={filters.search}
          onChange={(e) => onChange({ ...filters, search: e.target.value })}
          className="h-9 pl-8 text-sm"
        />
      </div>

      <div className="flex items-center gap-1">
        <Button variant="outline" size="icon" className="h-8 w-8" onClick={onZoomIn} aria-label="Zoom in">
          <Plus className="h-4 w-4" />
        </Button>
        <Button variant="outline" size="icon" className="h-8 w-8" onClick={onZoomOut} aria-label="Zoom out">
          <Minus className="h-4 w-4" />
        </Button>
        <Button variant="outline" size="icon" className="h-8 w-8" onClick={onReset} aria-label="Reset view">
          <Maximize2 className="h-4 w-4" />
        </Button>
        <Button
          variant={filters.showLabels ? "default" : "outline"}
          size="sm"
          className="ml-auto h-8"
          onClick={() => onChange({ ...filters, showLabels: !filters.showLabels })}
        >
          <Tag className="h-4 w-4" />
          Labels
        </Button>
      </div>

      <div>
        <div className="mb-1.5 text-xs font-semibold text-muted-foreground">
          Filter by type
        </div>
        <div className="space-y-1">
          {TYPES.map((type) => (
            <label
              key={type}
              className="flex cursor-pointer items-center gap-2 text-sm"
            >
              <input
                type="checkbox"
                checked={filters.enabledTypes[type] ?? true}
                onChange={(e) =>
                  onChange({
                    ...filters,
                    enabledTypes: {
                      ...filters.enabledTypes,
                      [type]: e.target.checked,
                    },
                  })
                }
                className="h-3.5 w-3.5 accent-current"
                style={{ accentColor: NODE_TYPE_COLORS[type] }}
              />
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: NODE_TYPE_COLORS[type] }}
              />
              <span className="capitalize text-muted-foreground">{type}</span>
            </label>
          ))}
        </div>
      </div>
    </div>
  );
}
