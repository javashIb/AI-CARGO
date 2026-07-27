"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { API_V1 } from "@/lib/api";
import { useAuth, type AuthUser } from "@/lib/store";

/**
 * Query defaults tuned for a live demo (P14): keep data warm for 30s, retry
 * twice with backoff so one flaky request on venue wifi does not blank a
 * screen, and never refetch on window focus mid-presentation.
 */
function makeQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        gcTime: 5 * 60_000,
        retry: 2,
        retryDelay: (attempt) => Math.min(1000 * 2 ** attempt, 4000),
        refetchOnWindowFocus: false,
      },
    },
  });
}

/**
 * Restores a session on load by exchanging the httpOnly refresh cookie for a
 * fresh access token. Failure is normal (nobody signed in yet) and must be
 * silent.
 */
function SessionRestorer({ children }: { children: React.ReactNode }) {
  const setSession = useAuth((state) => state.setSession);
  const markHydrated = useAuth((state) => state.markHydrated);

  useEffect(() => {
    let cancelled = false;

    void (async () => {
      try {
        // No body: the backend reads the httpOnly refresh cookie the browser
        // replays automatically because of `credentials: "include"`.
        const response = await fetch(`${API_V1}/auth/refresh`, {
          method: "POST",
          credentials: "include",
        });
        if (!response.ok) throw new Error("no session");
        const data = (await response.json()) as {
          access_token: string;
          user: AuthUser;
        };
        if (!cancelled) setSession(data.access_token, data.user);
      } catch {
        if (!cancelled) markHydrated();
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [setSession, markHydrated]);

  return <>{children}</>;
}

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(makeQueryClient);

  return (
    <QueryClientProvider client={queryClient}>
      <SessionRestorer>{children}</SessionRestorer>
    </QueryClientProvider>
  );
}
