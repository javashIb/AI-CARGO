"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight } from "lucide-react";

import { formatKm, formatUZS } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useAuth, useLocale } from "@/lib/store";
import type { LoadListResponse } from "@/lib/types";
import { useApi } from "@/lib/use-api";

interface ImpactResponse {
  totals: {
    empty_km_saved: number;
    co2_saved_kg: number;
    uzs_returned_to_carriers: number;
    delivered_trips: number;
    avg_match_seconds: number;
    match_acceptance_rate: number;
  };
  live: {
    trucks_returning_empty: number;
    empty_km_on_the_road_now: number;
  };
}

export default function DashboardPage() {
  const locale = useLocale();
  const api = useApi();
  const user = useAuth((state) => state.user);

  const { data: impact } = useQuery({
    queryKey: ["impact"],
    queryFn: () => api.get<ImpactResponse>("/analytics/impact"),
  });

  const { data: loads } = useQuery({
    queryKey: ["loads", "recent"],
    queryFn: () => api.get<LoadListResponse>("/loads", { query: { status: "OPEN", limit: 5 } }),
  });

  const isCarrier = user?.roles.includes("CARRIER") ?? false;

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <header>
        <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">
          {user?.roles.join(" · ")}
        </p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight">
          {user?.full_name}
        </h1>
      </header>

      <section className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label={t(locale, "stats.emptyKmSaved")}
          value={impact?.totals.empty_km_saved}
          format={(value) => formatKm(value)}
          accent
        />
        <KpiCard
          label={t(locale, "stats.co2Saved")}
          value={impact?.totals.co2_saved_kg}
          format={(value) => `${Math.round(value).toLocaleString("ru-RU")} kg`}
        />
        <KpiCard
          label={
            isCarrier
              ? locale === "uz"
                ? "Haydovchilarga qaytdi"
                : locale === "ru"
                  ? "Возвращено водителям"
                  : "Returned to drivers"
              : locale === "uz"
                ? "Tejalgan mablag'"
                : locale === "ru"
                  ? "Сэкономлено"
                  : "Value recovered"
          }
          value={impact?.totals.uzs_returned_to_carriers}
          format={(value) => formatUZS(value)}
        />
        <KpiCard
          label={t(locale, "stats.emptyNow")}
          value={impact?.live.trucks_returning_empty}
          format={(value) => String(Math.round(value))}
          warn
        />
      </section>

      <section className="mt-10">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-medium">{t(locale, "nav.loads")}</h2>
          <Link
            href="/loads"
            className="inline-flex items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-foreground"
          >
            {locale === "uz" ? "Barchasi" : locale === "ru" ? "Все" : "All"}
            <ArrowRight className="size-3" />
          </Link>
        </div>

        <div className="mt-3 space-y-2">
          {!loads &&
            Array.from({ length: 3 }).map((_, index) => (
              <div key={index} className="skeleton h-16 rounded-xl" />
            ))}

          {loads?.items.map((load) => (
            <Link
              key={load.id}
              href={`/matches/${load.id}`}
              className="flex items-center justify-between gap-4 rounded-xl border border-border bg-card/40 px-4 py-3 transition-colors hover:border-zinc-700"
            >
              <div className="min-w-0">
                <p className="truncate text-sm">{load.title}</p>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  {load.pickup_city} → {load.dropoff_city}
                </p>
              </div>
              <span className="num shrink-0 text-xs text-muted-foreground">
                {formatKm(load.route_km)}
              </span>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}

function KpiCard({
  label,
  value,
  format,
  accent = false,
  warn = false,
}: {
  label: string;
  value: number | undefined;
  format: (value: number) => string;
  accent?: boolean;
  warn?: boolean;
}) {
  return (
    <div className="rounded-xl border border-border bg-card/40 p-5">
      <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
        {label}
      </p>
      <p
        className={`mt-3 text-2xl font-semibold tracking-tight ${
          accent ? "text-primary" : warn ? "text-warn" : "text-foreground"
        }`}
      >
        {value === undefined ? (
          <span className="skeleton inline-block h-7 w-24 align-middle" />
        ) : (
          <span className="num">{format(value)}</span>
        )}
      </p>
    </div>
  );
}
