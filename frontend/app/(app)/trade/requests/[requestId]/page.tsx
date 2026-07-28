"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowLeft, Sparkles, Truck } from "lucide-react";

import { formatKm, formatUZS, formatUZSCompact } from "@/lib/format";
import { t } from "@/lib/i18n";
import { useLocale } from "@/lib/store";
import type { TradeQuote, TradeQuotesResponse, TradeRequestItem } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

export default function TradeRequestPage({
  params,
}: {
  params: { requestId: string };
}) {
  const { requestId } = params;
  const locale = useLocale();
  const api = useApi();
  const router = useRouter();
  const [accepted, setAccepted] = useState<string | null>(null);

  const { data: request } = useQuery({
    queryKey: ["trade", "request", requestId],
    queryFn: () => api.get<TradeRequestItem>(`/trade/requests/${requestId}`),
  });

  const quotes = useMutation({
    mutationFn: () =>
      api.post<TradeQuotesResponse>(`/trade/requests/${requestId}/match?top_n=6`),
  });

  const accept = useMutation({
    mutationFn: (listingId: string) =>
      api.post<{ load_id: string }>("/trade/quotes/accept", {
        listing_id: listingId,
        request_id: requestId,
      }),
    onSuccess: (result) => {
      setAccepted(result.load_id);
      router.push(`/matches/${result.load_id}`);
    },
  });

  // Quote automatically — an empty screen is never the right first impression.
  useEffect(() => {
    if (!quotes.isPending && !quotes.data) quotes.mutate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const data = quotes.data;
  const comparison = data?.comparison;

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <Link
        href="/trade"
        className="inline-flex items-center gap-1.5 text-xs text-muted-foreground transition-colors hover:text-foreground"
      >
        <ArrowLeft className="size-3.5" />
        {t(locale, "nav.trade")}
      </Link>

      <header className="mt-4 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold capitalize tracking-tight">
            {request ? (
              <>
                <span className="num">{request.quantity}</span> {request.unit}{" "}
                {request.category.replace(/_/g, " ")} → {request.delivery_city}
              </>
            ) : (
              <span className="skeleton inline-block h-7 w-72" />
            )}
          </h1>
          {request && (
            <p className="mt-1.5 text-sm text-muted-foreground">
              {request.buyer_company ?? request.buyer_name} ·{" "}
              {locale === "uz" ? "maks." : locale === "ru" ? "макс." : "max"}{" "}
              <span className="num">{formatUZS(request.max_unit_price_uzs)}</span>/
              {request.unit}
            </p>
          )}
        </div>

        <button
          type="button"
          onClick={() => quotes.mutate()}
          disabled={quotes.isPending}
          className="inline-flex shrink-0 items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:scale-[1.02] disabled:opacity-60"
        >
          <Sparkles className="size-4" />
          {quotes.isPending
            ? `${t(locale, "common.loading")}…`
            : locale === "uz"
              ? "Takliflarni yangilash"
              : locale === "ru"
                ? "Обновить предложения"
                : "Refresh quotes"}
        </button>
      </header>

      {/* comparison strip -------------------------------------------------- */}
      {comparison && comparison.saving_uzs > 0 && (
        <div className="mt-6 flex flex-wrap items-center gap-x-8 gap-y-4 rounded-xl border border-primary/30 bg-primary/[0.06] px-6 py-5">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
              {locale === "uz"
                ? "Oddiy tanlov — eng yaqin sotuvchi"
                : locale === "ru"
                  ? "Наивный выбор — ближайший продавец"
                  : "Naive choice — nearest seller"}
            </p>
            <p className="num mt-1.5 text-lg text-muted-foreground line-through">
              {formatUZSCompact(comparison.naive_nearest_seller.landed_uzs ?? 0)}
            </p>
            <p className="mt-0.5 text-[11px] text-muted-foreground">
              {comparison.naive_nearest_seller.city} ·{" "}
              {formatKm(comparison.naive_nearest_seller.distance_km ?? 0)}
            </p>
          </div>

          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
              {locale === "uz"
                ? "YUKAI — birlashtirilgan"
                : locale === "ru"
                  ? "YUKAI — в связке"
                  : "YUKAI — bundled"}
            </p>
            <p className="num mt-1.5 text-lg font-semibold text-primary">
              {formatUZSCompact(comparison.bundled_best.landed_uzs ?? 0)}
            </p>
            <p className="mt-0.5 text-[11px] text-muted-foreground">
              {comparison.bundled_best.city} ·{" "}
              {formatKm(comparison.bundled_best.distance_km ?? 0)}
            </p>
          </div>

          <div className="ml-auto text-right">
            <p className="num text-3xl font-semibold tracking-tight text-primary">
              −{comparison.saving_pct.toFixed(1)}%
            </p>
            <p className="num mt-0.5 text-[11px] text-muted-foreground">
              {formatUZSCompact(comparison.saving_uzs)}{" "}
              {locale === "uz" ? "tejaladi" : locale === "ru" ? "экономия" : "saved"}
            </p>
          </div>
        </div>
      )}

      {/* quotes ------------------------------------------------------------ */}
      <div className="mt-6 grid gap-3 lg:grid-cols-2">
        {quotes.isPending &&
          Array.from({ length: 4 }).map((_, index) => (
            <div key={index} className="skeleton h-52 rounded-xl" />
          ))}

        {data?.quotes.map((quote, index) => (
          <QuoteCard
            key={quote.listing_id}
            quote={quote}
            best={index === 0}
            locale={locale}
            busy={accept.isPending || accepted !== null}
            onAccept={() => accept.mutate(quote.listing_id)}
          />
        ))}

        {data && data.quotes.length === 0 && (
          <div className="rounded-xl border border-dashed border-border px-6 py-16 text-center lg:col-span-2">
            <p className="text-sm text-muted-foreground">
              {locale === "uz"
                ? "Bu so'rov uchun mos taklif topilmadi"
                : locale === "ru"
                  ? "Подходящих предложений не найдено"
                  : "No matching quotes for this request"}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

function QuoteCard({
  quote,
  best,
  locale,
  busy,
  onAccept,
}: {
  quote: TradeQuote;
  best: boolean;
  locale: ReturnType<typeof useLocale>;
  busy: boolean;
  onAccept: () => void;
}) {
  const goodsShare = (quote.goods_cost_uzs / quote.total_landed_uzs) * 100;

  return (
    <article
      className={cn(
        "rounded-xl border bg-card/40 p-5",
        best ? "border-primary/50 glow-match" : "border-border",
      )}
    >
      <header className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="truncate text-sm font-medium">{quote.title}</p>
          <p className="mt-0.5 text-xs text-muted-foreground">
            {quote.seller_name} · {quote.city} · {formatKm(quote.distance_km)}
          </p>
        </div>
        {quote.is_backhaul && (
          <span className="shrink-0 rounded-full border border-primary/40 bg-primary/10 px-2.5 py-1 text-[10px] text-primary">
            {locale === "uz" ? "qaytish yuki" : locale === "ru" ? "обратная загрузка" : "backhaul"}
          </span>
        )}
      </header>

      {/* goods vs transport split */}
      <div className="mt-4">
        <div className="flex h-2 overflow-hidden rounded-full">
          <div className="bg-sky-400" style={{ width: `${goodsShare}%` }} />
          <div className="flex-1 bg-primary" />
        </div>
        <div className="mt-2 flex justify-between text-[11px]">
          <span className="text-sky-400">
            {locale === "uz" ? "Mol" : locale === "ru" ? "Товар" : "Goods"}{" "}
            <span className="num text-muted-foreground">
              {formatUZSCompact(quote.goods_cost_uzs)}
            </span>
          </span>
          <span className="text-primary">
            {locale === "uz" ? "Yetkazish" : locale === "ru" ? "Доставка" : "Transport"}{" "}
            <span className="num text-muted-foreground">
              {formatUZSCompact(quote.logistics_cost_uzs)}
            </span>
          </span>
        </div>
      </div>

      <dl className="mt-4 flex flex-wrap items-end justify-between gap-3 border-t border-border pt-3">
        <div>
          <dt className="text-[10px] uppercase tracking-wider text-muted-foreground">
            {locale === "uz" ? "Yakuniy narx" : locale === "ru" ? "Итоговая цена" : "Landed cost"}
          </dt>
          <dd className="num mt-0.5 text-lg font-semibold">
            {formatUZS(quote.total_landed_uzs)}
          </dd>
        </div>
        {quote.suggested_vehicle_plate && (
          <div className="text-right">
            <dt className="flex items-center justify-end gap-1 text-[10px] uppercase tracking-wider text-muted-foreground">
              <Truck className="size-3" />
              {quote.suggested_vehicle_type}
            </dt>
            <dd className="mt-0.5 font-mono text-xs">{quote.suggested_vehicle_plate}</dd>
          </div>
        )}
      </dl>

      <button
        type="button"
        onClick={onAccept}
        disabled={busy}
        className={cn(
          "mt-4 w-full rounded-lg px-4 py-2.5 text-sm font-medium transition-opacity disabled:opacity-50",
          best
            ? "bg-primary text-primary-foreground"
            : "border border-border hover:bg-secondary",
        )}
      >
        {locale === "uz"
          ? "Taklifni qabul qilish"
          : locale === "ru"
            ? "Принять предложение"
            : "Accept quote"}
      </button>
    </article>
  );
}
