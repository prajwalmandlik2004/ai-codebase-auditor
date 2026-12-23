"use client";

import { useEffect, useRef, useState } from "react";

export type SSEStatus = "connecting" | "open" | "closed" | "error";

interface UseSSEResult<T> {
  data: T | null;
  status: SSEStatus;
  error: string | null;
}

/**
 * Generic SSE hook with automatic reconnect (exponential backoff, max 5 retries).
 * Pass `enabled=false` to keep the connection closed (e.g. once an audit is complete).
 */
export function useSSE<T = unknown>(
  url: string | null,
  enabled: boolean = true
): UseSSEResult<T> {
  const [data, setData] = useState<T | null>(null);
  const [status, setStatus] = useState<SSEStatus>("connecting");
  const [error, setError] = useState<string | null>(null);
  const retriesRef = useRef(0);
  const sourceRef = useRef<EventSource | null>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (!url || !enabled) {
      setStatus("closed");
      return;
    }

    let cancelled = false;

    const connect = () => {
      if (cancelled) return;
      setStatus("connecting");
      const es = new EventSource(url);
      sourceRef.current = es;

      es.onopen = () => {
        if (cancelled) return;
        retriesRef.current = 0;
        setStatus("open");
        setError(null);
      };

      const handle = (event: MessageEvent) => {
        if (cancelled) return;
        try {
          const parsed = JSON.parse(event.data) as T;
          setData(parsed);
        } catch {
          // Ignore malformed events.
        }
      };

      es.onmessage = handle;
      // Named events from the backend (progress/complete/failed).
      es.addEventListener("progress", handle as EventListener);
      es.addEventListener("complete", (event) => {
        handle(event as MessageEvent);
        es.close();
        setStatus("closed");
      });
      es.addEventListener("failed", (event) => {
        handle(event as MessageEvent);
        es.close();
        setStatus("closed");
      });

      es.onerror = () => {
        if (cancelled) return;
        es.close();
        if (retriesRef.current >= 5) {
          setStatus("error");
          setError("Connection lost. Please refresh.");
          return;
        }
        const delay = Math.min(1000 * 2 ** retriesRef.current, 15000);
        retriesRef.current += 1;
        setStatus("connecting");
        timerRef.current = setTimeout(connect, delay);
      };
    };

    connect();

    return () => {
      cancelled = true;
      if (timerRef.current) clearTimeout(timerRef.current);
      sourceRef.current?.close();
    };
  }, [url, enabled]);

  return { data, status, error };
}
