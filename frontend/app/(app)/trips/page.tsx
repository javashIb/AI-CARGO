"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Radar, Truck } from "lucide-react";

import { StatusPill } from "@/components/ui/status-pill";
import { formatDateTime, formatKm, formatUZS } from "@/lib/format";
import { primaryRole, tripScopeFor } from "@/lib/roles";
import { useAuth, useLocale } from "@/lib/store";
import type { TripItem } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

type Filter = "active" | "all";

/**
 * The same route means two different things.
 *
 * A carrier opens this to see the jobs they took and what they earned. A
 * shipper opens it to see where their cargo is. Scope, title and columns all
 * follow from that, rather than showing everyone a generic trip table.
 */
export default function TripsPage() {
  const locale = useLocale();
  const api = useApi();
  const user = useAuth((state) => state.user);
  const role = user ? primaryRole(user.roles) : "SHIPPER";
  const scope = tripScopeFor(role);
  const isCarrier = role === "CARRIER";

  const [filter, setFilter] = useState<Filter>("active");

  const { data, isLoading } = useQuery({
    queryKey: ["trips", scope, filter, user?.id],
    queryFn: () =>
      api.get<{ items: TripItem[]; count: number; active_count: number }>("/trips", {
        query: { scope, limit: 100, active_only: filter === "active" },
      }),
    enabled: Boolean(user),
    // Cargo moves; a stale tracking screen is worse than a slightly chatty one.
    refetchInterval: 20_000,
  });

  const trips = data?.items ?? [];

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            {isCarrier
              ? { uz: "Mening reyslarim", ru: "Мои рейсы", en: "My jobs" }[locale]
              : { uz: "Yuklarni kuzatish", ru: "Отслеживание грузов", en: "Track shipments" }[locale]}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {isCarrier
              ? {
                  uz: "Siz olgan ishlar va bajarilgan reyslar tarixi",
                  ru: "Взятые вами работы и история выполненных рейсов",
                  en: "Work you took on, and the history of what you delivered",
                }[locale]
              : {
                  uz: "Yuklaringiz hozir qayerda — GPS orqali jonli kuzatuv",
                  ru: "Где сейчас ваши грузы — живое отслеживание по GPS",
                  en: "Where your cargo is right now — live GPS tracking",
                }[locale]}
          </p>
        </div>

        <div className="inline-flex rounded-full border border-border p-0.5">
          {(["active", "all"] as Filter[]).map((option) => (
            <button
              key={option}
              type="button"
              onClick={() => setFilter(option)}
              className={cn(
                "rounded-full px-4 py-1.5 text-xs font-medium transition-colors",
                filter === option
                  ? "bg-foreground text-background"
                  : "text-muted-foreground hover:text-foreground",
              )}
            >
              {option === "active"
                ? { uz: "Faol", ru: "Активные", en: "Active" }[locale]
                : { uz: "Barchasi", ru: "Все", en: "All" }[locale]}
            </button>
          ))}
        </div>
      </header>

      <div className="mt-6 space-y-2">
        {isLoading &&
          Array.from({ length: 5 }).map((_, index) => (
            <div key={index} className="skeleton h-20 rounded-xl" />
          ))}

        {!isLoading && trips.length === 0 && (
          <div className="rounded-xl border border-dashed border-border px-6 py-16 text-center">
            <Truck className="mx-auto size-6 text-muted-foreground" />
            <p className="mt-4 text-sm text-muted-foreground">
              {filter === "active"
                ? {
                    uz: "Hozircha faol reys yo'q",
                    ru: "Активных рейсов пока нет",
                    en: "Nothing active right now",
                  }[locale]
                : {
                    uz: "Hali reys yo'q",
                    ru: "Рейсов пока нет",
                    en: "No trips yet",
                  }[locale]}
            </p>
            <Link
              href={isCarrier ? "/loads" : "/loads/new"}
              className="mt-4 inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2 text-xs font-medium text-primary-foreground"
            >
              {isCarrier
                ? { uz: "Ish topish", ru: "Найти работу", en: "Find work" }[locale]
                : { uz: "Yuk joylashtirish", ru: "Разместить груз", en: "Post a load" }[locale]}
            </Link>
          </div>
        )}

        {trips.map((trip) => {
          const live = !["DELIVERED", "CANCELLED"].includes(trip.status);
          return (
            <Link
              key={trip.id}
              href={`/trips/${trip.id}`}
              className="group flex flex-wrap items-center gap-x-5 gap-y-3 rounded-xl border border-border bg-card/40 px-4 py-3.5 transition-colors hover:border-zinc-700 hover:bg-card/70"
            >
              <StatusPill status={trip.status} />

              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium">{trip.load.title}</p>
                <p className="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-muted-foreground">
                  <span>{trip.load.pickup_city}</span>
                  <ArrowRight className="size-3" />
                  <span>{trip.load.dropoff_city}</span>
                  <span className="text-zinc-700">·</span>
                  <span className="num">{formatKm(trip.load.route_km)}</span>
                  {trip.completed_at && (
                    <>
                      <span className="text-zinc-700">·</span>
                      <span className="num">{formatDateTime(trip.completed_at)}</span>
                    </>
                  )}
                </p>
              </div>

              {!isCarrier && (
                <span className="shrink-0 text-xs text-muted-foreground">
                  {trip.carrier.company ?? trip.carrier.name}
                </span>
              )}

              <span className="num shrink-0 font-mono text-[11px] text-muted-foreground">
                {trip.vehicle.plate_number}
              </span>

              {isCarrier ? (
                <span className="num shrink-0 text-sm font-medium text-primary">
                  {formatUZS(trip.agreed_price_uzs)}
                </span>
              ) : (
                live && (
                  <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-primary/40 bg-primary/10 px-2.5 py-1 text-[10px] text-primary">
                    <Radar className="size-3" />
                    {{ uz: "kuzatish", ru: "следить", en: "track" }[locale]}
                  </span>
                )
              )}
            </Link>
          );
        })}
      </div>

      {isCarrier && trips.length > 0 && (
        <p className="mt-6 text-xs text-muted-foreground">
          {{
            uz: `${trips.length} ta reys · jami ${formatUZS(
              trips.reduce((sum, t) => sum + t.agreed_price_uzs, 0),
            )}`,
            ru: `${trips.length} рейсов · всего ${formatUZS(
              trips.reduce((sum, t) => sum + t.agreed_price_uzs, 0),
            )}`,
            en: `${trips.length} trips · ${formatUZS(
              trips.reduce((sum, t) => sum + t.agreed_price_uzs, 0),
            )} total`,
          }[locale]}
        </p>
      )}
    </div>
  );
}
