"use client";

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { Sparkles } from "lucide-react";

import { AnimatedNumber } from "@/components/ui/animated-number";
import { formatKm, formatUZSCompact } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useLocale } from "@/lib/store";
import type { FleetAssignmentResponse } from "@/lib/types";
import { useApi } from "@/lib/use-api";

interface ImpactResponse {
  totals: {
    empty_km_saved: number;
    co2_saved_kg: number;
    uzs_returned_to_carriers: number;
    ton_km: number;
    total_km_moved: number;
    delivered_trips: number;
    avg_match_seconds: number;
    match_acceptance_rate: number;
    matches_total: number;
  };
  live: { trucks_returning_empty: number; empty_km_on_the_road_now: number };
  daily: { day: string; empty_km_saved: number; moved_km: number; trips: number }[];
  corridors: { from: string; to: string; trips: number; tons: number; empty_km_saved: number }[];
  fleet_status: { status: string; count: number }[];
  score_vs_acceptance: { avg_score: number; acceptance_rate: number; n: number }[];
  methodology: {
    co2_kg_per_litre_diesel: number;
    road_factor: number;
    empty_km_formula: string;
    data_basis: string;
  };
}

const STATUS_COLORS: Record<string, string> = {
  AVAILABLE: "#34d399",
  EN_ROUTE: "#38bdf8",
  RETURNING_EMPTY: "#fbbf24",
  MAINTENANCE: "#a78bfa",
  OFFLINE: "#52525b",
};

const AXIS = { stroke: "#52525b", fontSize: 10 };
const GRID = "#27272a";

