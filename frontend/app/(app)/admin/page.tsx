"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, FileWarning, ShieldCheck, Truck, User2, X } from "lucide-react";

import { formatDateTime } from "@/lib/format";
import { useLocale } from "@/lib/store";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

/**
 * The review queue.
 *
 * CLAUDE.md §1 cut the admin CMS, which was right for a three-day web demo —
 * nothing in it needed a human decision. The mobile app changes that: a driver
 * uploads a technical passport and waits for someone to look at it. Without
 * this screen that wait never ends.
 *
 * Deliberately one page and no sub-navigation. An admin working a queue wants
 * the next item, the documents, and two buttons.
 */

interface PendingDocument {
  kind: string;
  url: string;
  content_type: string;
}

interface PendingItem {
  subject: "DRIVER" | "VEHICLE";
  id: string;
  label: string;
  owner_name: string;
  owner_phone: string;
  submitted_at: string | null;
  documents: PendingDocument[];
}

const DOC_LABEL: Record<string, Record<string, string>> = {
  VEHICLE_PHOTO: { uz: "Transport surati", ru: "Фото транспорта", en: "Vehicle photo" },
  TECH_PASSPORT_FRONT: {
    uz: "Tex passport (old)",
    ru: "Тех паспорт (лицевая)",
    en: "Tech passport (front)",
  },
  TECH_PASSPORT_BACK: {
    uz: "Tex passport (orqa)",
    ru: "Тех паспорт (оборот)",
    en: "Tech passport (back)",
  },
  DRIVER_LICENSE: {
    uz: "Haydovchilik guvohnomasi",
    ru: "Водительское удостоверение",
    en: "Driving licence",
  },
  OTHER: { uz: "Boshqa", ru: "Другое", en: "Other" },
};

