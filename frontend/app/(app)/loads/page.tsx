"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Plus, Search, Sparkles } from "lucide-react";

import { StatusPill } from "@/components/ui/status-pill";
import { formatKm, formatUZS, formatWeight } from "@/lib/format";
import { CITIES } from "@/lib/geo-uz";
import { primaryRole } from "@/lib/roles";
import { useAuth, useLocale } from "@/lib/store";
import type { LoadListResponse } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

const CITY_NAMES = Object.keys(CITIES);

/**
 * One route, two jobs.
 *
 * A shipper opens this as "my loads" — everything they have posted, at every
 * status, with the count of AI matches waiting on a decision. A carrier opens
 * the same route as "find work" — every *open* load on the board, with the
 * money shown prominently, because that is what they are choosing between.
 *
 * They also lead somewhere different: the shipper into the AI match results for
 * their own load, the carrier into a load detail where they can take the job.
 */
export default function LoadsPage() {
  const locale = useLocale();
  const api = useApi();
  const user = useAuth((state) => state.user);
  const role = user ? primaryRole(user.roles) : "SHIPPER";
  const isCarrier = role === "CARRIER";

  const [status, setStatus] = useState<string>(isCarrier ? "OPEN" : "ALL");
  const [city, setCity] = useState<string>("");

  const { data, isLoading } = useQuery({
    queryKey: ["loads", role, status, city, user?.id],
    queryFn: () =>
      api.get<LoadListResponse>("/loads", {
        query: {
          // The whole point: a shipper sees only their own.
          mine: !isCarrier,
          status: isCarrier ? "OPEN" : status === "ALL" ? undefined : status,
          city: city || undefined,
          limit: 60,
        },
      }),
    enabled: Boolean(user),
  });

  const loads = data?.items ?? [];

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            {isCarrier
              ? { uz: "Ish topish", ru: "Найти работу", en: "Find work" }[locale]
              : { uz: "Mening yuklarim", ru: "Мои грузы", en: "My loads" }[locale]}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {isLoading ? (
              <span className="skeleton inline-block h-4 w-40" />
            ) : isCarrier ? (
              {
                uz: `${loads.length} ta ochiq yuk — o'zingizga mos yo'nalishni tanlang`,
                ru: `${loads.length} открытых грузов — выберите подходящее направление`,
                en: `${loads.length} open loads — pick a lane that suits your truck`,
              }[locale]
            ) : (
              {
                uz: `Siz joylashtirgan ${loads.length} ta yuk`,
                ru: `${loads.length} грузов, размещённых вами`,
                en: `${loads.length} loads you posted`,
              }[locale]
            )}
          </p>
        </div>

        {/* Only a cargo owner posts loads. */}
        {!isCarrier && (
          <Link
            href="/loads/new"
            className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:scale-[1.02]"
          >
            <Plus className="size-4" />
            {{ uz: "Yuk joylashtirish", ru: "Разместить груз", en: "Post a load" }[locale]}
          </Link>
        )}
      </header>

      {/* filters ---------------------------------------------------------- */}
      <div className="mt-5 flex flex-wrap items-center gap-2">
        {!isCarrier && (
          <div className="inline-flex rounded-full border border-border p-0.5">
            {["ALL", "OPEN", "MATCHED", "IN_TRANSIT", "DELIVERED"].map((option) => (
              <button
                key={option}
                type="button"
                onClick={() => setStatus(option)}
                className={cn(
                  "rounded-full px-3 py-1.5 text-[11px] font-medium transition-colors",
                  status === option
                    ? "bg-foreground text-background"
                    : "text-muted-foreground hover:text-foreground",
                )}
              >
                {option === "ALL"
                  ? { uz: "Barchasi", ru: "Все", en: "All" }[locale]
                  : option.replace(/_/g, " ")}
              </button>
            ))}
          </div>
        )}

        <select
          value={city}
          onChange={(event) => setCity(event.target.value)}
          className="rounded-full border border-border bg-card px-3 py-1.5 text-[11px] text-muted-foreground outline-none"
        >
          <option value="">
            {{ uz: "Barcha shaharlar", ru: "Все города", en: "All cities" }[locale]}
          </option>
          {CITY_NAMES.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
      </div>

      {/* list ------------------------------------------------------------- */}
      <div className="mt-5 space-y-2">
        {isLoading &&
          Array.from({ length: 6 }).map((_, index) => (
            <div key={index} className="skeleton h-20 rounded-xl" />
          ))}

        {!isLoading && loads.length === 0 && (
          <div className="rounded-xl border border-dashed border-border px-6 py-16 text-center">
            <Search className="mx-auto size-5 text-muted-foreground" />
            <p className="mt-3 text-sm text-muted-foreground">
              {isCarrier
                ? {
                    uz: "Bu filtrga mos ochiq yuk topilmadi",
                    ru: "По этому фильтру открытых грузов нет",
                    en: "No open loads match this filter",
                  }[locale]
                : {
                    uz: "Siz hali yuk joylashtirmadingiz",
                    ru: "Вы ещё не размещали грузы",
                    en: "You haven't posted any loads yet",
                  }[locale]}
            </p>
            {!isCarrier && (
              <Link
                href="/loads/new"
                className="mt-4 inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2 text-xs font-medium text-primary-foreground"
              >
                <Plus className="size-3.5" />
                {{ uz: "Yuk joylashtirish", ru: "Разместить груз", en: "Post a load" }[locale]}
              </Link>
            )}
          </div>
        )}

        {loads.map((load) => (
          <Link
            key={load.id}
            // A carrier goes to the load itself to take the job; a shipper goes
            // to the AI matches for the load they own.
            href={isCarrier ? `/loads/${load.id}` : `/matches/${load.id}`}
            className="flex flex-wrap items-center gap-x-6 gap-y-3 rounded-xl border border-border bg-card/40 px-4 py-3.5 transition-colors hover:border-zinc-700 hover:bg-card/70"
          >
            <StatusPill status={load.status} />

            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium">{load.title}</p>
              <p className="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-muted-foreground">
                <span>{load.pickup_city}</span>
                <ArrowRight className="size-3" />
                <span>{load.dropoff_city}</span>
                <span className="text-zinc-700">·</span>
                <span className="num">{formatKm(load.route_km)}</span>
                <span className="text-zinc-700">·</span>
                <span className="num">{formatWeight(load.weight_kg)}</span>
              </p>
            </div>

            {isCarrier ? (
              <div className="shrink-0 text-right">
                <p className="num text-sm font-medium text-primary">
                  {formatUZS(load.budget_max_uzs)}
                </p>
                <p className="text-[10px] text-muted-foreground">
                  {{ uz: "gacha", ru: "до", en: "up to" }[locale]}
                </p>
              </div>
            ) : (
              <>
                <span className="num shrink-0 text-xs text-muted-foreground">
                  {formatUZS(load.budget_max_uzs)}
                </span>
                <span
                  className={cn(
                    "inline-flex shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px]",
                    load.match_count > 0
                      ? "border-primary/40 bg-primary/10 text-primary"
                      : "border-border text-muted-foreground",
                  )}
                >
                  <Sparkles className="size-3" />
                  <span className="num">{load.match_count}</span>
                </span>
              </>
            )}
          </Link>
        ))}
      </div>
    </div>
  );
}
