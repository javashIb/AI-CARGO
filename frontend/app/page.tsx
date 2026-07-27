"use client";

import { useEffect, useState } from "react";
import { API_URL, fetchHealth } from "@/lib/api";

type Probe =
  | { state: "checking" }
  | { state: "up"; demoMode: boolean }
  | { state: "down"; reason: string };

/**
 * P0 scaffold page. Its job is to prove the container wiring end to end:
 * a dark page that reaches the API from the browser.
 * P12 replaces this with the real landing page.
 */
export default function ScaffoldPage() {
  const [probe, setProbe] = useState<Probe>({ state: "checking" });

  useEffect(() => {
    let cancelled = false;
    fetchHealth()
      .then((health) => {
        if (!cancelled) setProbe({ state: "up", demoMode: health.demo_mode });
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setProbe({
            state: "down",
            reason: error instanceof Error ? error.message : "unreachable",
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main className="mx-auto flex min-h-dvh max-w-3xl flex-col justify-center gap-10 px-6 py-16">
      <div className="space-y-3">
        <p className="font-mono text-xs uppercase tracking-[0.2em] text-muted-foreground">
          Yuk + AI
        </p>
        <h1 className="text-5xl font-semibold tracking-tight sm:text-6xl">
          YUKAI
        </h1>
        <p className="max-w-xl text-balance text-lg text-muted-foreground">
          O&apos;zbekiston yuk mashinalari kilometrlarining{" "}
          <span className="num font-semibold text-warn">40%</span> ini bo&apos;sh bosib
          o&apos;tadi. Biz buni sun&apos;iy intellekt bilan hal qilamiz.
        </p>
      </div>

      <div className="rounded-lg border border-border bg-card p-5">
        <div className="flex items-center justify-between gap-4">
          <div className="space-y-1">
            <p className="text-sm font-medium">Backend API</p>
            <p className="font-mono text-xs text-muted-foreground">{API_URL}</p>
          </div>
          <StatusPill probe={probe} />
        </div>

        {probe.state === "down" && (
          <p className="mt-4 border-t border-border pt-4 text-xs text-muted-foreground">
            API javob bermayapti ({probe.reason}). Tekshiring:{" "}
            <code className="font-mono text-foreground">docker compose ps</code>
          </p>
        )}
      </div>

      <p className="font-mono text-xs text-muted-foreground">
        P0 scaffold · keyingi bosqich: P1 — schema va migratsiyalar
      </p>
    </main>
  );
}

function StatusPill({ probe }: { probe: Probe }) {
  if (probe.state === "checking") {
    return <div className="skeleton h-7 w-24" />;
  }

  if (probe.state === "down") {
    return (
      <span className="inline-flex items-center gap-2 rounded-full border border-destructive/40 bg-destructive/10 px-3 py-1 text-xs font-medium text-destructive">
        <span className="size-1.5 rounded-full bg-destructive" />
        offline
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-2 rounded-full border border-primary/40 bg-primary/10 px-3 py-1 text-xs font-medium text-primary">
      <span className="size-1.5 rounded-full bg-primary" />
      healthy{probe.demoMode ? " · demo" : ""}
    </span>
  );
}
