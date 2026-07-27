/**
 * Typed fetch wrapper for the YUKAI API.
 *
 * Every backend failure arrives in the envelope from CLAUDE.md §7:
 *   {"error": {"code": "LOAD_NOT_FOUND", "message": "...", "field": null}}
 * so callers can branch on `err.code` instead of parsing strings.
 */

export const API_URL: string =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const API_V1 = `${API_URL}/api/v1`;

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    field: string | null;
  };
}

export class ApiError extends Error {
  readonly code: string;
  readonly field: string | null;
  readonly status: number;

  constructor(status: number, code: string, message: string, field: string | null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.field = field;
  }
}

export interface RequestOptions extends Omit<RequestInit, "body"> {
  /** JSON-serialisable request body. */
  body?: unknown;
  /** Query string parameters; undefined/null values are dropped. */
  query?: Record<string, string | number | boolean | undefined | null>;
  /** Bearer token; the auth provider supplies this from memory (P3). */
  token?: string | null;
}

function buildUrl(path: string, query?: RequestOptions["query"]): string {
  const base = path.startsWith("http")
    ? path
    : `${API_V1}${path.startsWith("/") ? path : `/${path}`}`;
  if (!query) return base;

  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null) params.set(key, String(value));
  }
  const qs = params.toString();
  return qs ? `${base}?${qs}` : base;
}

function isApiErrorBody(value: unknown): value is ApiErrorBody {
  if (typeof value !== "object" || value === null) return false;
  const candidate = (value as { error?: unknown }).error;
  return typeof candidate === "object" && candidate !== null && "code" in candidate;
}

export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, query, token, headers, ...init } = options;

  const response = await fetch(buildUrl(path, query), {
    ...init,
    headers: {
      Accept: "application/json",
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...headers,
    },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  const payload: unknown = text ? JSON.parse(text) : null;

  if (!response.ok) {
    if (isApiErrorBody(payload)) {
      throw new ApiError(
        response.status,
        payload.error.code,
        payload.error.message,
        payload.error.field,
      );
    }
    throw new ApiError(response.status, "UNKNOWN_ERROR", response.statusText, null);
  }

  return payload as T;
}

export const api = {
  get: <T>(path: string, options?: RequestOptions) =>
    apiFetch<T>(path, { ...options, method: "GET" }),
  post: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    apiFetch<T>(path, { ...options, method: "POST", body }),
  patch: <T>(path: string, body?: unknown, options?: RequestOptions) =>
    apiFetch<T>(path, { ...options, method: "PATCH", body }),
  del: <T>(path: string, options?: RequestOptions) =>
    apiFetch<T>(path, { ...options, method: "DELETE" }),
};

/** Liveness probe — lives outside /api/v1. */
export async function fetchHealth(): Promise<{ status: string; demo_mode: boolean }> {
  return apiFetch(`${API_URL}/health`);
}
