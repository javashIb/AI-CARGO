"use client";

import { useMemo } from "react";

import { apiFetch, type RequestOptions } from "@/lib/api";
import { useAuth } from "@/lib/store";

/**
 * The API client with the in-memory access token attached.
 *
 * Memoised on the token so TanStack Query sees a stable function identity and
 * does not refetch on every render.
 */
export function useApi() {
  const token = useAuth((state) => state.accessToken);

  return useMemo(
    () => ({
      get: <T,>(path: string, options?: RequestOptions) =>
        apiFetch<T>(path, { ...options, method: "GET", token }),
      post: <T,>(path: string, body?: unknown, options?: RequestOptions) =>
        apiFetch<T>(path, { ...options, method: "POST", body, token }),
      patch: <T,>(path: string, body?: unknown, options?: RequestOptions) =>
        apiFetch<T>(path, { ...options, method: "PATCH", body, token }),
    }),
    [token],
  );
}
