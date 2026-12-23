import axios, { AxiosError, type AxiosInstance } from "axios";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const API_PREFIX = "/api/v1";

// In-memory app JWT. Set after NextAuth resolves a session (see useAuth/AuthProvider).
let appToken: string | null = null;

export function setAppToken(token: string | null) {
  appToken = token;
  if (typeof window !== "undefined") {
    if (token) window.localStorage.setItem("auditor_token", token);
    else window.localStorage.removeItem("auditor_token");
  }
}

export function getAppToken(): string | null {
  if (appToken) return appToken;
  if (typeof window !== "undefined") {
    appToken = window.localStorage.getItem("auditor_token");
  }
  return appToken;
}

export const api: AxiosInstance = axios.create({
  baseURL: `${API_BASE}${API_PREFIX}`,
  headers: { "Content-Type": "application/json" },
  timeout: 60000,
});

api.interceptors.request.use((config) => {
  const token = getAppToken();
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export interface ApiError {
  status: number;
  message: string;
}

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<{ error?: { message?: string } }>) => {
    const status = error.response?.status ?? 0;
    const message =
      error.response?.data?.error?.message ??
      error.message ??
      "Request failed";
    if (status === 401 && typeof window !== "undefined") {
      setAppToken(null);
    }
    return Promise.reject({ status, message } as ApiError);
  }
);

export function streamUrl(auditId: string): string {
  return `${API_BASE}${API_PREFIX}/audits/${auditId}/stream`;
}
