"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Plus, Radar, Search, Truck } from "lucide-react";

import { StatusPill } from "@/components/ui/status-pill";
import { formatKm, formatUZS, formatUZSCompact } from "@/lib/format";
import { ROLE_LABEL, primaryRole, tripScopeFor } from "@/lib/roles";
import { useAuth, useLocale } from "@/lib/store";
import type { TripItem } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

interface MeSummary {
  roles: string[];
  carrier?: {
    active_jobs: number;
    completed_jobs: number;
    earned_uzs: number;
    earned_30d_uzs: number;
    empty_km_saved: number;
    km_driven: number;
    vehicles: number;
    returning_empty_now: number;
    empty_km_on_the_road_now: number;
  };
  shipper?: {
    open_loads: number;
    matched_loads: number;
    in_transit: number;
    delivered: number;
    matches_waiting: number;
    spent_uzs: number;
    empty_km_saved: number;
    co2_saved_kg: number;
  };
  buyer?: { open_requests: number; reserved_requests: number };
}

export default function DashboardPage() {
  const locale = useLocale();
  const api = useApi();
  const user = useAuth((state) => state.user);
  const role = user ? primaryRole(user.roles) : "SHIPPER";

  const { data: summary } = useQuery({
    queryKey: ["me", "summary", user?.id],
    queryFn: () => api.get<MeSummary>("/me/summary"),
    enabled: Boolean(user),
  });

  const { data: trips } = useQuery({
    queryKey: ["trips", tripScopeFor(role), user?.id],
    queryFn: () =>
      api.get<{ items: TripItem[]; active_count: number }>("/trips", {
        query: { scope: tripScopeFor(role), limit: 5 },
      }),
    enabled: Boolean(user),
  });

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <header>
        <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-primary">
          {ROLE_LABEL[role][locale]}
        </p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight">
          {user?.full_name}
        </h1>
        {user?.company_name && (
          <p className="mt-0.5 text-sm text-muted-foreground">{user.company_name}</p>
        )}
      </header>

      {role === "CARRIER" && (
        <CarrierView summary={summary} trips={trips?.items ?? []} locale={locale} />
      )}
      {role === "SHIPPER" && (
        <ShipperView summary={summary} trips={trips?.items ?? []} locale={locale} />
      )}
      {(role === "BUYER" || role === "SELLER" || role === "ADMIN") && (
        <BuyerView summary={summary} trips={trips?.items ?? []} locale={locale} />
      )}
    </div>
  );
}

/* -------------------------------------------------------------------------- */
/* carrier — a driver wants work, earnings, and their own wasted kilometres    */
/* -------------------------------------------------------------------------- */

