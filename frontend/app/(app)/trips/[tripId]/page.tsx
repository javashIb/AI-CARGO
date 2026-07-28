"use client";

import Link from "next/link";
import dynamic from "next/dynamic";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, Leaf, Radar, Star, Truck } from "lucide-react";

import { StatusPill } from "@/components/ui/status-pill";
import { formatDateTime, formatKm, formatUZS } from "@/lib/format";
import { primaryRole } from "@/lib/roles";
import { useAuth, useLocale } from "@/lib/store";
import type { TripDetail } from "@/lib/types";
import { useApi } from "@/lib/use-api";

const TrackingMap = dynamic(
  () => import("@/components/map/TrackingMap").then((m) => m.TrackingMap),
  { ssr: false, loading: () => <div className="skeleton size-full rounded-xl" /> },
);

/** Forward-only progression a driver can report. */
const NEXT_STATUS: Record<string, string> = {
  ASSIGNED: "AT_PICKUP",
  AT_PICKUP: "LOADED",
  LOADED: "IN_TRANSIT",
  IN_TRANSIT: "AT_DROPOFF",
  AT_DROPOFF: "DELIVERED",
};

export default function TripDetailPage({
  params,
}: {
  params: { tripId: string };
}) {
  const { tripId } = params;
  const locale = useLocale();
  const api = useApi();
  const queryClient = useQueryClient();
  const user = useAuth((state) => state.user);
  const isCarrier = user ? primaryRole(user.roles) === "CARRIER" : false;

  const { data: trip, isLoading } = useQuery({
    queryKey: ["trip", tripId],
    queryFn: () => api.get<TripDetail>(`/trips/${tripId}`),
    // Live tracking: the position must not be minutes stale.
    refetchInterval: 10_000,
  });

  const advance = useMutation({
    mutationFn: (status: string) =>
      api.post(`/trips/${tripId}/events`, { status }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["trip", tripId] });
      void queryClient.invalidateQueries({ queryKey: ["trips"] });
    },
  });

  const live = trip && !["DELIVERED", "CANCELLED"].includes(trip.status);
  const next = trip ? NEXT_STATUS[trip.status] : undefined;

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <Link
        href="/trips"
        className="inline-flex items-center gap-1.5 text-xs text-muted-foreground transition-colors hover:text-foreground"
      >
        <ArrowLeft className="size-3.5" />
        {isCarrier
          ? { uz: "Mening reyslarim", ru: "Мои рейсы", en: "My jobs" }[locale]
          : { uz: "Kuzatuv", ru: "Отслеживание", en: "Tracking" }[locale]}
      </Link>

      <header className="mt-4 flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="truncate text-2xl font-semibold tracking-tight">
              {trip?.load.title ?? <span className="skeleton inline-block h-7 w-64" />}
            </h1>
            {trip && <StatusPill status={trip.status} />}
          </div>
          {trip && (
            <p className="mt-1.5 flex flex-wrap items-center gap-x-2 text-sm text-muted-foreground">
              <span>{trip.load.pickup_city}</span>
              <ArrowRight className="size-3.5" />
              <span>{trip.load.dropoff_city}</span>
              <span className="text-zinc-700">·</span>
              <span className="num">{formatKm(trip.load.route_km)}</span>
              <span className="text-zinc-700">·</span>
              <span className="font-mono text-xs">{trip.vehicle.plate_number}</span>
            </p>
          )}
        </div>

        {isCarrier && next && (
          <button
            type="button"
            onClick={() => advance.mutate(next)}
            disabled={advance.isPending}
            className="inline-flex shrink-0 items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:scale-[1.02] disabled:opacity-60"
          >
            <Truck className="size-4" />
            {next.replace(/_/g, " ")}
          </button>
        )}
      </header>

      {/* progress ---------------------------------------------------------- */}
      {trip?.progress && live && (
        <div className="mt-6 rounded-xl border border-border bg-card/40 p-5">
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
              {{ uz: "Yo'l bosib o'tildi", ru: "Пройдено пути", en: "Route progress" }[locale]}
            </p>
            <p className="num text-sm">
              <span className="font-semibold text-primary">
                {trip.progress.percent.toFixed(0)}%
              </span>
              <span className="ml-2 text-muted-foreground">
                {formatKm(trip.progress.remaining_km)}{" "}
                {{ uz: "qoldi", ru: "осталось", en: "remaining" }[locale]}
              </span>
            </p>
          </div>
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/[0.06]">
            <div
              className="h-full rounded-full bg-primary transition-[width] duration-1000 ease-out"
              style={{ width: `${Math.min(100, Math.max(0, trip.progress.percent))}%` }}
            />
          </div>
        </div>
      )}

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        {/* map ------------------------------------------------------------- */}
        <div>
          {isLoading || !trip ? (
            <div className="skeleton h-[420px] rounded-xl" />
          ) : (
            <>
              <TrackingMap
                pickup={trip.load.pickup}
                dropoff={trip.load.dropoff}
                vehicle={trip.vehicle.location}
                trail={trip.trail}
                pickupCity={trip.load.pickup_city}
                dropoffCity={trip.load.dropoff_city}
                className="h-[420px] w-full overflow-hidden rounded-xl border border-border"
              />
              <div className="mt-3 flex flex-wrap gap-4 text-[10px] text-muted-foreground">
                <Legend className="bg-sky-400" label={{ uz: "rejalashtirilgan yo'l", ru: "плановый маршрут", en: "planned route" }[locale]} />
                <Legend className="bg-primary" label={{ uz: "haqiqiy yo'l (GPS)", ru: "фактический путь (GPS)", en: "actual path (GPS)" }[locale]} />
                <Legend className="bg-warn" label={{ uz: "mashina hozir", ru: "машина сейчас", en: "truck now" }[locale]} />
              </div>
              {trip.trail.length === 0 && live && (
                <p className="mt-3 rounded-lg border border-border bg-card/40 px-3 py-2 text-[11px] text-muted-foreground">
                  {{
                    uz: "GPS izlari hali yo'q. Simulyatorni ishga tushiring: make simulate",
                    ru: "GPS-следов пока нет. Запустите симулятор: make simulate",
                    en: "No GPS breadcrumbs yet. Start the simulator: make simulate",
                  }[locale]}
                </p>
              )}
            </>
          )}
        </div>

        {/* side ------------------------------------------------------------- */}
        <div className="space-y-4">
          {trip && (
            <>
              <div className="rounded-xl border border-border bg-card/40 p-5">
                <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
                  {isCarrier
                    ? { uz: "Bu reys", ru: "Этот рейс", en: "This job" }[locale]
                    : { uz: "Tashuvchi", ru: "Перевозчик", en: "Carrier" }[locale]}
                </p>

                {!isCarrier && (
                  <p className="mt-3 flex items-center gap-2 text-sm">
                    <Star className="size-3.5 fill-warn text-warn" />
                    {trip.carrier.company ?? trip.carrier.name}
                  </p>
                )}

                <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-4 text-xs">
                  <div>
                    <dt className="text-[10px] uppercase tracking-wider text-muted-foreground">
                      {isCarrier
                        ? { uz: "Daromad", ru: "Доход", en: "Earnings" }[locale]
                        : { uz: "Narx", ru: "Стоимость", en: "Price" }[locale]}
                    </dt>
                    <dd className="num mt-1 text-sm font-medium text-primary">
                      {formatUZS(trip.agreed_price_uzs)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[10px] uppercase tracking-wider text-muted-foreground">
                      {{ uz: "Masofa", ru: "Расстояние", en: "Distance" }[locale]}
                    </dt>
                    <dd className="num mt-1 text-sm font-medium">
                      {formatKm(trip.planned_km)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[10px] uppercase tracking-wider text-muted-foreground">
                      {{ uz: "Tejalgan bo'sh km", ru: "Сэкономлено порожних", en: "Empty km saved" }[locale]}
                    </dt>
                    <dd className="num mt-1 text-sm font-medium text-primary">
                      {formatKm(trip.empty_km_saved)}
                    </dd>
                  </div>
                  <div>
                    <dt className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-muted-foreground">
                      <Leaf className="size-3" />
                      CO₂
                    </dt>
                    <dd className="num mt-1 text-sm font-medium">
                      {Math.round(trip.co2_saved_kg)} kg
                    </dd>
                  </div>
                </dl>
              </div>

              {/* event timeline */}
              <div className="rounded-xl border border-border bg-card/40 p-5">
                <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
                  {{ uz: "Reys tarixi", ru: "История рейса", en: "Trip timeline" }[locale]}
                </p>
                <ol className="mt-4 space-y-0">
                  {trip.events.map((event, index) => {
                    const last = index === trip.events.length - 1;
                    return (
                      <li key={`${event.status}-${event.created_at}`} className="flex gap-3">
                        <div className="flex flex-col items-center">
                          <span
                            className={`mt-1 size-2 shrink-0 rounded-full ${
                              last && live ? "bg-primary" : "bg-zinc-600"
                            }`}
                          />
                          {!last && <span className="h-full w-px flex-1 bg-border" />}
                        </div>
                        <div className={last ? "pb-0" : "pb-5"}>
                          <p className="text-xs font-medium">
                            {event.status.replace(/_/g, " ")}
                          </p>
                          <p className="num mt-0.5 text-[11px] text-muted-foreground">
                            {formatDateTime(event.created_at)}
                          </p>
                          {event.note && (
                            <p className="mt-1 text-[11px] text-muted-foreground">
                              {event.note}
                            </p>
                          )}
                        </div>
                      </li>
                    );
                  })}
                </ol>
              </div>

              {live && (
                <p className="flex items-center gap-2 text-[11px] text-muted-foreground">
                  <Radar className="size-3.5 text-primary" />
                  {{
                    uz: "Pozitsiya har 10 soniyada yangilanadi",
                    ru: "Позиция обновляется каждые 10 секунд",
                    en: "Position refreshes every 10 seconds",
                  }[locale]}
                </p>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function Legend({ className, label }: { className: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className={`inline-block h-0.5 w-4 rounded-full ${className}`} />
      {label}
    </span>
  );
}