export default function ImpactPage() {
  const locale = useLocale();
  const api = useApi();
  const [optimizer, setOptimizer] = useState<FleetAssignmentResponse | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["impact"],
    queryFn: () => api.get<ImpactResponse>("/analytics/impact"),
  });

  const runOptimizer = useMutation({
    mutationFn: () =>
      api.post<FleetAssignmentResponse>("/analytics/optimizer?limit=40"),
    onSuccess: setOptimizer,
  });

  const totals = data?.totals;

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">{t(locale, "impact.title")}</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          {locale === "uz"
            ? "Har bir raqam bazadagi so'rovdan olinadi"
            : locale === "ru"
              ? "Каждая цифра — результат запроса к базе"
              : "Every figure is a live query result"}
        </p>
      </header>

      {/* hero row -------------------------------------------------------- */}
      <section className="mt-7 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <Hero
          label={t(locale, "stats.emptyKmSaved")}
          value={totals?.empty_km_saved}
          suffix=" km"
          loading={isLoading}
          accent
        />
        <Hero
          label={t(locale, "stats.co2Saved")}
          value={totals?.co2_saved_kg}
          suffix=" kg"
          loading={isLoading}
        />
        <Hero
          label={
            locale === "uz"
              ? "Haydovchilarga qaytdi"
              : locale === "ru"
                ? "Возвращено водителям"
                : "Returned to carriers"
          }
          value={totals?.uzs_returned_to_carriers}
          render={(v) => formatUZSCompact(v)}
          loading={isLoading}
        />
        <Hero
          label={locale === "uz" ? "Tonna-km" : locale === "ru" ? "Тонно-км" : "Ton-km"}
          value={totals?.ton_km}
          loading={isLoading}
        />
        <Hero
          label={
            locale === "uz"
              ? "Moslikkacha o'rtacha"
              : locale === "ru"
                ? "Среднее до подбора"
                : "Avg time to match"
          }
          value={totals?.avg_match_seconds}
          suffix=" s"
          decimals={1}
          loading={isLoading}
        />
        <Hero
          label={
            locale === "uz"
              ? "Qabul qilish darajasi"
              : locale === "ru"
                ? "Уровень принятия"
                : "Acceptance rate"
          }
          value={totals ? totals.match_acceptance_rate * 100 : undefined}
          suffix=" %"
          decimals={1}
          loading={isLoading}
        />
      </section>

      {/* fleet optimizer -------------------------------------------------- */}
      <section className="mt-8 rounded-xl border border-border bg-card/40 p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-sm font-medium">{t(locale, "impact.optimizeFleet")}</h2>
            <p className="mt-1 max-w-lg text-xs leading-relaxed text-muted-foreground">
              {locale === "uz"
                ? "Har bir ochiq yuk butun park bilan bir vaqtda taqsimlanadi. Taqqoslash — joylashtirilgan har bir yukka to'g'ri keladigan bo'sh km."
                : locale === "ru"
                  ? "Все открытые грузы распределяются по всему парку разом. Сравнение — порожний пробег на один размещённый груз."
                  : "Every open load allocated against the whole fleet at once. Compared as deadhead per placed load."}
            </p>
          </div>
          <button
            type="button"
            onClick={() => runOptimizer.mutate()}
            disabled={runOptimizer.isPending}
            className="inline-flex shrink-0 items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:scale-[1.02] disabled:opacity-60"
          >
            <Sparkles className="size-4" />
            {runOptimizer.isPending
              ? `${t(locale, "common.loading")}…`
              : t(locale, "impact.optimizeFleet")}
          </button>
        </div>

        {optimizer && (
          <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_auto]">
            <div className="space-y-4">
              <OptimizerBar
                label={t(locale, "impact.greedy")}
                value={optimizer.avg_empty_km_greedy}
                max={Math.max(
                  optimizer.avg_empty_km_greedy,
                  optimizer.avg_empty_km_optimized,
                )}
                tone="warn"
                note={`${optimizer.greedy_assigned_count} ${
                  locale === "uz" ? "yuk joylashtirildi" : locale === "ru" ? "грузов размещено" : "loads placed"
                }`}
              />
              <OptimizerBar
                label={t(locale, "impact.optimized")}
                value={optimizer.avg_empty_km_optimized}
                max={Math.max(
                  optimizer.avg_empty_km_greedy,
                  optimizer.avg_empty_km_optimized,
                )}
                tone="match"
                note={`${optimizer.assigned_count} ${
                  locale === "uz" ? "yuk joylashtirildi" : locale === "ru" ? "грузов размещено" : "loads placed"
                }`}
              />
              <p className="font-mono text-[10px] text-muted-foreground">
                {optimizer.pairs_evaluated} pairs · {optimizer.vehicles_considered} vehicles ·
                solved in {optimizer.solve_ms} ms
              </p>
            </div>

            <div className="flex flex-col justify-center rounded-lg border border-primary/30 bg-primary/5 px-8 py-6 text-center">
              <p className="num text-5xl font-semibold tracking-tight text-primary">
                −{optimizer.improvement_pct.toFixed(1)}%
              </p>
              <p className="mt-2 text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
                {locale === "uz"
                  ? "bo'sh km / yuk"
                  : locale === "ru"
                    ? "порожних км / груз"
                    : "empty km / load"}
              </p>
              {optimizer.assigned_count > optimizer.greedy_assigned_count && (
                <p className="mt-3 text-xs text-primary">
                  +{optimizer.assigned_count - optimizer.greedy_assigned_count}{" "}
                  {locale === "uz"
                    ? "qo'shimcha yuk"
                    : locale === "ru"
                      ? "грузов сверх"
                      : "more loads moved"}
                </p>
              )}
            </div>
          </div>
        )}
      </section>

      {/* charts ----------------------------------------------------------- */}
      <section className="mt-6 grid gap-4 lg:grid-cols-2">
        <Panel
          title={
            locale === "uz"
              ? "30 kunlik tejalgan bo'sh km"
              : locale === "ru"
                ? "Сэкономленные порожние км, 30 дней"
                : "Empty km eliminated, 30 days"
          }
          loading={isLoading}
        >
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={data?.daily ?? []}>
              <defs>
                <linearGradient id="savedFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#34d399" stopOpacity={0.5} />
                  <stop offset="100%" stopColor="#34d399" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke={GRID} vertical={false} />
              <XAxis dataKey="day" tick={AXIS} tickLine={false} axisLine={false}
                     tickFormatter={(v: string) => v.slice(5)} minTickGap={28} />
              <YAxis tick={AXIS} tickLine={false} axisLine={false} width={44} />
              <Tooltip content={<ChartTooltip />} />
              <Area type="monotone" dataKey="empty_km_saved" stroke="#34d399"
                    strokeWidth={2} fill="url(#savedFill)" />
            </AreaChart>
          </ResponsiveContainer>
        </Panel>

        <Panel
          title={
            locale === "uz"
              ? "Eng band yo'nalishlar"
              : locale === "ru"
                ? "Загруженные коридоры"
                : "Busiest corridors"
          }
          loading={isLoading}
        >
          <ResponsiveContainer width="100%" height={220}>
            <BarChart
              data={(data?.corridors ?? []).map((c) => ({
                lane: `${c.from.slice(0, 4)}→${c.to.slice(0, 4)}`,
                trips: c.trips,
                saved: c.empty_km_saved,
              }))}
            >
              <CartesianGrid stroke={GRID} vertical={false} />
              <XAxis dataKey="lane" tick={AXIS} tickLine={false} axisLine={false} />
              <YAxis tick={AXIS} tickLine={false} axisLine={false} width={34} />
              <Tooltip content={<ChartTooltip />} cursor={{ fill: "#ffffff08" }} />
              <Bar dataKey="trips" fill="#38bdf8" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Panel>

        <Panel
          title={
            locale === "uz"
              ? "Park holati"
              : locale === "ru"
                ? "Состояние парка"
                : "Fleet status"
          }
          loading={isLoading}
        >
          <div className="flex items-center gap-6">
            <ResponsiveContainer width="55%" height={200}>
              <PieChart>
                <Pie
                  data={data?.fleet_status ?? []}
                  dataKey="count"
                  nameKey="status"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={2}
                  stroke="none"
                >
                  {(data?.fleet_status ?? []).map((entry) => (
                    <Cell
                      key={entry.status}
                      fill={STATUS_COLORS[entry.status] ?? "#52525b"}
                    />
                  ))}
                </Pie>
                <Tooltip content={<ChartTooltip />} />
              </PieChart>
            </ResponsiveContainer>
            <ul className="flex-1 space-y-2">
              {(data?.fleet_status ?? []).map((entry) => (
                <li key={entry.status} className="flex items-center gap-2 text-xs">
                  <span
                    className="size-2 shrink-0 rounded-full"
                    style={{ background: STATUS_COLORS[entry.status] ?? "#52525b" }}
                  />
                  <span className="flex-1 truncate text-muted-foreground">
                    {entry.status}
                  </span>
                  <span className="num font-medium">{entry.count}</span>
                </li>
              ))}
            </ul>
          </div>
        </Panel>

        <Panel
          title={
            locale === "uz"
              ? "Ball va qabul qilish darajasi"
              : locale === "ru"
                ? "Балл против принятия"
                : "Score vs acceptance"
          }
          loading={isLoading}
        >
          <ResponsiveContainer width="100%" height={220}>
            <ScatterChart margin={{ top: 8, right: 12, bottom: 4, left: 0 }}>
              <CartesianGrid stroke={GRID} />
              <XAxis type="number" dataKey="avg_score" name="score" domain={[0, 1]}
                     tick={AXIS} tickLine={false} axisLine={false} />
              <YAxis type="number" dataKey="acceptance_rate" name="acceptance"
                     domain={[0, 1]} tick={AXIS} tickLine={false} axisLine={false}
                     width={44}
                     tickFormatter={(v: number) => `${Math.round(v * 100)}%`} />
              <ZAxis type="number" dataKey="n" range={[40, 320]} />
              <Tooltip content={<ChartTooltip />} cursor={{ strokeDasharray: "3 3" }} />
              <Scatter data={data?.score_vs_acceptance ?? []} fill="#34d399" fillOpacity={0.75} />
            </ScatterChart>
          </ResponsiveContainer>
        </Panel>
      </section>

      {/* methodology ------------------------------------------------------ */}
      {data && (
        <footer className="mt-6 rounded-xl border border-border bg-card/30 p-5">
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">
            {locale === "uz" ? "Metodologiya" : locale === "ru" ? "Методология" : "Methodology"}
          </p>
          <dl className="mt-3 space-y-1.5 text-xs text-muted-foreground">
            <div>
              <dt className="inline font-medium text-foreground">Empty km — </dt>
              <dd className="inline font-mono">{data.methodology.empty_km_formula}</dd>
            </div>
            <div>
              <dt className="inline font-medium text-foreground">CO₂ — </dt>
              <dd className="inline">
                empty_km / 100 × fuel_l_per_100km ×{" "}
                {data.methodology.co2_kg_per_litre_diesel} kg/L
              </dd>
            </div>
            <div>
              <dt className="inline font-medium text-foreground">Road distance — </dt>
              <dd className="inline">
                great-circle × {data.methodology.road_factor}
              </dd>
            </div>
            <div className="pt-2 text-[11px] text-warn">{data.methodology.data_basis}</div>
          </dl>
        </footer>
      )}
    </div>
  );
}

