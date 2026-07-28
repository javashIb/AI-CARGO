"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { Check, UserCog } from "lucide-react";

import { apiFetch } from "@/lib/api";
import { useAuth, useLocale, type AuthUser } from "@/lib/store";
import { DEMO_PERSONAS, ROLE_LABEL, primaryRole } from "@/lib/roles";
import { cn } from "@/lib/utils";

/**
 * Switch persona in one click (CLAUDE.md §P7).
 *
 * On stage you need to go from "I am the cargo owner posting this load" to
 * "I am the driver who just got the job" without a login screen in between.
 * Visible only in demo mode.
 */
export function RoleSwitcher({ className }: { className?: string }) {
  const locale = useLocale();
  const router = useRouter();
  const queryClient = useQueryClient();
  const user = useAuth((state) => state.user);
  const setSession = useAuth((state) => state.setSession);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);

  if (process.env.NEXT_PUBLIC_DEMO_MODE === "false") return null;

  const current = user ? primaryRole(user.roles) : null;

  async function switchTo(phone: string) {
    setBusy(phone);
    try {
      const pair = await apiFetch<{ access_token: string; user: AuthUser }>(
        "/auth/demo",
        { method: "POST", body: { phone }, credentials: "include" },
      );
      setSession(pair.access_token, pair.user);
      // Every cached query belongs to the previous persona.
      queryClient.clear();
      setOpen(false);
      router.push("/dashboard");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className={cn("relative", className)}>
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        className="inline-flex w-full items-center gap-2 rounded-lg border border-border px-2.5 py-2 text-xs text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground"
      >
        <UserCog className="size-3.5 shrink-0" />
        <span className="truncate">
          {current ? ROLE_LABEL[current][locale] : "—"}
        </span>
      </button>

      {open && (
        <>
          <div
            className="fixed inset-0 z-40"
            onClick={() => setOpen(false)}
            aria-hidden
          />
          <ul className="absolute bottom-full left-0 z-50 mb-1.5 w-full min-w-[180px] overflow-hidden rounded-lg border border-border bg-popover shadow-xl">
            {DEMO_PERSONAS.map((persona) => {
              const active = current === persona.role;
              return (
                <li key={persona.phone}>
                  <button
                    type="button"
                    disabled={busy !== null}
                    onClick={() => void switchTo(persona.phone)}
                    className={cn(
                      "flex w-full items-center justify-between gap-2 px-3 py-2.5 text-left text-xs transition-colors disabled:opacity-50",
                      active
                        ? "bg-secondary text-foreground"
                        : "text-muted-foreground hover:bg-secondary/60 hover:text-foreground",
                    )}
                  >
                    <span>{ROLE_LABEL[persona.role][locale]}</span>
                    {active && <Check className="size-3.5 shrink-0 text-primary" />}
                  </button>
                </li>
              );
            })}
          </ul>
        </>
      )}
    </div>
  );
}
