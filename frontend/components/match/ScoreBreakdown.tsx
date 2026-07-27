"use client";

import { useState } from "react";

import { scoreLabel, type Locale } from "@/lib/i18n";
import type { ScoreComponent } from "@/lib/types";
import { cn } from "@/lib/utils";

/** Fixed order so the bars mean the same thing on every card. */
const ORDER = [
  "proximity",
  "backhaul",
  "price_fit",
  "reliability",
  "capacity_fit",
  "cargo_affinity",
] as const;

/**
 * Six stacked mini-bars, one per scoring component, each sized by its weighted
 * contribution to the total.
 *
 * The bars are drawn against the component's own *weight*, not against 1.0 —
 * so a full proximity bar means "this component gave everything it could",
 * which is the honest reading. Hovering reveals the raw value behind it.
 */
export function ScoreBreakdown({
  breakdown,
  locale,
}: {
  breakdown: Record<string, ScoreComponent>;
  locale: Locale;
}) {
  const [open, setOpen] = useState<string | null>(null);

  return (
    <div className="space-y-1.5">
      {ORDER.map((key) => {
        const part = breakdown[key];
        if (!part) return null;

        const fill = Math.max(0, Math.min(1, part.norm)) * 100;
        const isBackhaul = key === "backhaul";

        return (
          <div
            key={key}
            className="relative"
            onMouseEnter={() => setOpen(key)}
            onMouseLeave={() => setOpen(null)}
            onFocus={() => setOpen(key)}
            onBlur={() => setOpen(null)}
          >
            <div className="flex items-center gap-2.5">
              <span className="w-[74px] shrink-0 truncate text-[10px] text-muted-foreground">
                {scoreLabel(key, locale)}
              </span>

              <div
                className="h-1.5 flex-1 overflow-hidden rounded-full bg-white/[0.06]"
                role="meter"
                aria-valuenow={Math.round(part.norm * 100)}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label={scoreLabel(key, locale)}
                tabIndex={0}
              >
                <div
                  className={cn(
                    "h-full rounded-full transition-[width] duration-700 ease-out",
                    isBackhaul && part.norm > 0.5 ? "bg-primary" : "bg-zinc-500",
                  )}
                  style={{ width: `${fill}%` }}
                />
              </div>

              <span className="num w-9 shrink-0 text-right text-[10px] text-muted-foreground">
                {part.contribution.toFixed(3)}
              </span>
            </div>

            {open === key && (
              <div className="absolute left-[74px] top-5 z-20 w-max max-w-[240px] rounded-lg border border-border bg-popover px-3 py-2 text-[11px] shadow-xl">
                <p className="font-medium">{scoreLabel(key, locale)}</p>
                <p className="mt-1 text-muted-foreground">
                  {describeRaw(key, part, locale)}
                </p>
                <p className="mt-1 font-mono text-[10px] text-muted-foreground">
                  {part.norm.toFixed(3)} × {part.weight.toFixed(2)} ={" "}
                  {part.contribution.toFixed(4)}
                </p>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

/** Turn a component's raw payload into the sentence a dispatcher would say. */
function describeRaw(key: string, part: ScoreComponent, locale: Locale): string {
  const raw = part.raw as Record<string, unknown> | null;
  if (!raw || typeof raw !== "object") return "";

  const number = (name: string): number | null => {
    const value = raw[name];
    return typeof value === "number" ? value : null;
  };

  switch (key) {
    case "proximity": {
      const km = number("deadhead_km");
      if (km === null) return "";
      return {
        uz: `Mashina olish nuqtasidan ${km.toFixed(0)} km uzoqlikda`,
        ru: `Машина в ${km.toFixed(0)} км от точки загрузки`,
        en: `Truck is ${km.toFixed(0)} km from pickup`,
      }[locale];
    }
    case "backhaul": {
      const toHome = number("dropoff_to_home_km");
      const isBackhaul = raw["is_backhaul"] === true;
      if (toHome === null) return "";
      return isBackhaul
        ? {
            uz: `Tushirish nuqtasi bazadan ${toHome.toFixed(0)} km — yo'l ustida`,
            ru: `Разгрузка в ${toHome.toFixed(0)} км от базы — по пути`,
            en: `Dropoff is ${toHome.toFixed(0)} km from its base — on the way`,
          }[locale]
        : {
            uz: `Tushirish nuqtasi bazadan ${toHome.toFixed(0)} km`,
            ru: `Разгрузка в ${toHome.toFixed(0)} км от базы`,
            en: `Dropoff is ${toHome.toFixed(0)} km from its base`,
          }[locale];
    }
    case "price_fit": {
      const cost = number("carrier_cost_uzs");
      if (cost === null) return "";
      const grouped = Math.round(cost).toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ");
      return {
        uz: `Tashuvchi tannarxi ${grouped} so'm`,
        ru: `Себестоимость перевозчика ${grouped} сум`,
        en: `Carrier cost ${grouped} so'm`,
      }[locale];
    }
    case "reliability": {
      const rating = number("rating");
      const trips = number("completed_trips");
      if (rating === null) return "";
      return {
        uz: `Reyting ${rating.toFixed(2)} · ${trips ?? 0} reys`,
        ru: `Рейтинг ${rating.toFixed(2)} · ${trips ?? 0} рейсов`,
        en: `Rated ${rating.toFixed(2)} over ${trips ?? 0} trips`,
      }[locale];
    }
    case "capacity_fit": {
      const utilization = number("utilization");
      if (utilization === null) return "";
      const pct = Math.round(utilization * 100);
      return {
        uz: `Mashina ${pct}% to'ladi`,
        ru: `Машина загружена на ${pct}%`,
        en: `Truck is ${pct}% full`,
      }[locale];
    }
    case "cargo_affinity": {
      const same = number("same_type_trips");
      const total = number("total_trips");
      return {
        uz: `${total ?? 0} reysdan ${same ?? 0} tasi shu yuk turida`,
        ru: `${same ?? 0} из ${total ?? 0} рейсов с таким грузом`,
        en: `${same ?? 0} of ${total ?? 0} past trips with this cargo`,
      }[locale];
    }
    default:
      return "";
  }
}