function Hero({
  label,
  value,
  suffix,
  decimals = 0,
  loading,
  accent = false,
  render,
}: {
  label: string;
  value: number | undefined;
  suffix?: string;
  decimals?: number;
  loading: boolean;
  accent?: boolean;
  render?: (value: number) => string;
}) {
  return (
    <div className="rounded-xl border border-border bg-card/40 p-4">
      <p className="font-mono text-[9px] uppercase leading-tight tracking-[0.16em] text-muted-foreground">
        {label}
      </p>
      <p
        className={`mt-2.5 text-xl font-semibold tracking-tight ${
          accent ? "text-primary" : "text-foreground"
        }`}
      >
        {loading || value === undefined ? (
          <span className="skeleton inline-block h-6 w-20 align-middle" />
        ) : render ? (
          <span className="num">{render(value)}</span>
        ) : (
          <AnimatedNumber value={value} decimals={decimals} suffix={suffix} />
        )}
      </p>
    </div>
  );
}

function Panel({
  title,
  children,
  loading,
}: {
  title: string;
  children: React.ReactNode;
  loading: boolean;
}) {
  return (
    <div className="rounded-xl border border-border bg-card/40 p-5">
      <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
        {title}
      </p>
      <div className="mt-4">
        {loading ? <div className="skeleton h-[220px] rounded-lg" /> : children}
      </div>
    </div>
  );
}