function CarrierView({
  summary,
  trips,
  locale,
}: {
  summary: MeSummary | undefined;
  trips: TripItem[];
  locale: ReturnType<typeof useLocale>;
}) {
  const c = summary?.carrier;

  return (
    <>
      <section className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Kpi
          label={{ uz: "Faol reyslar", ru: "Активные рейсы", en: "Active jobs" }[locale]}
          value={c ? String(c.active_jobs) : undefined}
          accent
        />
        <Kpi
          label={{ uz: "30 kunlik daromad", ru: "Доход за 30 дней", en: "Earned, 30 days" }[locale]}
          value={c ? formatUZSCompact(c.earned_30d_uzs) : undefined}
        />
        <Kpi
          label={{ uz: "Bajarilgan reyslar", ru: "Выполнено рейсов", en: "Jobs completed" }[locale]}
          value={c ? String(c.completed_jobs) : undefined}
        />
        <Kpi
          label={{ uz: "Hozir bo'sh ketmoqda", ru: "Сейчас порожняком", en: "Running empty now" }[locale]}
          value={c ? formatKm(c.empty_km_on_the_road_now) : undefined}
          warn
        />
      </section>

      {c && c.returning_empty_now > 0 && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-warn/30 bg-warn/[0.07] px-5 py-4">
          <div>
            <p className="text-sm font-medium text-warn">
              {{
                uz: `${c.returning_empty_now} ta mashinangiz bo'sh qaytmoqda`,
                ru: `${c.returning_empty_now} ваших машин возвращаются пустыми`,
                en: `${c.returning_empty_now} of your trucks are running empty`,
              }[locale]}
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              {{
                uz: "Qaytish yo'lida yuk toping — bo'sh kilometr pulga aylanadi.",
                ru: "Найдите груз на обратный путь — порожние километры станут деньгами.",
                en: "Find a load on the way back — empty kilometres become income.",
              }[locale]}
            </p>
          </div>
          <Link
            href="/loads"
            className="inline-flex shrink-0 items-center gap-2 rounded-full bg-warn px-4 py-2 text-xs font-medium text-background"
          >
            <Search className="size-3.5" />
            {{ uz: "Ish topish", ru: "Найти работу", en: "Find work" }[locale]}
          </Link>
        </div>
      )}

      <TripSection
        trips={trips}
        locale={locale}
        title={{ uz: "Mening reyslarim", ru: "Мои рейсы", en: "My jobs" }[locale]}
        emptyText={{
          uz: "Hali reys yo'q — ish topishdan boshlang",
          ru: "Пока нет рейсов — начните с поиска работы",
          en: "No jobs yet — start by finding work",
        }[locale]}
        showEarnings
      />

      {c && (
        <p className="mt-6 text-xs text-muted-foreground">
          {{
            uz: `Jami ${formatKm(c.km_driven)} bosib o'tilgan · YUKAI orqali ${formatKm(c.empty_km_saved)} bo'sh yo'l tejalgan`,
            ru: `Всего пройдено ${formatKm(c.km_driven)} · через YUKAI сэкономлено ${formatKm(c.empty_km_saved)} порожнего пробега`,
            en: `${formatKm(c.km_driven)} driven in total · ${formatKm(c.empty_km_saved)} of empty running eliminated via YUKAI`,
          }[locale]}
        </p>
      )}
    </>
  );
}

/* -------------------------------------------------------------------------- */
/* shipper — a cargo owner wants to know where their freight is                */
/* -------------------------------------------------------------------------- */

function ShipperView({
  summary,
  trips,
  locale,
}: {
  summary: MeSummary | undefined;
  trips: TripItem[];
  locale: ReturnType<typeof useLocale>;
}) {
  const s = summary?.shipper;

  return (
    <>
      <section className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Kpi
          label={{ uz: "Yo'lda", ru: "В пути", en: "In transit" }[locale]}
          value={s ? String(s.in_transit) : undefined}
          accent
        />
        <Kpi
          label={{ uz: "Ochiq yuklar", ru: "Открытые грузы", en: "Open loads" }[locale]}
          value={s ? String(s.open_loads) : undefined}
        />
        <Kpi
          label={{ uz: "Kutayotgan mosliklar", ru: "Ожидают решения", en: "Matches waiting" }[locale]}
          value={s ? String(s.matches_waiting) : undefined}
        />
        <Kpi
          label={{ uz: "Tejalgan bo'sh km", ru: "Сэкономлено порожних км", en: "Empty km saved" }[locale]}
          value={s ? formatKm(s.empty_km_saved) : undefined}
        />
      </section>

      <div className="mt-4 flex flex-wrap gap-2">
        <Link
          href="/loads/new"
          className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:scale-[1.02]"
        >
          <Plus className="size-4" />
          {{ uz: "Yuk joylashtirish", ru: "Разместить груз", en: "Post a load" }[locale]}
        </Link>
        <Link
          href="/trips"
          className="inline-flex items-center gap-2 rounded-full border border-border px-5 py-2.5 text-sm font-medium transition-colors hover:bg-secondary"
        >
          <Radar className="size-4" />
          {{ uz: "Yuklarni kuzatish", ru: "Отслеживать грузы", en: "Track shipments" }[locale]}
        </Link>
      </div>

      <TripSection
        trips={trips}
        locale={locale}
        title={{ uz: "Yuklarim yo'lda", ru: "Мои грузы в пути", en: "My shipments" }[locale]}
        emptyText={{
          uz: "Hali yo'lda yuk yo'q — yuk joylashtiring",
          ru: "Пока нет грузов в пути — разместите груз",
          en: "Nothing in transit yet — post a load",
        }[locale]}
      />
    </>
  );
}

