"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import * as d3 from "d3";
import { ArrowDownToLine, ArrowUpFromLine, FileCode2 } from "lucide-react";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import {
  GraphControls,
  type GraphFilterState,
} from "@/components/graph/GraphControls";
import { GraphLegend } from "@/components/graph/GraphLegend";
import { NodeTooltip, type TooltipState } from "@/components/graph/NodeTooltip";
import { createSimulation, nodeColor, nodeRadius } from "@/lib/graph-layout";
import type { DependencyGraph as GraphData, GraphEdge, GraphNode } from "@/types";

function endpointId(end: string | GraphNode): string {
  return typeof end === "string" ? end : end.id;
}

export function DependencyGraph({
  data,
  repoId,
  auditId,
}: {
  data: GraphData;
  repoId: string;
  auditId: string;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const zoomRef = useRef<d3.ZoomBehavior<SVGSVGElement, unknown> | null>(null);
  const simRef = useRef<d3.Simulation<GraphNode, GraphEdge> | null>(null);

  const [selected, setSelected] = useState<GraphNode | null>(null);
  const [tooltip, setTooltip] = useState<TooltipState | null>(null);
  const [size, setSize] = useState({ width: 800, height: 600 });
  const [filters, setFilters] = useState<GraphFilterState>({
    search: "",
    showLabels: false,
    enabledTypes: {
      python: true,
      typescript: true,
      javascript: true,
      config: true,
      other: true,
    },
  });

  // Imports / imported-by for the selected node.
  const connections = useMemo(() => {
    if (!selected) return { imports: [] as string[], importedBy: [] as string[] };
    const imports: string[] = [];
    const importedBy: string[] = [];
    for (const edge of data.edges) {
      const s = endpointId(edge.source);
      const t = endpointId(edge.target);
      if (s === selected.id) imports.push(t);
      if (t === selected.id) importedBy.push(s);
    }
    return { imports, importedBy };
  }, [selected, data.edges]);

  // Track container size for responsiveness.
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const observer = new ResizeObserver((entries) => {
      const rect = entries[0].contentRect;
      setSize({ width: rect.width, height: Math.max(rect.height, 600) });
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  // Main D3 setup. Re-runs when data or size changes.
  useEffect(() => {
    if (!svgRef.current || data.nodes.length === 0) return;

    const { width, height } = size;
    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const root = svg.append("g");

    // Working copies that d3 can mutate.
    const nodes: GraphNode[] = data.nodes.map((n) => ({ ...n }));
    const edges: GraphEdge[] = data.edges.map((e) => ({
      source: endpointId(e.source),
      target: endpointId(e.target),
      is_circular: e.is_circular,
    }));

    const linkSel = root
      .append("g")
      .attr("fill", "none")
      .selectAll<SVGLineElement, GraphEdge>("line")
      .data(edges)
      .join("line")
      .attr("stroke", (d) => (d.is_circular ? "#ef4444" : "hsl(var(--border))"))
      .attr("stroke-width", (d) => (d.is_circular ? 2.5 : 1.2))
      .attr("class", (d) => (d.is_circular ? "graph-link-circular" : ""))
      .attr("stroke-opacity", 0.8);

    const nodeSel = root
      .append("g")
      .selectAll<SVGGElement, GraphNode>("g")
      .data(nodes)
      .join("g")
      .style("cursor", "pointer");

    nodeSel
      .append("circle")
      .attr("r", (d) => nodeRadius(d))
      .attr("fill", (d) => nodeColor(d))
      .attr("stroke", (d) => (d.findings_count > 0 ? "#ef4444" : "hsl(var(--background))"))
      .attr("stroke-width", (d) => (d.findings_count > 0 ? 3 : 1.5));

    const labelSel = nodeSel
      .append("text")
      .text((d) => d.label)
      .attr("font-size", 10)
      .attr("dx", (d) => nodeRadius(d) + 3)
      .attr("dy", 3)
      .attr("fill", "hsl(var(--foreground))")
      .style("pointer-events", "none")
      .style("display", filters.showLabels ? "block" : "none");

    // Hover tooltip.
    nodeSel
      .on("mouseenter", (event: MouseEvent, d) => {
        const rect = containerRef.current?.getBoundingClientRect();
        setTooltip({
          node: d,
          x: event.clientX - (rect?.left ?? 0),
          y: event.clientY - (rect?.top ?? 0),
        });
      })
      .on("mousemove", (event: MouseEvent, d) => {
        const rect = containerRef.current?.getBoundingClientRect();
        setTooltip({
          node: d,
          x: event.clientX - (rect?.left ?? 0),
          y: event.clientY - (rect?.top ?? 0),
        });
      })
      .on("mouseleave", () => setTooltip(null))
      .on("click", (_event, d) => setSelected(d));

    // Drag behaviour.
    const sim = createSimulation(nodes, edges, { width, height });
    simRef.current = sim;

    const drag = d3
      .drag<SVGGElement, GraphNode>()
      .on("start", (event, d) => {
        if (!event.active) sim.alphaTarget(0.3).restart();
        d.fx = d.x;
        d.fy = d.y;
      })
      .on("drag", (event, d) => {
        d.fx = event.x;
        d.fy = event.y;
      })
      .on("end", (event, d) => {
        if (!event.active) sim.alphaTarget(0);
        d.fx = null;
        d.fy = null;
      });
    nodeSel.call(drag);

    sim.on("tick", () => {
      linkSel
        .attr("x1", (d) => (d.source as GraphNode).x ?? 0)
        .attr("y1", (d) => (d.source as GraphNode).y ?? 0)
        .attr("x2", (d) => (d.target as GraphNode).x ?? 0)
        .attr("y2", (d) => (d.target as GraphNode).y ?? 0);
      nodeSel.attr("transform", (d) => `translate(${d.x ?? 0},${d.y ?? 0})`);
    });

    // Zoom + pan.
    const zoom = d3
      .zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.15, 4])
      .on("zoom", (event) => {
        root.attr("transform", event.transform.toString());
      });
    zoomRef.current = zoom;
    svg.call(zoom);

    // Store selections for the filter/label effect to update without a full rebuild.
    (svg.node() as SVGSVGElement & { __sel?: unknown }).__sel = {
      nodeSel,
      linkSel,
      labelSel,
    };

    return () => {
      sim.stop();
    };
  }, [data, size, filters.showLabels]);

  // Apply search + type filters without rebuilding the simulation.
  useEffect(() => {
    const svgNode = svgRef.current as
      | (SVGSVGElement & {
          __sel?: {
            nodeSel: d3.Selection<SVGGElement, GraphNode, SVGGElement, unknown>;
            linkSel: d3.Selection<SVGLineElement, GraphEdge, SVGGElement, unknown>;
          };
        })
      | null;
    const sel = svgNode?.__sel;
    if (!sel) return;
    const query = filters.search.trim().toLowerCase();

    const isEnabled = (n: GraphNode) =>
      (filters.enabledTypes[n.type] ?? true) &&
      (!query || n.label.toLowerCase().includes(query) || n.id.toLowerCase().includes(query));

    sel.nodeSel.attr("opacity", (d) => (isEnabled(d) ? 1 : 0.12));
    sel.linkSel.attr("stroke-opacity", (d) => {
      const s = d.source as GraphNode;
      const t = d.target as GraphNode;
      return isEnabled(s) && isEnabled(t) ? 0.8 : 0.05;
    });
  }, [filters.search, filters.enabledTypes]);

  const zoomBy = (factor: number) => {
    if (svgRef.current && zoomRef.current) {
      d3.select(svgRef.current).transition().duration(250).call(zoomRef.current.scaleBy, factor);
    }
  };

  const resetView = () => {
    if (svgRef.current && zoomRef.current) {
      d3.select(svgRef.current)
        .transition()
        .duration(350)
        .call(zoomRef.current.transform, d3.zoomIdentity);
    }
  };

  return (
    <div
      ref={containerRef}
      className="relative h-[640px] w-full overflow-hidden rounded-xl border bg-card"
    >
      {data.nodes.length === 0 ? (
        <div className="flex h-full flex-col items-center justify-center text-center">
          <FileCode2 className="h-10 w-10 text-muted-foreground" />
          <p className="mt-3 font-medium">No dependency graph available</p>
          <p className="text-sm text-muted-foreground">
            The graph is built from import relationships during an audit.
          </p>
        </div>
      ) : (
        <>
          <svg ref={svgRef} width={size.width} height={size.height} className="block" />

          <div className="absolute right-4 top-4">
            <GraphControls
              filters={filters}
              onChange={setFilters}
              onZoomIn={() => zoomBy(1.3)}
              onZoomOut={() => zoomBy(1 / 1.3)}
              onReset={resetView}
            />
          </div>

          <div className="absolute bottom-4 left-4">
            <GraphLegend />
          </div>

          <NodeTooltip state={tooltip} />
        </>
      )}

      <Sheet open={!!selected} onOpenChange={(open) => !open && setSelected(null)}>
        <SheetContent side="right" className="w-[380px] sm:max-w-[380px]">
          {selected && (
            <>
              <SheetHeader>
                <SheetTitle className="break-all font-mono text-base">
                  {selected.label}
                </SheetTitle>
                <SheetDescription className="break-all">
                  {selected.id}
                </SheetDescription>
              </SheetHeader>

              <div className="mt-4 flex flex-wrap gap-2">
                <Badge variant="secondary" className="capitalize">
                  {selected.type}
                </Badge>
                <Badge variant="outline">{selected.lines_of_code} LOC</Badge>
                {selected.in_cycle && (
                  <Badge variant="destructive">In cycle</Badge>
                )}
              </div>

              <div className="mt-4 grid grid-cols-2 gap-3">
                <div className="rounded-lg border p-3">
                  <div className="text-xs text-muted-foreground">Findings</div>
                  <div className="text-xl font-bold">{selected.findings_count}</div>
                </div>
                <div className="rounded-lg border p-3">
                  <div className="text-xs text-muted-foreground">Dependents</div>
                  <div className="text-xl font-bold">{selected.size}</div>
                </div>
              </div>

              <Separator className="my-4" />

              <div className="space-y-4 text-sm">
                <div>
                  <div className="mb-1.5 flex items-center gap-1.5 font-medium">
                    <ArrowUpFromLine className="h-3.5 w-3.5" />
                    Imports ({connections.imports.length})
                  </div>
                  <ul className="max-h-32 space-y-1 overflow-y-auto">
                    {connections.imports.length === 0 ? (
                      <li className="text-xs text-muted-foreground">None</li>
                    ) : (
                      connections.imports.map((imp) => (
                        <li key={imp} className="truncate font-mono text-xs text-muted-foreground">
                          {imp}
                        </li>
                      ))
                    )}
                  </ul>
                </div>
                <div>
                  <div className="mb-1.5 flex items-center gap-1.5 font-medium">
                    <ArrowDownToLine className="h-3.5 w-3.5" />
                    Imported by ({connections.importedBy.length})
                  </div>
                  <ul className="max-h-32 space-y-1 overflow-y-auto">
                    {connections.importedBy.length === 0 ? (
                      <li className="text-xs text-muted-foreground">None</li>
                    ) : (
                      connections.importedBy.map((imp) => (
                        <li key={imp} className="truncate font-mono text-xs text-muted-foreground">
                          {imp}
                        </li>
                      ))
                    )}
                  </ul>
                </div>
              </div>

              {selected.findings_count > 0 && (
                <Button asChild className="mt-6 w-full">
                  <Link
                    href={`/dashboard/repos/${repoId}/audit/${auditId}/findings?file=${encodeURIComponent(
                      selected.id
                    )}`}
                  >
                    View Findings
                  </Link>
                </Button>
              )}
            </>
          )}
        </SheetContent>
      </Sheet>
    </div>
  );
}
