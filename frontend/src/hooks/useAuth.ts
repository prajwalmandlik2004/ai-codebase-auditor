"use client";

import { useCallback, useEffect, useState } from "react";
import { api, getAppToken, setAppToken } from "@/lib/api";
import type { User } from "@/types";

interface AuthState {
  user: User | null;
  loading: boolean;
  authenticated: boolean;
  signOut: () => void;
  refresh: () => Promise<void>;
}

/**
 * Auth state backed by the in-memory/localStorage app JWT. The token is set after the GitHub
 * OAuth callback exchanges the GitHub token for our JWT (see auth/callback page).
 */
export function useAuth(): AuthState {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    const token = getAppToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<User>("/auth/me");
      setUser(res.data);
    } catch {
      setUser(null);
      setAppToken(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const signOut = useCallback(() => {
    setAppToken(null);
    setUser(null);
    if (typeof window !== "undefined") {
      window.location.href = "/";
    }
  }, []);

  return {
    user,
    loading,
    authenticated: !!user,
    signOut,
    refresh,
  };
}
