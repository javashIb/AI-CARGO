"use client";

import { useEffect, useRef } from "react";
import gsap from "gsap";
import { Star, Truck } from "lucide-react";

import { ScoreBreakdown } from "@/components/match/ScoreBreakdown";
import { formatDateTime, formatKm, formatUZS } from "@/lib/format";
import { t, translateReason, type Locale } from "@/lib/i18n";
import type { MatchItem } from "@/lib/types";
import { cn } from "@/lib/utils";

/**
 * One ranked match.
 *
 * The card leads with the score bar, but the reason chips underneath are what
 * make it credible — a judge reads "eliminates 571 empty km" and understands
 * the product without needing the score explained.
 */
export function MatchCard({
  match,
  locale,
  selected,
  onSelect,
  onHover,
}: {
  match: MatchItem;
  locale: Locale;
  selected: boolean;
  onSelect: () => void;
  onHover: (hovering: boolean) => void;
}) {
  const barRef = useRef<HTMLDivElement | null>(null);

  // Fill the score bar from zero on mount, staggered by rank so the list
  // resolves top-to-bottom rather than all at once.
  useEffect(() => {
    const bar = barRef.current;
    if (!bar) return;

    const target = `${Math.max(0, Math.min(1, match.total_score)) * 100}%`;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      gsap.set(bar, { width: target });
      return;
    }

    const context = gsap.context(() => {
      gsap.fromTo(
        bar,
        { width: "0%" },
        {
          width: target,
          duration: 0.9,
          delay: Math.min(match.rank, 10) * 0.06,
          ease: "power3.out",
        },
      );
    }, bar);

    return () => context.revert();
  }, [match.total_score, match.rank]);

  const chips = match.explanation.map((key) => translateReason(key, locale));

  return (
    <article
      onClick={onSelect}
      onMouseEnter={() => onHover(true)}
      onMouseLeave={() => onHover(false)}
      className={cn(
        "cursor-pointer rounded-xl border bg-card/50 p-4 transition-all",
        selected
          ? "border-primary/60 bg-card glow-match"
          : "border-border hover:border-zinc-700 hover:bg-card/80",
      )}
    >
      {match.is_backhaul && match.empty_km_saved >= 20 && (
        <div className="-mx-4 -mt-4 mb-4 rounded-t-xl bg-primary/10 px-4 py-2">
          <p className="text-xs font-medium text-primary">
            {t(locale, "match.savesEmpty", {
              km: Math.round(match.empty_km_saved),
            })}
          </p>
        </div>
      )}

      <header className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3">
          <span
            className={cn(
              "num mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-lg text-xs font-semibold",
              match.rank === 1
                ? "bg-primary text-primary-foreground"
                : "bg-secondary text-muted-foreground",
            )}
          >
            {match.rank}
          </span>
          <div className="min-w-0">
            <p className="truncate text-sm font-medium">
              {match.carrier_company ?? match.carrier_name}
            </p>
            <div className="mt-0.5 flex flex-wrap items-center gap-x-2.5 gap-y-1 text-[11px] text-muted-foreground">
              <span className="inline-flex items-center gap-1">
                <Star className="size-3 fill-warn text-warn" />
                <span className="num">{match.carrier_rating.toFixed(2)}</span>
              </span>
              <span className="inline-flex items-center gap-1">
                <Truck className="size-3" />
                {match.v_type}
              </span>
              <span className="font-mono">{match.plate_number}</span>
            </div>
          </div>
        </div>

        <div className="shrink-0 text-right">
          <p className="num text-xl font-semibold tracking-tight">
            {(match.total_score * 100).toFixed(0)}
          </p>
          <p className="font-mono text-[9px] uppercase tracking-wider text-muted-foreground">
            {t(locale, "match.score")}
          </p>
        </div>
      </header>

      <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-white/[0.06]">
        <div ref={barRef} className="h-full rounded-full bg-primary" style={{ width: 0 }} />
      </div>

      <div className="mt-4">
        <ScoreBreakdown breakdown={match.score_breakdown} locale={locale} />
      </div>

      {chips.length > 0 && (
        <ul className="mt-4 flex flex-wrap gap-1.5">
          {chips.map((chip, index) => (
            <li
              key={`${chip.label}-${index}`}
              className={cn(
                "rounded-full border px-2.5 py-1 text-[10px] leading-none",
                chip.emphasis === "backhaul"
                  ? "border-primary/40 bg-primary/10 text-primary glow-match"
                  : "border-border bg-secondary/60 text-muted-foreground",
              )}
            >
              {chip.label}
            </li>
          ))}
        </ul>
      )}

      <footer className="mt-4 flex flex-wrap items-end justify-between gap-3 border-t border-border pt-3">
        <dl className="flex gap-5 text-[11px]">
          <div>
            <dt className="text-muted-foreground">{t(locale, "match.deadhead")}</dt>
            <dd className="num mt-0.5 font-medium">{formatKm(match.deadhead_km)}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">{t(locale, "match.eta")}</dt>
            <dd className="num mt-0.5 font-medium">
              {match.eta_pickup ? formatDateTime(match.eta_pickup) : "—"}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">{t(locale, "match.price")}</dt>
            <dd className="num mt-0.5 font-medium text-primary">
              {formatUZS(match.suggested_price_uzs)}
            </dd>
          </div>
        </dl>
      </footer>
    </article>
  );
}
