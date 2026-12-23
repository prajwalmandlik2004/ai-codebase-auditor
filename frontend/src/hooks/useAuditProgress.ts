"use client";

import { useEffect, useState } from "react";
import { useSSE } from "@/hooks/useSSE";
import { streamUrl } from "@/lib/api";
import type { AuditStatus, ProgressEvent } from "@/types";

interface AuditProgressState {
  status: AuditStatus;
  progress: number;
  message: string;
  currentFile: string | null;
  overallScore: number | null;
  isTerminal: boolean;
  connection: ReturnType<typeof useSSE>["status"];
}

/**
 * SSE-powered audit progress state. Stops streaming once the audit reaches a terminal state.
 */
export function useAuditProgress(
  auditId: string,
  initialStatus: AuditStatus,
  initialProgress: number
): AuditProgressState {
  const [terminal, setTerminal] = useState(
    initialStatus === "complete" || initialStatus === "failed"
  );
  const { data, status: connection } = useSSE<ProgressEvent>(
    terminal ? null : streamUrl(auditId),
    !terminal
  );

  const [state, setState] = useState<Omit<AuditProgressState, "connection">>({
    status: initialStatus,
    progress: initialProgress,
    message: "",
    currentFile: null,
    overallScore: null,
    isTerminal: terminal,
  });

  useEffect(() => {
    if (!data) return;
    const isTerminal = data.type === "complete" || data.type === "failed";
    setState({
      status: data.status,
      progress: data.progress,
      message: data.message,
      currentFile: data.current_file ?? null,
      overallScore: data.overall_score ?? null,
      isTerminal,
    });
    if (isTerminal) setTerminal(true);
  }, [data]);

  return { ...state, connection };
}