export default function AdminPage() {
  const locale = useLocale();
  const api = useApi();
  const queryClient = useQueryClient();

  const [selected, setSelected] = useState<string | null>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);

  const {
    data,
    isLoading,
    error: queryError,
  } = useQuery({
    queryKey: ["admin", "verifications"],
    queryFn: () => api.get<PendingItem[]>("/admin/verifications", { query: { limit: 100 } }),
    refetchInterval: 30_000,
    // A 403 is an answer, not a network blip. Retrying it just delays the
    // moment the page admits the caller is not an admin.
    retry: false,
  });

  const items = data ?? [];
  const active = items.find((item) => item.id === selected) ?? items[0] ?? null;

  const review = useMutation({
    mutationFn: async (input: { item: PendingItem; approve: boolean }) => {
      const path =
        input.item.subject === "VEHICLE"
          ? `/admin/verifications/vehicles/${input.item.id}`
          : `/admin/verifications/drivers/${input.item.id}`;
      return api.post(path, {
        approve: input.approve,
        reason: input.approve ? null : reason.trim(),
      });
    },
    onSuccess: () => {
      setReason("");
      setError(null);
      setSelected(null);
      void queryClient.invalidateQueries({ queryKey: ["admin", "verifications"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  function decide(approve: boolean) {
    if (!active) return;
    // Caught here as well as on the server so the admin is told before the
    // round trip, not after it.
    if (!approve && !reason.trim()) {
      setError(
        {
          uz: "Rad etish sababini yozing — haydovchi nimani tuzatishni bilishi kerak",
          ru: "Укажите причину — водитель должен знать, что исправить",
          en: "Give a reason — the driver needs to know what to fix",
        }[locale],
      );
      return;
    }
    review.mutate({ item: active, approve });
  }

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight">
            <ShieldCheck className="h-6 w-6 text-emerald-400" />
            {{ uz: "Tekshiruv navbati", ru: "Очередь проверки", en: "Verification queue" }[locale]}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {
              {
                uz: "Haydovchilar va transportlar tasdiqlanishini kutmoqda",
                ru: "Водители и транспорт ожидают проверки",
                en: "Drivers and vehicles waiting for a decision",
              }[locale]
            }
          </p>
        </div>
        <div className="rounded-lg border border-zinc-800 bg-zinc-900/60 px-4 py-2">
          <div className="text-2xl font-semibold tabular-nums">{items.length}</div>
          <div className="text-xs text-muted-foreground">
            {{ uz: "navbatda", ru: "в очереди", en: "in queue" }[locale]}
          </div>
        </div>
      </header>

      {isLoading ? (
        <div className="mt-6 grid gap-3">
          {[0, 1, 2].map((row) => (
            <div key={row} className="h-20 animate-pulse rounded-lg bg-zinc-900/60" />
          ))}
        </div>
      ) : queryError ? (
        /*
         * Distinguishing a failed request from an empty queue matters more here
         * than almost anywhere else in the app: rendering a 403 as "everything
         * has been reviewed" tells an admin that nobody is waiting, while real
         * drivers sit unverified.
         */
        <div className="mt-10 rounded-lg border border-red-500/40 bg-red-500/5 p-6 text-center">
          <FileWarning className="mx-auto h-8 w-8 text-red-400" />
          <p className="mt-3 text-sm text-red-300">
            {
              {
                uz: "Navbatni yuklab bo'lmadi",
                ru: "Не удалось загрузить очередь",
                en: "Could not load the queue",
              }[locale]
            }
          </p>
          <p className="mt-1 text-xs text-muted-foreground">{queryError.message}</p>
        </div>
      ) : items.length === 0 ? (
        <div className="mt-10 rounded-lg border border-dashed border-zinc-800 py-16 text-center">
          <Check className="mx-auto h-8 w-8 text-emerald-400" />
          <p className="mt-3 text-sm text-muted-foreground">
            {
              {
                uz: "Navbat bo'sh — hamma hujjatlar ko'rib chiqilgan",
                ru: "Очередь пуста — все документы рассмотрены",
                en: "Queue is empty — everything has been reviewed",
              }[locale]
            }
          </p>
        </div>
      ) : (
        <div className="mt-6 grid gap-6 lg:grid-cols-[320px_1fr]">
          <ul className="space-y-2">
            {items.map((item) => (
              <li key={`${item.subject}-${item.id}`}>
                <button
                  type="button"
                  onClick={() => {
                    setSelected(item.id);
                    setReason("");
                    setError(null);
                  }}
                  className={cn(
                    "w-full rounded-lg border p-3 text-left transition",
                    active?.id === item.id
                      ? "border-emerald-500/60 bg-emerald-500/5"
                      : "border-zinc-800 bg-zinc-900/40 hover:border-zinc-700",
                  )}
                >
                  <div className="flex items-center gap-2">
                    {item.subject === "VEHICLE" ? (
                      <Truck className="h-4 w-4 text-sky-400" />
                    ) : (
                      <User2 className="h-4 w-4 text-amber-400" />
                    )}
                    <span className="font-medium">{item.label}</span>
                  </div>
                  <div className="mt-1 text-xs text-muted-foreground">
                    {item.owner_name} · {item.owner_phone}
                  </div>
                  {item.submitted_at ? (
                    <div className="mt-1 text-xs text-muted-foreground">
                      {formatDateTime(item.submitted_at)}
                    </div>
                  ) : null}
                </button>
              </li>
            ))}
          </ul>

          {active ? (
            <section className="rounded-lg border border-zinc-800 bg-zinc-900/40 p-5">
              <h2 className="text-lg font-semibold">{active.label}</h2>
              <p className="mt-1 text-sm text-muted-foreground">
                {active.owner_name} · {active.owner_phone}
              </p>

              {active.documents.length === 0 ? (
                <p className="mt-6 flex items-center gap-2 text-sm text-amber-400">
                  <FileWarning className="h-4 w-4" />
                  {
                    {
                      uz: "Hujjat topilmadi",
                      ru: "Документы не найдены",
                      en: "No documents on file",
                    }[locale]
                  }
                </p>
              ) : (
                <div className="mt-5 grid gap-4 sm:grid-cols-2">
                  {active.documents.map((doc) => (
                    <figure key={doc.kind} className="overflow-hidden rounded-lg border border-zinc-800">
                      {doc.content_type.startsWith("image/") ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img
                          src={doc.url}
                          alt={DOC_LABEL[doc.kind]?.[locale] ?? doc.kind}
                          className="h-48 w-full bg-zinc-950 object-contain"
                        />
                      ) : (
                        <a
                          href={doc.url}
                          target="_blank"
                          rel="noreferrer"
                          className="flex h-48 items-center justify-center bg-zinc-950 text-sm text-sky-400 underline"
                        >
                          PDF
                        </a>
                      )}
                      <figcaption className="border-t border-zinc-800 px-3 py-2 text-xs">
                        {DOC_LABEL[doc.kind]?.[locale] ?? doc.kind}
                      </figcaption>
                    </figure>
                  ))}
                </div>
              )}

              <div className="mt-6 space-y-3">
                <label className="block text-sm" htmlFor="reason">
                  {
                    {
                      uz: "Rad etish sababi",
                      ru: "Причина отказа",
                      en: "Rejection reason",
                    }[locale]
                  }
                </label>
                <textarea
                  id="reason"
                  value={reason}
                  onChange={(event) => {
                    setReason(event.target.value);
                    setError(null);
                  }}
                  rows={2}
                  maxLength={500}
                  placeholder={
                    {
                      uz: "Masalan: tex passport surati o'qilmayapti",
                      ru: "Например: фото тех паспорта не читается",
                      en: "For example: the tech passport photo is unreadable",
                    }[locale]
                  }
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm outline-none focus:border-zinc-600"
                />

                {error ? (
                  <p className="text-sm text-red-400" role="alert">
                    {error}
                  </p>
                ) : null}

                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    disabled={review.isPending}
                    onClick={() => decide(true)}
                    className="inline-flex items-center gap-2 rounded-lg bg-emerald-500 px-4 py-2 text-sm font-medium text-emerald-950 transition hover:bg-emerald-400 disabled:opacity-50"
                  >
                    <Check className="h-4 w-4" />
                    {{ uz: "Tasdiqlash", ru: "Одобрить", en: "Approve" }[locale]}
                  </button>
                  <button
                    type="button"
                    disabled={review.isPending}
                    onClick={() => decide(false)}
                    className="inline-flex items-center gap-2 rounded-lg border border-red-500/50 px-4 py-2 text-sm font-medium text-red-400 transition hover:bg-red-500/10 disabled:opacity-50"
                  >
                    <X className="h-4 w-4" />
                    {{ uz: "Rad etish", ru: "Отклонить", en: "Reject" }[locale]}
                  </button>
                </div>
              </div>
            </section>
          ) : null}
        </div>
      )}
    </div>
  );
}