function OptimizerBar({
  label,
  value,
  max,
  tone,
  note,
}: {
  label: string;
  value: number;
  max: number;
  tone: "warn" | "match";
  note: string;
}) {
  const width = max > 0 ? (value / max) * 100 : 0;
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3 text-xs">
        <span className="text-muted-foreground">{label}</span>
        <span className="num font-medium">{formatKm(value, 1)} / load</span>
      </div>
      <div className="mt-1.5 h-2.5 overflow-hidden rounded-full bg-white/[0.06]">
        <div
          className={`h-full rounded-full transition-[width] duration-1000 ease-out ${
            tone === "match" ? "bg-primary" : "bg-warn"
          }`}
          style={{ width: `${width}%` }}
        />
      </div>
      <p className="mt-1 text-[10px] text-muted-foreground">{note}</p>
    </div>
  );
}

interface TooltipPayloadItem {
  name?: string;
  value?: number | string;
  payload?: Record<string, unknown>;
}

function ChartTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: TooltipPayloadItem[];
  label?: string | number;
}) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-border bg-popover px-3 py-2 text-[11px] shadow-xl">
      {label !== undefined && <p className="font-medium">{String(label)}</p>}
      {payload.map((item, index) => (
        <p key={index} className="num text-muted-foreground">
          {item.name}: {typeof item.value === "number" ? item.value.toLocaleString("ru-RU") : item.value}
        </p>
      ))}
    </div>
  );
}
