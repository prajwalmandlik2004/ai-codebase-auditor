// Shared TypeScript types mirroring the backend Pydantic schemas.

export interface User {
  id: string;
  github_id: number;
  username: string;
  email?: string | null;
  avatar_url?: string | null;
  created_at: string;
}

export interface RepoAuditSummary {
  last_audit_id?: string | null;
  last_status?: string | null;
  last_score?: number | null;
  last_audit_at?: string | null;
  total_audits: number;
  total_findings: number;
}

export interface Repo {
  id: string;
  full_name: string;
  default_branch: string;
  language?: string | null;
  is_active: boolean;
  github_repo_id?: number | null;
  last_audit_at?: string | null;
  created_at: string;
  audit_summary?: RepoAuditSummary | null;
  html_url?: string | null;
}

export type AuditStatus =
  | "queued"
  | "cloning"
  | "parsing"
  | "analyzing"
  | "complete"
  | "failed";

export interface AuditSummary {
  overall_score: number;
  total_files: number;
  total_findings: number;
  severity_counts: Record<string, number>;
  category_counts: Record<string, number>;
}

export interface AuditRun {
  id: string;
  repo_id: string;
  commit_sha?: string | null;
  trigger_type: string;
  status: AuditStatus;
  progress: number;
  total_files: number;
  files_analyzed: number;
  overall_score?: number | null;
  summary?: AuditSummary | null;
  error_message?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  created_at: string;
}

export interface AuditList {
  items: AuditRun[];
  total: number;
  page: number;
  per_page: number;
}

export interface AuditTriggerResponse {
  audit_run_id: string;
  status: string;
  message: string;
}

export type Severity = "critical" | "warning" | "info";
export type Category =
  | "smell"
  | "vulnerability"
  | "dead_code"
  | "circular_dep"
  | "complexity";

export interface Finding {
  id: string;
  audit_run_id: string;
  file_path: string;
  line_start?: number | null;
  line_end?: number | null;
  category: Category;
  severity: Severity;
  title: string;
  description: string;
  suggestion?: string | null;
  code_snippet?: string | null;
  cwe_id?: string | null;
  confidence: number;
  is_resolved: boolean;
  created_at: string;
}

export interface FindingList {
  items: Finding[];
  total: number;
  page: number;
  per_page: number;
  severity_counts: Record<string, number>;
  category_counts: Record<string, number>;
}

export interface GraphNode {
  id: string;
  label: string;
  type: string;
  size: number;
  findings_count: number;
  lines_of_code: number;
  complexity_score: number;
  in_cycle: boolean;
  // d3 simulation augments these at runtime:
  x?: number;
  y?: number;
  fx?: number | null;
  fy?: number | null;
  vx?: number;
  vy?: number;
}

export interface GraphEdge {
  source: string | GraphNode;
  target: string | GraphNode;
  is_circular: boolean;
  kind?: string;
}

export interface DependencyGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface CyclePath {
  files: string[];
  length: number;
}

export interface CyclesResponse {
  cycles: CyclePath[];
  total: number;
}

export interface Hotspot {
  file_path: string;
  incoming_imports: number;
  outgoing_imports: number;
  findings_count: number;
}

export interface ScorePoint {
  audit_id: string;
  date: string;
  score?: number | null;
  status: string;
  total_findings: number;
}

export interface TrendsResponse {
  points: ScorePoint[];
  trend_direction: "up" | "down" | "flat";
  delta: number;
}

export interface FileComplexityPoint {
  audit_id: string;
  date: string;
  complexity_score: number;
  maintainability_score: number;
}

export interface FileTrend {
  file_path: string;
  points: FileComplexityPoint[];
  latest_complexity: number;
  delta: number;
}

export interface FileTrendsResponse {
  files: FileTrend[];
  most_improved: string[];
  most_degraded: string[];
}

export interface FileDiff {
  file_path: string;
  original: string;
  modified: string;
  diff: string;
  breaking_change: boolean;
  change_summary: string;
}

export interface RefactorResponse {
  pr_id: string;
  title: string;
  body: string;
  branch_name: string;
  file_diffs: FileDiff[];
  diff_stats: Record<string, number>;
}

export interface PushPRResponse {
  pr_id: string;
  github_pr_number?: number | null;
  github_pr_url?: string | null;
  status: string;
  message: string;
}

export interface ProgressEvent {
  type: "progress" | "complete" | "failed";
  audit_run_id: string;
  status: AuditStatus;
  progress: number;
  message: string;
  current_file?: string | null;
  overall_score?: number | null;
  timestamp?: string;
}
