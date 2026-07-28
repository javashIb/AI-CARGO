"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowRight,
  CalendarClock,
  Package,
  Sparkles,
  Thermometer,
  TriangleAlert,
  Truck,
} from "lucide-react";

import { StatusPill } from "@/components/ui/status-pill";
import { formatDateTime, formatKm, formatUZS, formatWeight } from "@/lib/format";
import { primaryRole } from "@/lib/roles";
import { useAuth, useLocale } from "@/lib/store";
import type { LoadItem, VehicleItem } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

/**
 * A load, seen from the outside.
 *
 * This is the carrier's side of the marketplace: what the job is, what it pays,
 * and a way to offer one of their trucks for it. The shipper's view of their own
 * load is /matches/[loadId], which runs the engine instead — a cargo owner picks
 * a truck, a driver picks a job, and those are not the same screen.
 */
export default function LoadDetailPage({
  params,
}: {
  params: { loadId: string };
}) {
  const { loadId } = params;
  const locale = useLocale();
  const api = useApi();
  const router = useRouter();
  const user = useAuth((state) => state.user);
  const role = user ? primaryRole(user.roles) : "SHIPPER";
  const isCarrier = role === "CARRIER";

  const [vehicleId, setVehicleId] = useState<string>("");
  const [amount, setAmount] = useState<string>("");

  const { data: load, isLoading } = useQuery({
    queryKey: ["load", loadId],
    queryFn: () => api.get<LoadItem>(`/loads/${loadId}`),
  });

  // Only the trucks that could actually do this job are offered.
  const { data: fleet } = useQuery({
    queryKey: ["my-vehicles", user?.id],
    queryFn: () =>
      api.get<{ items: VehicleItem[] }>("/vehicles", {
        query: { mine: true, limit: 200 },
      }),
    enabled: isCarrier,
  });

  const eligible = load
    ? (fleet?.items ?? []).filter(
        (vehicle) =>
          vehicle.capacity_kg >= load.weight_kg &&
          vehicle.volume_m3 >= load.volume_m3 &&
          (load.allowed_v_types.length === 0 ||
            load.allowed_v_types.includes(vehicle.v_type)) &&
          ["AVAILABLE", "RETURNING_EMPTY"].includes(vehicle.status),
      )
    : [];

  const bid = useMutation({
    mutationFn: () =>
      api.post<{ id: string }>("/bids", {
        load_id: loadId,
        vehicle_id: vehicleId || eligible[0]?.id,
        amount_uzs: Number(amount) || load?.budget_max_uzs,
      }),
    // Deliberately no redirect. An offer is not a trip — it is pending until
    // the shipper accepts, and sending the driver to an unchanged trips list
    // reads as if nothing happened.
  });

  if (isLoading || !load) {
    return (
      <div className="px-4 py-6 lg:px-8 lg:py-8">
        <div className="skeleton h-8 w-72" />
        <div className="skeleton mt-6 h-64 rounded-xl" />
      </div>
    );
  }

  const suggested = load.budget_max_uzs;

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <Link
        href="/loads"
        className="inline-flex items-center gap-1.5 text-xs text-muted-foreground transition-colors hover:text-foreground"
      >
        <ArrowLeft className="size-3.5" />
        {isCarrier
          ? { uz: "Ish topish", ru: "Найти работу", en: "Find work" }[locale]
          : { uz: "Mening yuklarim", ru: "Мои грузы", en: "My loads" }[locale]}
      </Link>

      <header className="mt-4 flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="truncate text-2xl font-semibold tracking-tight">
              {load.title}
            </h1>
            <StatusPill status={load.status} />
          </div>
          <p className="mt-1.5 flex flex-wrap items-center gap-x-2 text-sm text-muted-foreground">
            <span>{load.pickup_city}</span>
            <ArrowRight className="size-3.5" />
            <span>{load.dropoff_city}</span>
            <span className="text-zinc-700">·</span>
            <span className="num">{formatKm(load.route_km)}</span>
            {load.shipper_name && (
              <>
                <span className="text-zinc-700">·</span>
                <span>{load.shipper_name}</span>
              </>
            )}
          </p>
        </div>

        {/* The owner gets the engine; everyone else gets the job. */}
        {!isCarrier && (
          <Link
            href={`/matches/${load.id}`}
            className="inline-flex shrink-0 items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground"
          >
            <Sparkles className="size-4" />
            {{ uz: "AI mosliklarini topish", ru: "Найти AI-подборы", en: "Find AI matches" }[locale]}
          </Link>
        )}
      </header>

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        {/* what the job is ------------------------------------------------- */}
        <div className="space-y-4">
          <section className="rounded-xl border border-border bg-card/40 p-5">
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
              {{ uz: "Yuk haqida", ru: "О грузе", en: "The cargo" }[locale]}
            </p>
            <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-4 text-sm sm:grid-cols-3">
              <Detail
                icon={<Package className="size-3" />}
                label={{ uz: "Turi", ru: "Тип", en: "Type" }[locale]}
                value={load.c_type}
              />
              <Detail
                label={{ uz: "Og'irlik", ru: "Вес", en: "Weight" }[locale]}
                value={formatWeight(load.weight_kg)}
              />
              <Detail
                label={{ uz: "Hajm", ru: "Объём", en: "Volume" }[locale]}
                value={`${load.volume_m3} m³`}
              />
              <Detail
                icon={<CalendarClock className="size-3" />}
                label={{ uz: "Olish", ru: "Загрузка", en: "Pickup" }[locale]}
                value={formatDateTime(load.pickup_from)}
              />
              <Detail
                label={{ uz: "Olish oxiri", ru: "Загрузка до", en: "Pickup until" }[locale]}
                value={formatDateTime(load.pickup_until)}
              />
              <Detail
                label={{ uz: "Yetkazish", ru: "Доставить к", en: "Deliver by" }[locale]}
                value={formatDateTime(load.deliver_by)}
              />
            </dl>

            {(load.requires_adr || load.temp_min_c !== null) && (
              <div className="mt-4 flex flex-wrap gap-2 border-t border-border pt-4">
                {load.requires_adr && (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-warn/40 bg-warn/10 px-2.5 py-1 text-[10px] text-warn">
                    <TriangleAlert className="size-3" />
                    ADR {load.adr_class}
                  </span>
                )}
                {load.temp_min_c !== null && (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-400/40 bg-sky-400/10 px-2.5 py-1 text-[10px] text-sky-400">
                    <Thermometer className="size-3" />
                    {load.temp_min_c}…{load.temp_max_c} °C
                  </span>
                )}
              </div>
            )}
          </section>

          <section className="rounded-xl border border-border bg-card/40 p-5">
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
              {{ uz: "Manzillar", ru: "Адреса", en: "Addresses" }[locale]}
            </p>
            <div className="mt-4 space-y-3 text-sm">
              <div className="flex gap-3">
                <span className="mt-1.5 size-2 shrink-0 rounded-full bg-sky-400" />
                <div>
                  <p className="text-xs text-muted-foreground">{load.pickup_city}</p>
                  <p>{load.pickup_address}</p>
                </div>
              </div>
              <div className="flex gap-3">
                <span className="mt-1.5 size-2 shrink-0 rounded-full bg-primary" />
                <div>
                  <p className="text-xs text-muted-foreground">{load.dropoff_city}</p>
                  <p>{load.dropoff_address}</p>
                </div>
              </div>
            </div>
          </section>
        </div>

        {/* take the job ---------------------------------------------------- */}
        <aside className="space-y-4 lg:sticky lg:top-6 lg:self-start">
          <div className="rounded-xl border border-border bg-card/40 p-5">
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
              {{ uz: "To'lov", ru: "Оплата", en: "Payment" }[locale]}
            </p>
            <p className="num mt-3 text-3xl font-semibold tracking-tight text-primary">
              {formatUZS(load.budget_max_uzs)}
            </p>
            <p className="num mt-1 text-xs text-muted-foreground">
              {{ uz: "eng kam", ru: "минимум", en: "from" }[locale]}{" "}
              {formatUZS(load.budget_min_uzs)}
            </p>
          </div>

          {isCarrier && load.status === "OPEN" && (
            <div className="rounded-xl border border-border bg-card/40 p-5">
              <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
                {{ uz: "Ishni olish", ru: "Взять работу", en: "Take this job" }[locale]}
              </p>

              {bid.isSuccess ? (
                <div className="mt-3">
                  <p className="text-sm font-medium text-primary">
                    {{
                      uz: "Taklif yuborildi",
                      ru: "Предложение отправлено",
                      en: "Offer sent",
                    }[locale]}
                  </p>
                  <p className="mt-1.5 text-xs text-muted-foreground">
                    {{
                      uz: "Yuk egasi qabul qilgach, reys 'Mening reyslarim' bo'limida paydo bo'ladi.",
                      ru: "Как только грузовладелец примет, рейс появится в «Мои рейсы».",
                      en: "Once the shipper accepts, the job appears under My jobs.",
                    }[locale]}
                  </p>
                  <button
                    type="button"
                    onClick={() => router.push("/loads")}
                    className="mt-4 w-full rounded-lg border border-border px-4 py-2.5 text-xs font-medium transition-colors hover:bg-secondary"
                  >
                    {{ uz: "Boshqa ish topish", ru: "Найти другую работу", en: "Find more work" }[locale]}
                  </button>
                </div>
              ) : eligible.length === 0 ? (
                <p className="mt-3 text-xs text-muted-foreground">
                  {{
                    uz: "Bu yuk uchun mos bo'sh mashinangiz yo'q (sig'im, tur yoki holat mos emas).",
                    ru: "Нет подходящей свободной машины (грузоподъёмность, тип или статус).",
                    en: "None of your available trucks fit this load (capacity, type or status).",
                  }[locale]}
                </p>
              ) : (
                <div className="mt-3 space-y-3">
                  <div>
                    <label className="text-[11px] text-muted-foreground">
                      {{ uz: "Mashina", ru: "Машина", en: "Truck" }[locale]}
                    </label>
                    <select
                      value={vehicleId || eligible[0]?.id}
                      onChange={(event) => setVehicleId(event.target.value)}
                      className="mt-1 w-full rounded-lg border border-input bg-card px-3 py-2.5 text-sm outline-none focus:border-primary"
                    >
                      {eligible.map((vehicle) => (
                        <option key={vehicle.id} value={vehicle.id}>
                          {vehicle.plate_number} · {vehicle.v_type} ·{" "}
                          {formatWeight(vehicle.capacity_kg)}
                          {vehicle.status === "RETURNING_EMPTY" ? " · bo'sh qaytmoqda" : ""}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="text-[11px] text-muted-foreground">
                      {{ uz: "Narx taklifi", ru: "Ваша цена", en: "Your price" }[locale]}
                    </label>
                    <input
                      type="number"
                      step="50000"
                      value={amount}
                      onChange={(event) => setAmount(event.target.value)}
                      placeholder={String(suggested)}
                      className="num mt-1 w-full rounded-lg border border-input bg-card px-3 py-2.5 text-sm outline-none focus:border-primary"
                    />
                  </div>

                  <button
                    type="button"
                    onClick={() => bid.mutate()}
                    disabled={bid.isPending}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-primary px-4 py-3 text-sm font-medium text-primary-foreground transition-opacity disabled:opacity-50"
                  >
                    <Truck className="size-4" />
                    {bid.isPending
                      ? "…"
                      : { uz: "Taklif yuborish", ru: "Отправить предложение", en: "Send offer" }[locale]}
                  </button>

                  {bid.isError && (
                    <p role="alert" className="text-[11px] text-destructive">
                      {bid.error instanceof Error ? bid.error.message : "Error"}
                    </p>
                  )}
                </div>
              )}
            </div>
          )}

          {isCarrier && load.status !== "OPEN" && (
            <p
              className={cn(
                "rounded-xl border border-border bg-card/40 px-4 py-3 text-xs text-muted-foreground",
              )}
            >
              {{
                uz: "Bu yuk allaqachon band qilingan.",
                ru: "Этот груз уже занят.",
                en: "This load has already been taken.",
              }[locale]}
            </p>
          )}
        </aside>
      </div>
    </div>
  );
}

function Detail({
  icon,
  label,
  value,
}: {
  icon?: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <div>
      <dt className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-muted-foreground">
        {icon}
        {label}
      </dt>
      <dd className="num mt-1 font-medium">{value}</dd>
    </div>
  );
}
