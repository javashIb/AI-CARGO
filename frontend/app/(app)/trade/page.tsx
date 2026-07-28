"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Package, ShoppingCart } from "lucide-react";

import { formatDate, formatUZS, formatUZSCompact } from "@/lib/format";
import { useLocale } from "@/lib/store";
import type { TradeListingItem, TradeRequestItem } from "@/lib/types";
import { useApi } from "@/lib/use-api";

export default function TradePage() {
  const locale = useLocale();
  const api = useApi();

  const { data: requests, isLoading: loadingRequests } = useQuery({
    queryKey: ["trade", "requests"],
    queryFn: () =>
      api.get<{ items: TradeRequestItem[]; count: number }>("/trade/requests", {
        query: { limit: 30 },
      }),
  });

  const { data: listings, isLoading: loadingListings } = useQuery({
    queryKey: ["trade", "listings"],
    queryFn: () =>
      api.get<{ items: TradeListingItem[]; count: number }>("/trade/listings", {
        query: { limit: 30 },
      }),
  });

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <header className="max-w-3xl">
        <h1 className="text-balance text-2xl font-semibold tracking-tight sm:text-3xl">
          {locale === "uz"
            ? "Bitta narx. Mol va yetkazib berish birga."
            : locale === "ru"
              ? "Одна цена. Товар и доставка вместе."
              : "One quote. Goods and delivery, matched together."}
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
          {locale === "uz"
            ? "Xaridor so'rovini oching — platforma sotuvchini ham, mashinani ham topib, yakuniy narxni bitta qatorda beradi."
            : locale === "ru"
              ? "Откройте запрос покупателя — платформа найдёт и продавца, и машину, и даст итоговую цену одной строкой."
              : "Open a buyer request — the platform finds the seller and the truck, and prices both as one landed cost."}
        </p>
      </header>

      <section className="mt-8">
        <h2 className="flex items-center gap-2 text-sm font-medium">
          <ShoppingCart className="size-4 text-primary" />
          {locale === "uz"
            ? "Xaridor so'rovlari"
            : locale === "ru"
              ? "Запросы покупателей"
              : "Buyer requests"}
        </h2>

        <div className="mt-3 grid gap-2 md:grid-cols-2 xl:grid-cols-3">
          {loadingRequests &&
            Array.from({ length: 6 }).map((_, index) => (
              <div key={index} className="skeleton h-28 rounded-xl" />
            ))}

          {requests?.items.map((request) => (
            <Link
              key={request.id}
              href={`/trade/requests/${request.id}`}
              className="group rounded-xl border border-border bg-card/40 p-4 transition-colors hover:border-primary/40 hover:bg-card/70"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium capitalize">
                    {request.category.replace(/_/g, " ")}
                  </p>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    <span className="num">{request.quantity}</span> {request.unit} →{" "}
                    {request.delivery_city}
                  </p>
                </div>
                <ArrowRight className="size-4 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-0.5 group-hover:text-primary" />
              </div>

              <dl className="mt-3 flex flex-wrap gap-x-5 gap-y-1 border-t border-border pt-3 text-[11px]">
                <div>
                  <dt className="text-muted-foreground">
                    {locale === "uz" ? "Maks. narx" : locale === "ru" ? "Макс. цена" : "Max price"}
                  </dt>
                  <dd className="num mt-0.5">
                    {formatUZSCompact(request.max_unit_price_uzs)}/{request.unit}
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">
                    {locale === "uz" ? "Kerak" : locale === "ru" ? "Нужно к" : "Needed by"}
                  </dt>
                  <dd className="num mt-0.5">{formatDate(request.needed_by)}</dd>
                </div>
              </dl>
            </Link>
          ))}
        </div>
      </section>

      <section className="mt-10">
        <h2 className="flex items-center gap-2 text-sm font-medium">
          <Package className="size-4 text-sky-400" />
          {locale === "uz"
            ? "Sotuvchi e'lonlari"
            : locale === "ru"
              ? "Предложения продавцов"
              : "Seller listings"}
        </h2>

        <div className="mt-3 space-y-2">
          {loadingListings &&
            Array.from({ length: 5 }).map((_, index) => (
              <div key={index} className="skeleton h-16 rounded-xl" />
            ))}

          {listings?.items.slice(0, 14).map((listing) => (
            <div
              key={listing.id}
              className="flex flex-wrap items-center gap-x-6 gap-y-2 rounded-xl border border-border bg-card/30 px-4 py-3"
            >
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm">{listing.title}</p>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  {listing.seller_company ?? listing.seller_name} · {listing.city}
                </p>
              </div>
              <span className="num shrink-0 text-xs text-muted-foreground">
                {listing.quantity} {listing.unit}
              </span>
              <span className="num shrink-0 text-xs font-medium">
                {formatUZS(listing.unit_price_uzs)}/{listing.unit}
              </span>
              <span className="shrink-0 rounded-full border border-border px-2.5 py-1 text-[10px] capitalize text-muted-foreground">
                {listing.category.replace(/_/g, " ")}
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
