"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import gsap from "gsap";
import { ArrowLeft, ArrowRight, Sparkles } from "lucide-react";

import { MatchCard } from "@/components/match/MatchCard";
import { RouteDiagram } from "@/components/match/RouteDiagram";
import { formatKm, formatUZS, formatWeight } from "@/lib/format";
import { t, type Locale } from "@/lib/i18n";
import { useLocale } from "@/lib/store";
import type { BidItem, LoadItem, MatchItem, MatchRunResponse } from "@/lib/types";
import { useApi } from "@/lib/use-api";

const STAGES = ["match.stage.filtering", "match.stage.scoring", "match.stage.optimizing"] as const;

export default function MatchesPage({
  params,
}: {
  params: { loadId: string };
}) {
  const { loadId } = params;
  const locale = useLocale();
  const api = useApi();
  const router = useRouter();

  const [selected, setSelected] = useState<MatchItem | null>(null);
  const [hovered, setHovered] = useState<MatchItem | null>(null);
  const [stage, setStage] = useState(-1);

  const { data: load } = useQuery({
    queryKey: ["load", loadId],
    queryFn: () => api.get<LoadItem>(`/loads/${loadId}`),
  });

  const { data: existing, isLoading: loadingMatches } = useQuery({
    queryKey: ["matches", loadId],
    queryFn: () =>
      api.get<{ matches: MatchItem[]; count: number }>(`/loads/${loadId}/matches`),
  });

  const { data: offers } = useQuery({
    queryKey: ["bids", loadId],
    queryFn: () => api.get<{ items: BidItem[] }>(`/loads/${loadId}/bids`),
    refetchInterval: 15_000,
  });

  const run = useMutation({
    mutationFn: () => api.post<MatchRunResponse>(`/loads/${loadId}/match?top_n=10`),
  });

  const acceptBid = useMutation({
    mutationFn: (bidId: string) => api.post(`/bids/${bidId}/accept`),
    onSuccess: () => router.push("/trips"),
  });

  const bids = (offers?.items ?? []).filter((offer) => offer.status === "PENDING");

  const matches: MatchItem[] = run.data?.matches ?? existing?.matches ?? [];
  const stats = run.data?.stats;

  // Auto-select the top match so the map is never empty when results land.
  useEffect(() => {
    if (matches.length > 0 && !selected) setSelected(matches[0] ?? null);
  }, [matches, selected]);

  /**
   * A 2-second staged reveal while the engine runs. The work is genuinely
   * fast (<400 ms), and instant results read as fake — showing the three
   * layers resolving in turn makes the AI legible instead of invisible.
   */
  async function findMatches() {
    setSelected(null);
    setStage(0);
    const started = performance.now();

    const stageTimers = [
      window.setTimeout(() => setStage(1), 650),
      window.setTimeout(() => setStage(2), 1300),
    ];

    try {
      await run.mutateAsync();
      const elapsed = performance.now() - started;
      // Let the animation finish even if the API beat it.
      if (elapsed < 1900) {
        await new Promise((resolve) => setTimeout(resolve, 1900 - elapsed));
      }
    } finally {
      stageTimers.forEach(window.clearTimeout);
      setStage(-1);
    }
  }

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <Link
        href="/loads"
        className="inline-flex items-center gap-1.5 text-xs text-muted-foreground transition-colors hover:text-foreground"
      >
        <ArrowLeft className="size-3.5" />
        {t(locale, "nav.loads")}
      </Link>

      <header className="mt-4 flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <h1 className="truncate text-2xl font-semibold tracking-tight">
            {load?.title ?? <span className="skeleton inline-block h-7 w-64" />}
          </h1>
          {load && (
            <p className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-muted-foreground">
              <span>{load.pickup_city}</span>
              <ArrowRight className="size-3.5" />
              <span>{load.dropoff_city}</span>
              <span className="text-zinc-700">·</span>
              <span className="num">{formatKm(load.route_km)}</span>
              <span className="text-zinc-700">·</span>
              <span className="num">{formatWeight(load.weight_kg)}</span>
              <span className="text-zinc-700">·</span>
              <span className="num">
                {formatUZS(load.budget_min_uzs)} – {formatUZS(load.budget_max_uzs)}
              </span>
            </p>
          )}
        </div>

        <button
          type="button"
          onClick={() => void findMatches()}
          disabled={stage >= 0}
          className="inline-flex shrink-0 items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:scale-[1.02] disabled:opacity-60"
        >
          <Sparkles className="size-4" />
          {t(locale, "match.findMatches")}
        </button>
      </header>

      {stage >= 0 && <StageIndicator stage={stage} locale={locale} />}

      {/* Offers carriers have sent for this load. Without this the driver's
          "send offer" goes nowhere visible and the loop never closes. */}
      {bids.length > 0 && (
        <section className="mt-5 rounded-xl border border-primary/30 bg-primary/[0.05] p-5">
          <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-primary">
            {locale === "uz"
              ? `Tashuvchilardan ${bids.length} ta taklif`
              : locale === "ru"
                ? `${bids.length} предложений от перевозчиков`
                : `${bids.length} offers from carriers`}
          </p>
          <ul className="mt-3 space-y-2">
            {bids.map((offer) => (
              <li
                key={offer.id}
                className="flex flex-wrap items-center gap-x-5 gap-y-2 rounded-lg border border-border bg-card/60 px-4 py-3"
              >
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">
                    {offer.carrier_company ?? offer.carrier_name}
                  </p>
                  <p className="mt-0.5 flex items-center gap-2 text-[11px] text-muted-foreground">
                    <span className="font-mono">{offer.plate_number}</span>
                    <span>{offer.v_type}</span>
                    <span className="num">★ {offer.carrier_rating.toFixed(2)}</span>
                  </p>
                </div>
                <span className="num shrink-0 text-sm font-medium text-primary">
                  {formatUZS(offer.amount_uzs)}
                </span>
                <button
                  type="button"
                  onClick={() => acceptBid.mutate(offer.id)}
                  disabled={acceptBid.isPending}
                  className="shrink-0 rounded-full bg-primary px-4 py-2 text-xs font-medium text-primary-foreground disabled:opacity-50"
                >
                  {locale === "uz" ? "Qabul qilish" : locale === "ru" ? "Принять" : "Accept"}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {stats && (
        <p className="mt-4 font-mono text-[11px] text-muted-foreground">
          {t(locale, "match.analyzed", {
            count: stats.candidates_evaluated,
            ms: Math.round(stats.elapsed_ms),
          })}
          <span className="ml-2 text-zinc-700">
            · {stats.radius_km} km · filter {Math.round(stats.filter_ms)}ms · score{" "}
            {Math.round(stats.score_ms)}ms
          </span>
        </p>
      )}

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)]">
        <div className="space-y-3">
          {loadingMatches && matches.length === 0 ? (
            Array.from({ length: 4 }).map((_, index) => (
              <div key={index} className="skeleton h-56 rounded-xl" />
            ))
          ) : matches.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border px-6 py-16 text-center">
              <p className="text-sm text-muted-foreground">{t(locale, "match.empty")}</p>
              <button
                type="button"
                onClick={() => void findMatches()}
                className="mt-4 rounded-full bg-primary px-5 py-2 text-xs font-medium text-primary-foreground"
              >
                {t(locale, "match.findMatches")}
              </button>
            </div>
          ) : (
            matches.map((match) => (
              <MatchCard
                key={match.vehicle_id}
                match={match}
                locale={locale}
                selected={selected?.vehicle_id === match.vehicle_id}
                onSelect={() => setSelected(match)}
                onHover={(hovering) => setHovered(hovering ? match : null)}
              />
            ))
          )}
        </div>

        <div className="lg:sticky lg:top-6 lg:h-[calc(100dvh-6rem)]">
          {load ? (
            <RouteDiagram
              pickup={load.pickup}
              dropoff={load.dropoff}
              pickupCity={load.pickup_city}
              dropoffCity={load.dropoff_city}
              matches={matches}
              selected={selected}
              hovered={hovered}
              className="h-[380px] lg:h-full"
            />
          ) : (
            <div className="skeleton h-[380px] rounded-xl lg:h-full" />
          )}
        </div>
      </div>
    </div>
  );
}

/** Filtering → Scoring → Optimising, one line, ticking through. */
function StageIndicator({ stage, locale }: { stage: number; locale: Locale }) {
  const barRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const bar = barRef.current;
    if (!bar) return;
    const context = gsap.context(() => {
      gsap.fromTo(
        bar,
        { width: "0%" },
        { width: "100%", duration: 1.9, ease: "power1.inOut" },
      );
    }, bar);
    return () => context.revert();
  }, []);

  return (
    <div className="mt-5 rounded-xl border border-border bg-card/50 px-5 py-4">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
        {STAGES.map((key, index) => (
          <span
            key={key}
            className={`font-mono text-[11px] uppercase tracking-[0.18em] transition-colors ${
              index <= stage ? "text-primary" : "text-zinc-700"
            }`}
          >
            {t(locale, key)}
          </span>
        ))}
      </div>
      <div className="mt-3 h-0.5 overflow-hidden rounded-full bg-white/[0.06]">
        <div ref={barRef} className="h-full bg-primary" style={{ width: 0 }} />
      </div>
    </div>
  );
}
