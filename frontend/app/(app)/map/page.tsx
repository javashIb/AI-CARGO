"use client";

import { useCallback, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { useQuery } from "@tanstack/react-query";
import { Flame, Star, Truck, X } from "lucide-react";

import { formatDateTime, formatKm, formatWeight } from "@/lib/format";
import { roadKm } from "@/lib/geo-uz";
import { primaryRole } from "@/lib/roles";
import { useAuth, useLocale } from "@/lib/store";
import type { VehicleItem } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

// MapLibre touches `window` at import time, so it must not be server-rendered.
const FleetMap = dynamic(
  () => import("@/components/map/FleetMap").then((m) => m.FleetMap),
  {
    ssr: false,
    loading: () => <div className="skeleton size-full" />,
  },
);

const STATUS_STYLE: Record<string, { dot: string; label: Record<string, string> }> = {
  AVAILABLE: {
    dot: "bg-primary",
    label: { uz: "Bo'sh", ru: "Свободен", en: "Available" },
  },
  EN_ROUTE: {
    dot: "bg-sky-400",
    label: { uz: "Yo'lda", ru: "В пути", en: "En route" },
  },
  RETURNING_EMPTY: {
    dot: "bg-warn",
    label: { uz: "Bo'sh qaytmoqda", ru: "Возвращается пустым", en: "Returning empty" },
  },
  MAINTENANCE: {
    dot: "bg-violet-400",
    label: { uz: "Ta'mirda", ru: "На ремонте", en: "Maintenance" },
  },
  OFFLINE: {
    dot: "bg-zinc-600",
    label: { uz: "Oflayn", ru: "Офлайн", en: "Offline" },
  },
};

export default function MapPage() {
  const locale = useLocale();
  const api = useApi();
  const user = useAuth((state) => state.user);
  const isCarrier = user ? primaryRole(user.roles) === "CARRIER" : false;

  const [selected, setSelected] = useState<VehicleItem | null>(null);
  const [heatmap, setHeatmap] = useState(false);
  const [live, setLive] = useState(false);
  // A carrier cares about their own trucks first; a shipper wants the whole
  // market. Same screen, different default.
  const [mineOnly, setMineOnly] = useState(isCarrier);

  const { data, refetch } = useQuery({
    queryKey: ["vehicles", "fleet", mineOnly, user?.id],
    queryFn: () =>
      api.get<{ items: VehicleItem[]; count: number }>("/vehicles", {
        query: { limit: 500, mine: mineOnly },
      }),
    // The websocket carries live movement; this is just the periodic
    // reconciliation in case a frame was missed.
    refetchInterval: 30_000,
  });

  const vehicles = data?.items ?? [];
  const counts = vehicles.reduce<Record<string, number>>((acc, vehicle) => {
    acc[vehicle.status] = (acc[vehicle.status] ?? 0) + 1;
    return acc;
  }, {});

  const handleSelect = useCallback((vehicle: VehicleItem | null) => {
    setSelected(vehicle);
  }, []);

  const handleLiveChange = useCallback((connected: boolean) => {
    setLive(connected);
  }, []);

  /**
   * Keep the fleet moving where there is no websocket.
   *
   * A serverless host cannot hold a socket open or run the position simulator,
   * so the map steps the fleet itself and refetches. A static map reads as a
   * screenshot, which is the wrong impression for a live operations view. When
   * the socket *is* connected something else is already moving the trucks, so
   * this stays out of the way.
   */
  useEffect(() => {
    if (live) return;
    const timer = setInterval(() => {
      void api
        .post("/demo/advance")
        .then(() => refetch())
        .catch(() => {
          /* demo mode off, or no permission — leave the map static */
        });
    }, 3000);
    return () => clearInterval(timer);
  }, [live, api, refetch]);

  return (
    <div className="relative h-[calc(100dvh-3.25rem)] lg:h-dvh">
      <FleetMap
        vehicles={vehicles}
        showHeatmap={heatmap}
        onSelect={handleSelect}
        onLiveChange={handleLiveChange}
        className="size-full"
      />

      {/* legend + heatmap toggle */}
      <div className="pointer-events-none absolute inset-x-0 top-0 flex flex-wrap items-start justify-between gap-3 p-4">
        <div className="pointer-events-auto rounded-xl border border-border bg-background/85 px-4 py-3 backdrop-blur">
          <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
            {locale === "uz" ? "Park" : locale === "ru" ? "Парк" : "Fleet"} ·{" "}
            <span className="num text-foreground">{vehicles.length}</span>
          </p>
          <ul className="mt-2.5 space-y-1.5">
            {Object.entries(STATUS_STYLE).map(([status, style]) => (
              <li key={status} className="flex items-center gap-2 text-[11px]">
                <span className={cn("size-2 rounded-full", style.dot)} />
                <span className="flex-1 text-muted-foreground">
                  {style.label[locale] ?? status}
                </span>
                <span className="num font-medium">{counts[status] ?? 0}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="pointer-events-auto flex flex-wrap justify-end gap-2">
          {isCarrier && (
            <div className="inline-flex rounded-full border border-border bg-background/85 p-0.5 backdrop-blur">
              {[
                { value: true, label: { uz: "Mening parkim", ru: "Мой парк", en: "My fleet" } },
                { value: false, label: { uz: "Butun bozor", ru: "Весь рынок", en: "Whole market" } },
              ].map((option) => (
                <button
                  key={String(option.value)}
                  type="button"
                  onClick={() => setMineOnly(option.value)}
                  className={cn(
                    "rounded-full px-3 py-1.5 text-[11px] font-medium transition-colors",
                    mineOnly === option.value
                      ? "bg-foreground text-background"
                      : "text-muted-foreground hover:text-foreground",
                  )}
                >
                  {option.label[locale]}
                </button>
              ))}
            </div>
          )}

          <button
            type="button"
            onClick={() => setHeatmap((value) => !value)}
            className={cn(
              "inline-flex items-center gap-2 rounded-full border px-4 py-2 text-xs font-medium backdrop-blur transition-colors",
              heatmap
                ? "border-warn/50 bg-warn/15 text-warn"
                : "border-border bg-background/85 text-muted-foreground hover:text-foreground",
            )}
          >
            <Flame className="size-3.5" />
            {locale === "uz"
              ? "Bo'sh mashinalar zichligi"
              : locale === "ru"
                ? "Плотность порожних"
                : "Empty truck density"}
          </button>
        </div>
      </div>

      {/* vehicle detail panel */}
      {selected && (
        <aside className="absolute inset-x-4 bottom-4 rounded-xl border border-border bg-background/95 p-5 backdrop-blur lg:inset-auto lg:right-4 lg:top-4 lg:w-80">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="font-mono text-sm font-medium">{selected.plate_number}</p>
              <p className="mt-0.5 truncate text-xs text-muted-foreground">
                {selected.make_model ?? selected.v_type}
              </p>
            </div>
            <button
              type="button"
              onClick={() => setSelected(null)}
              className="shrink-0 rounded-lg p-1 text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground"
              aria-label="Close"
            >
              <X className="size-4" />
            </button>
          </div>

          <div className="mt-3 flex items-center gap-2">
            <span
              className={cn(
                "size-2 rounded-full",
                STATUS_STYLE[selected.status]?.dot ?? "bg-zinc-600",
              )}
            />
            <span className="text-xs">
              {STATUS_STYLE[selected.status]?.label[locale] ?? selected.status}
            </span>
          </div>

          <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 border-t border-border pt-4 text-xs">
            <div>
              <dt className="text-[10px] uppercase tracking-wider text-muted-foreground">
                <Truck className="mr-1 inline size-3" />
                {locale === "uz" ? "Sig'im" : locale === "ru" ? "Грузоп." : "Capacity"}
              </dt>
              <dd className="num mt-0.5">{formatWeight(selected.capacity_kg)}</dd>
            </div>
            <div>
              <dt className="text-[10px] uppercase tracking-wider text-muted-foreground">
                {locale === "uz" ? "Hajm" : locale === "ru" ? "Объём" : "Volume"}
              </dt>
              <dd className="num mt-0.5">{selected.volume_m3} m³</dd>
            </div>
            <div className="col-span-2">
              <dt className="text-[10px] uppercase tracking-wider text-muted-foreground">
                {locale === "uz" ? "Tashuvchi" : locale === "ru" ? "Перевозчик" : "Carrier"}
              </dt>
              <dd className="mt-0.5 flex items-center gap-1.5">
                <span className="truncate">
                  {selected.carrier.company ?? selected.carrier.name}
                </span>
                <Star className="size-3 shrink-0 fill-warn text-warn" />
                <span className="num text-muted-foreground">
                  {selected.carrier.rating.toFixed(2)}
                </span>
              </dd>
            </div>
          </dl>

          {selected.current_trip && (
            <div className="mt-4 rounded-lg border border-sky-400/30 bg-sky-400/[0.07] px-3 py-2.5">
              <p className="font-mono text-[9px] uppercase tracking-[0.18em] text-sky-400">
                {selected.current_trip.status}
              </p>
              <p className="mt-1 text-xs">
                {selected.current_trip.from} → {selected.current_trip.to}
              </p>
            </div>
          )}

          {selected.home_base && selected.location && (
            <p className="mt-3 text-[10px] text-muted-foreground">
              {locale === "uz" ? "Bazadan" : locale === "ru" ? "От базы" : "From base"}{" "}
              <span className="num">
                {formatKm(
                  roadKm(
                    [selected.location.lat, selected.location.lng],
                    [selected.home_base.lat, selected.home_base.lng],
                  ),
                )}
              </span>
            </p>
          )}

          {selected.location_updated_at && (
            <p className="mt-1 font-mono text-[10px] text-muted-foreground">
              {formatDateTime(selected.location_updated_at)}
            </p>
          )}
        </aside>
      )}
    </div>
  );
}
