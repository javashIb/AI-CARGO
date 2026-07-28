"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Plus, Sparkles } from "lucide-react";

import { formatKm, formatUZS, formatWeight } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useLocale } from "@/lib/store";
import type { LoadListResponse } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

const STATUS_STYLES: Record<string, string> = {
  OPEN: "border-primary/40 bg-primary/10 text-primary",
  MATCHED: "border-sky-400/40 bg-sky-400/10 text-sky-400",
  IN_TRANSIT: "border-warn/40 bg-warn/10 text-warn",
  DELIVERED: "border-border bg-secondary text-muted-foreground",
  CANCELLED: "border-destructive/40 bg-destructive/10 text-destructive",
};

export default function LoadsPage() {
  const locale = useLocale();
  const api = useApi();

  const { data, isLoading } = useQuery({
    queryKey: ["loads", "open"],
    queryFn: () => api.get<LoadListResponse>("/loads", { query: { status: "OPEN", limit: 40 } }),
  });

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">{t(locale, "nav.loads")}</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {data ? `${data.count} ta ochiq yuk` : <span className="skeleton inline-block h-4 w-24" />}
          </p>
        </div>
        <Link
          href="/loads/new"
          className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:scale-[1.02]"
        >
          <Plus className="size-4" />
          {locale === "uz"
            ? "Yuk joylashtirish"
            : locale === "ru"
              ? "Разместить груз"
              : "Post a load"}
        </Link>
      </header>

      <div className="mt-6 space-y-2">
        {isLoading &&
          Array.from({ length: 6 }).map((_, index) => (
            <div key={index} className="skeleton h-20 rounded-xl" />
          ))}

        {data?.items.map((load) => (
          <Link
            key={load.id}
            href={`/matches/${load.id}`}
            className="flex flex-wrap items-center gap-x-6 gap-y-3 rounded-xl border border-border bg-card/40 px-4 py-3.5 transition-colors hover:border-zinc-700 hover:bg-card/70"
          >
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium">{load.title}</p>
              <p className="mt-1 flex items-center gap-1.5 text-xs text-muted-foreground">
                <span>{load.pickup_city}</span>
                <ArrowRight className="size-3" />
                <span>{load.dropoff_city}</span>
                <span className="text-zinc-700">·</span>
                <span className="num">{formatKm(load.route_km)}</span>
              </p>
            </div>

            <div className="num shrink-0 text-xs text-muted-foreground">
              {formatWeight(load.weight_kg)}
            </div>

            <div className="num shrink-0 text-xs font-medium">
              {formatUZS(load.budget_max_uzs)}
            </div>

            <span
              className={cn(
                "shrink-0 rounded-full border px-2.5 py-1 text-[10px] font-medium",
                STATUS_STYLES[load.status] ?? STATUS_STYLES.DELIVERED,
              )}
            >
              {load.status}
            </span>

            <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-border px-2.5 py-1 text-[10px] text-muted-foreground">
              <Sparkles className="size-3" />
              <span className="num">{load.match_count}</span>
            </span>
          </Link>
        ))}

        {data && data.items.length === 0 && (
          <div className="rounded-xl border border-dashed border-border px-6 py-16 text-center">
            <p className="text-sm text-muted-foreground">Hozircha ochiq yuk yo&apos;q</p>
          </div>
        )}
      </div>
    </div>
  );
}
