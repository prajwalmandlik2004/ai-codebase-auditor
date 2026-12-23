import * as d3 from "d3";
import type { GraphEdge, GraphNode } from "@/types";
import { NODE_TYPE_COLORS } from "@/lib/utils";

export interface SimulationConfig {
  width: number;
  height: number;
}

/**
 * Build a configured d3 force simulation for the dependency graph.
 * Nodes repel each other (manyBody), links pull connected nodes together, collide prevents
 * overlap, and center keeps the graph in view.
 */
export function createSimulation(
  nodes: GraphNode[],
  edges: GraphEdge[],
  { width, height }: SimulationConfig
): d3.Simulation<GraphNode, GraphEdge> {
  return d3
    .forceSimulation<GraphNode>(nodes)
    .force(
      "link",
      d3
        .forceLink<GraphNode, GraphEdge>(edges)
        .id((d) => d.id)
        .distance((d) => (d.is_circular ? 140 : 90))
        .strength(0.4)
    )
    .force("charge", d3.forceManyBody<GraphNode>().strength(-280))
    .force("center", d3.forceCenter(width / 2, height / 2))
    .force(
      "collide",
      d3.forceCollide<GraphNode>().radius((d) => nodeRadius(d) + 6)
    )
    .force("x", d3.forceX(width / 2).strength(0.04))
    .force("y", d3.forceY(height / 2).strength(0.04));
}

export function nodeRadius(node: GraphNode): number {
  const base = 6;
  return base + Math.min(Math.sqrt(node.size) * 3, 22);
}

export function nodeColor(node: GraphNode): string {
  return NODE_TYPE_COLORS[node.type] ?? NODE_TYPE_COLORS.other;
}

export function edgeId(edge: GraphEdge): string {
  const source = typeof edge.source === "string" ? edge.source : edge.source.id;
  const target = typeof edge.target === "string" ? edge.target : edge.target.id;
  return `${source}->${target}`;
}