function BuyerView({
  summary,
  trips,
  locale,
}: {
  summary: MeSummary | undefined;
  trips: TripItem[];
  locale: ReturnType<typeof useLocale>;
}) {
  const b = summary?.buyer;

  return (
    <>
      <section className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <Kpi
          label={{ uz: "Ochiq so'rovlar", ru: "Открытые запросы", en: "Open requests" }[locale]}
          value={b ? String(b.open_requests) : undefined}
          accent
        />
        <Kpi
          label={{ uz: "Band qilingan", ru: "Зарезервировано", en: "Reserved" }[locale]}
          value={b ? String(b.reserved_requests) : undefined}
        />
        <Kpi
          label={{ uz: "Yo'lda", ru: "В пути", en: "In transit" }[locale]}
          value={String(trips.filter((t) => t.status === "IN_TRANSIT").length)}
        />
      </section>

      <div className="mt-4">
        <Link
          href="/trade"
          className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground"
        >
          {{ uz: "Savdo maydoni", ru: "Торговая площадка", en: "Trade marketplace" }[locale]}
          <ArrowRight className="size-4" />
        </Link>
      </div>

      <TripSection
        trips={trips}
        locale={locale}
        title={{ uz: "Yetkazib berishlar", ru: "Доставки", en: "Deliveries" }[locale]}
        emptyText={{
          uz: "Hali yetkazib berish yo'q",
          ru: "Пока нет доставок",
          en: "No deliveries yet",
        }[locale]}
      />
    </>
  );
}

/* -------------------------------------------------------------------------- */

function TripSection({
  trips,
  locale,
  title,
  emptyText,
  showEarnings = false,
}: {
  trips: TripItem[];
  locale: ReturnType<typeof useLocale>;
  title: string;
  emptyText: string;
  showEarnings?: boolean;
}) {
  return (
    <section className="mt-10">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-medium">{title}</h2>
        <Link
          href="/trips"
          className="inline-flex items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-foreground"
        >
          {{ uz: "Barchasi", ru: "Все", en: "All" }[locale]}
          <ArrowRight className="size-3" />
        </Link>
      </div>

      <div className="mt-3 space-y-2">
        {trips.length === 0 ? (
          <div className="rounded-xl border border-dashed border-border px-6 py-10 text-center">
            <Truck className="mx-auto size-5 text-muted-foreground" />
            <p className="mt-3 text-sm text-muted-foreground">{emptyText}</p>
          </div>
        ) : (
          trips.map((trip) => (
            <Link
              key={trip.id}
              href={`/trips/${trip.id}`}
              className="flex flex-wrap items-center gap-x-5 gap-y-2 rounded-xl border border-border bg-card/40 px-4 py-3 transition-colors hover:border-zinc-700 hover:bg-card/70"
            >
              <StatusPill status={trip.status} />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm">{trip.load.title}</p>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  {trip.load.pickup_city} → {trip.load.dropoff_city} ·{" "}
                  <span className="num">{formatKm(trip.load.route_km)}</span>
                </p>
              </div>
              <span className="num shrink-0 font-mono text-[11px] text-muted-foreground">
                {trip.vehicle.plate_number}
              </span>
              {showEarnings && (
                <span className="num shrink-0 text-sm font-medium text-primary">
                  {formatUZS(trip.agreed_price_uzs)}
                </span>
              )}
            </Link>
          ))
        )}
      </div>
    </section>
  );
}

function Kpi({
  label,
  value,
  accent = false,
  warn = false,
}: {
  label: string;
  value: string | undefined;
  accent?: boolean;
  warn?: boolean;
}) {
  return (
    <div className="rounded-xl border border-border bg-card/40 p-5">
      <p className="font-mono text-[10px] uppercase leading-tight tracking-[0.18em] text-muted-foreground">
        {label}
      </p>
      <p
        className={cn(
          "mt-3 text-2xl font-semibold tracking-tight",
          accent ? "text-primary" : warn ? "text-warn" : "text-foreground",
        )}
      >
        {value === undefined ? (
          <span className="skeleton inline-block h-7 w-20 align-middle" />
        ) : (
          <span className="num">{value}</span>
        )}
      </p>
    </div>
  );
}
