"use client";

import { useMemo } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { z } from "zod";
import { ArrowLeft, ArrowRight } from "lucide-react";

import { formatKm, formatUZS } from "@/lib/format";
import { CITIES, roadKm } from "@/lib/geo-uz";
import { useLocale } from "@/lib/store";
import type { LoadItem } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

const CARGO_TYPES = [
  "GENERAL", "PERISHABLE", "FRAGILE", "HAZARDOUS",
  "BULK", "LIQUID", "OVERSIZED", "LIVESTOCK",
] as const;

const VEHICLE_TYPES = [
  "TENT", "REEFER", "FLATBED", "TANKER",
  "CONTAINER", "DUMP", "BOX", "LOWBOY",
] as const;

/** Indicative rate the backend also uses for its price hint. */
const RATE_UZS_PER_KM = 3500;

const CITY_NAMES = Object.keys(CITIES);

const schema = z
  .object({
    title: z.string().min(3, "Kamida 3 belgi"),
    description: z.string().optional(),
    c_type: z.enum(CARGO_TYPES),
    weight_kg: z.coerce.number().int().positive().max(60_000),
    volume_m3: z.coerce.number().positive().max(200),
    pickup_city: z.string().min(2),
    dropoff_city: z.string().min(2),
    pickup_address: z.string().min(3),
    dropoff_address: z.string().min(3),
    allowed_v_types: z.array(z.enum(VEHICLE_TYPES)).default([]),
    requires_adr: z.boolean().default(false),
    adr_class: z.string().optional(),
    temp_min_c: z.coerce.number().optional(),
    temp_max_c: z.coerce.number().optional(),
    pickup_from: z.string().min(1),
    pickup_until: z.string().min(1),
    deliver_by: z.string().min(1),
    budget_min_uzs: z.coerce.number().int().positive(),
    budget_max_uzs: z.coerce.number().int().positive(),
  })
  .refine((data) => data.pickup_city !== data.dropoff_city, {
    message: "Olish va tushirish shahri bir xil bo'lishi mumkin emas",
    path: ["dropoff_city"],
  })
  .refine((data) => data.budget_max_uzs >= data.budget_min_uzs, {
    message: "Maksimal byudjet minimaldan kichik",
    path: ["budget_max_uzs"],
  })
  .refine((data) => new Date(data.pickup_until) >= new Date(data.pickup_from), {
    message: "Olish oynasi noto'g'ri",
    path: ["pickup_until"],
  })
  .refine((data) => new Date(data.deliver_by) >= new Date(data.pickup_until), {
    message: "Yetkazish sanasi olish oynasidan oldin bo'lishi mumkin emas",
    path: ["deliver_by"],
  });

type FormValues = z.input<typeof schema>;

function isoLocal(offsetHours: number): string {
  const date = new Date(Date.now() + offsetHours * 3600_000);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
    .toISOString()
    .slice(0, 16);
}

export default function NewLoadPage() {
  const locale = useLocale();
  const api = useApi();
  const router = useRouter();

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      // Prefilled, not blank. An empty required field at the top of a long
      // two-column form means the submit button in the far column appears to do
      // nothing — the validation message renders off-screen.
      title: "Paxta tolasi — 18 tonna",
      c_type: "GENERAL",
      weight_kg: 18000,
      volume_m3: 72,
      pickup_city: "Tashkent",
      dropoff_city: "Bukhara",
      pickup_address: "Sanoat ko'chasi 12",
      dropoff_address: "Temiryo'l ko'chasi 4",
      allowed_v_types: [],
      requires_adr: false,
      pickup_from: isoLocal(14),
      pickup_until: isoLocal(38),
      deliver_by: isoLocal(72),
      budget_min_uzs: 2_100_000,
      budget_max_uzs: 2_600_000,
    },
  });

  const { register, handleSubmit, watch, setValue, formState } = form;
  const values = watch();

  // Live route readout, recomputed as soon as both endpoints are chosen.
  const routeKm = useMemo(() => {
    const from = CITIES[values.pickup_city];
    const to = CITIES[values.dropoff_city];
    if (!from || !to) return 0;
    return roadKm(from, to);
  }, [values.pickup_city, values.dropoff_city]);

  const suggested = Math.round(routeKm * RATE_UZS_PER_KM);

  const create = useMutation({
    mutationFn: (data: FormValues) => {
      const parsed = schema.parse(data);
      const from = CITIES[parsed.pickup_city]!;
      const to = CITIES[parsed.dropoff_city]!;
      return api.post<LoadItem>("/loads", {
        title: parsed.title,
        description: parsed.description || null,
        c_type: parsed.c_type,
        weight_kg: parsed.weight_kg,
        volume_m3: parsed.volume_m3,
        allowed_v_types: parsed.allowed_v_types,
        requires_adr: parsed.requires_adr,
        adr_class: parsed.requires_adr ? parsed.adr_class || "3" : null,
        temp_min_c: parsed.c_type === "PERISHABLE" ? parsed.temp_min_c ?? 2 : null,
        temp_max_c: parsed.c_type === "PERISHABLE" ? parsed.temp_max_c ?? 8 : null,
        pickup: { lat: from[0], lng: from[1] },
        pickup_address: `${parsed.pickup_address}, ${parsed.pickup_city}`,
        pickup_city: parsed.pickup_city,
        dropoff: { lat: to[0], lng: to[1] },
        dropoff_address: `${parsed.dropoff_address}, ${parsed.dropoff_city}`,
        dropoff_city: parsed.dropoff_city,
        pickup_from: new Date(parsed.pickup_from).toISOString(),
        pickup_until: new Date(parsed.pickup_until).toISOString(),
        deliver_by: new Date(parsed.deliver_by).toISOString(),
        budget_min_uzs: parsed.budget_min_uzs,
        budget_max_uzs: parsed.budget_max_uzs,
      });
    },
    // Straight to the match screen — posting a load and immediately seeing the
    // AI rank trucks for it is the demo's central beat.
    onSuccess: (load) => router.push(`/matches/${load.id}`),
  });

  const toggleVehicleType = (type: (typeof VEHICLE_TYPES)[number]) => {
    const current = values.allowed_v_types ?? [];
    setValue(
      "allowed_v_types",
      current.includes(type)
        ? current.filter((item) => item !== type)
        : [...current, type],
      { shouldValidate: true },
    );
  };

  return (
    <div className="px-4 py-6 lg:px-8 lg:py-8">
      <Link
        href="/loads"
        className="inline-flex items-center gap-1.5 text-xs text-muted-foreground transition-colors hover:text-foreground"
      >
        <ArrowLeft className="size-3.5" />
        {locale === "uz" ? "Yuklar" : locale === "ru" ? "Грузы" : "Loads"}
      </Link>

      <h1 className="mt-4 text-2xl font-semibold tracking-tight">
        {locale === "uz" ? "Yuk joylashtirish" : locale === "ru" ? "Разместить груз" : "Post a load"}
      </h1>

      <form
        onSubmit={handleSubmit(
          (data) => create.mutate(data),
          // Validation messages live beside their fields, which can be a long
          // way from the submit button. Bring the first problem into view so a
          // rejected submit is never silent.
          (errors) => {
            const first = Object.keys(errors)[0];
            if (!first) return;
            const field = document.querySelector<HTMLElement>(`[name="${first}"]`);
            field?.scrollIntoView({ behavior: "smooth", block: "center" });
            field?.focus({ preventScroll: true });
          },
        )}
        className="mt-7 grid gap-8 lg:grid-cols-[1fr_340px]"
      >
        {/* ---- left column: the load ---- */}
        <div className="space-y-6">
          <Field label={locale === "uz" ? "Sarlavha" : locale === "ru" ? "Заголовок" : "Title"} error={formState.errors.title?.message}>
            <input {...register("title")} className={inputClass} placeholder="Paxta tolasi — 18 tonna" />
          </Field>

          <div className="grid gap-4 sm:grid-cols-3">
            <Field label={locale === "uz" ? "Yuk turi" : locale === "ru" ? "Тип груза" : "Cargo type"}>
              <select {...register("c_type")} className={inputClass}>
                {CARGO_TYPES.map((type) => (
                  <option key={type} value={type}>{type}</option>
                ))}
              </select>
            </Field>
            <Field label={locale === "uz" ? "Og'irlik, kg" : locale === "ru" ? "Вес, кг" : "Weight, kg"} error={formState.errors.weight_kg?.message}>
              <input type="number" {...register("weight_kg")} className={cn(inputClass, "num")} />
            </Field>
            <Field label={locale === "uz" ? "Hajm, m³" : locale === "ru" ? "Объём, м³" : "Volume, m³"} error={formState.errors.volume_m3?.message}>
              <input type="number" step="0.1" {...register("volume_m3")} className={cn(inputClass, "num")} />
            </Field>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label={locale === "uz" ? "Olish shahri" : locale === "ru" ? "Город загрузки" : "Pickup city"}>
              <select {...register("pickup_city")} className={inputClass}>
                {CITY_NAMES.map((city) => <option key={city} value={city}>{city}</option>)}
              </select>
            </Field>
            <Field label={locale === "uz" ? "Tushirish shahri" : locale === "ru" ? "Город разгрузки" : "Dropoff city"} error={formState.errors.dropoff_city?.message}>
              <select {...register("dropoff_city")} className={inputClass}>
                {CITY_NAMES.map((city) => <option key={city} value={city}>{city}</option>)}
              </select>
            </Field>
            <Field label={locale === "uz" ? "Olish manzili" : locale === "ru" ? "Адрес загрузки" : "Pickup address"}>
              <input {...register("pickup_address")} className={inputClass} />
            </Field>
            <Field label={locale === "uz" ? "Tushirish manzili" : locale === "ru" ? "Адрес разгрузки" : "Dropoff address"}>
              <input {...register("dropoff_address")} className={inputClass} />
            </Field>
          </div>

          <Field label={locale === "uz" ? "Ruxsat etilgan mashina turlari" : locale === "ru" ? "Допустимые типы машин" : "Allowed vehicle types"}>
            <div className="flex flex-wrap gap-1.5">
              {VEHICLE_TYPES.map((type) => {
                const active = (values.allowed_v_types ?? []).includes(type);
                return (
                  <button
                    key={type}
                    type="button"
                    onClick={() => toggleVehicleType(type)}
                    className={cn(
                      "rounded-full border px-3 py-1.5 text-[11px] transition-colors",
                      active
                        ? "border-primary/50 bg-primary/15 text-primary"
                        : "border-border text-muted-foreground hover:text-foreground",
                    )}
                  >
                    {type}
                  </button>
                );
              })}
            </div>
            <p className="mt-1.5 text-[11px] text-muted-foreground">
              {locale === "uz"
                ? "Bo'sh qoldirilsa — har qanday mos mashina"
                : locale === "ru"
                  ? "Пусто — подойдёт любая машина"
                  : "Leave empty for any suitable trailer"}
            </p>
          </Field>

          {/* Temperature only matters for perishables, so it only appears there. */}
          {values.c_type === "PERISHABLE" && (
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label={locale === "uz" ? "Min harorat, °C" : locale === "ru" ? "Мин. темп., °C" : "Min temp, °C"}>
                <input type="number" {...register("temp_min_c")} defaultValue={2} className={cn(inputClass, "num")} />
              </Field>
              <Field label={locale === "uz" ? "Maks harorat, °C" : locale === "ru" ? "Макс. темп., °C" : "Max temp, °C"}>
                <input type="number" {...register("temp_max_c")} defaultValue={8} className={cn(inputClass, "num")} />
              </Field>
            </div>
          )}

          <label className="flex items-center gap-3 text-sm">
            <input type="checkbox" {...register("requires_adr")} className="size-4 accent-emerald-400" />
            {locale === "uz" ? "ADR ruxsatnomasi talab qilinadi" : locale === "ru" ? "Требуется допуск ADR" : "Requires ADR permit"}
            {values.requires_adr && (
              <input {...register("adr_class")} placeholder="5.1" className="w-20 rounded-md border border-input bg-card px-2 py-1 text-xs" />
            )}
          </label>

          <div className="grid gap-4 sm:grid-cols-3">
            <Field label={locale === "uz" ? "Olish — dan" : locale === "ru" ? "Загрузка с" : "Pickup from"}>
              <input type="datetime-local" {...register("pickup_from")} className={inputClass} />
            </Field>
            <Field label={locale === "uz" ? "Olish — gacha" : locale === "ru" ? "Загрузка до" : "Pickup until"} error={formState.errors.pickup_until?.message}>
              <input type="datetime-local" {...register("pickup_until")} className={inputClass} />
            </Field>
            <Field label={locale === "uz" ? "Yetkazish" : locale === "ru" ? "Доставить к" : "Deliver by"} error={formState.errors.deliver_by?.message}>
              <input type="datetime-local" {...register("deliver_by")} className={inputClass} />
            </Field>
          </div>
        </div>

        {/* ---- right column: route + budget ---- */}
        <aside className="space-y-4 lg:sticky lg:top-6 lg:self-start">
          <div className="rounded-xl border border-border bg-card/50 p-5">
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
              {locale === "uz" ? "Yo'nalish" : locale === "ru" ? "Маршрут" : "Route"}
            </p>
            <p className="mt-3 flex items-center gap-2 text-sm">
              <span>{values.pickup_city}</span>
              <ArrowRight className="size-3.5 text-muted-foreground" />
              <span>{values.dropoff_city}</span>
            </p>
            <p className="num mt-2 text-3xl font-semibold tracking-tight text-primary">
              {formatKm(routeKm)}
            </p>
            <p className="mt-1 text-[11px] text-muted-foreground">
              {locale === "uz"
                ? "haversine × 1.32 yo'l koeffitsienti"
                : locale === "ru"
                  ? "haversine × 1.32 дорожный коэффициент"
                  : "haversine × 1.32 road factor"}
            </p>
          </div>

          <div className="rounded-xl border border-border bg-card/50 p-5">
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
              {locale === "uz" ? "Byudjet" : locale === "ru" ? "Бюджет" : "Budget"}
            </p>
            <p className="mt-3 text-xs text-muted-foreground">
              {locale === "uz" ? "Tavsiya etilgan" : locale === "ru" ? "Рекомендуется" : "Suggested"}{" "}
              <span className="num font-medium text-foreground">{formatUZS(suggested)}</span>
            </p>

            <div className="mt-4 space-y-3">
              <div>
                <label className="text-[11px] text-muted-foreground">min</label>
                <input type="number" step="50000" {...register("budget_min_uzs")} className={cn(inputClass, "num mt-1")} />
              </div>
              <div>
                <label className="text-[11px] text-muted-foreground">max</label>
                <input type="number" step="50000" {...register("budget_max_uzs")} className={cn(inputClass, "num mt-1")} />
                {formState.errors.budget_max_uzs && (
                  <p className="mt-1 text-[11px] text-destructive">
                    {formState.errors.budget_max_uzs.message}
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={() => {
                  setValue("budget_min_uzs", Math.round(suggested * 0.92));
                  setValue("budget_max_uzs", Math.round(suggested * 1.18));
                }}
                className="w-full rounded-lg border border-border px-3 py-2 text-[11px] text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground"
              >
                {locale === "uz"
                  ? "Tavsiyadan to'ldirish"
                  : locale === "ru"
                    ? "Заполнить рекомендацией"
                    : "Fill from suggestion"}
              </button>
            </div>
          </div>

          {/* A summary next to the button, so a failed submit is visible from
              wherever the button is. */}
          {Object.keys(formState.errors).length > 0 && (
            <div
              role="alert"
              className="rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2.5 text-xs text-destructive"
            >
              <p className="font-medium">
                {locale === "uz"
                  ? "Formani to'ldirishda xatolik:"
                  : locale === "ru"
                    ? "Ошибка в форме:"
                    : "Please fix the following:"}
              </p>
              <ul className="mt-1.5 list-disc space-y-0.5 pl-4">
                {Object.entries(formState.errors).map(([field, error]) => (
                  <li key={field}>
                    {(error as { message?: string })?.message ?? field}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {create.isError && (
            <p role="alert" className="rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-destructive">
              {create.error instanceof Error ? create.error.message : "Error"}
            </p>
          )}

          <button
            type="submit"
            disabled={create.isPending}
            className="w-full rounded-lg bg-primary px-4 py-3 text-sm font-medium text-primary-foreground transition-opacity disabled:opacity-50"
          >
            {create.isPending
              ? "…"
              : locale === "uz"
                ? "Joylashtirish va AI mosliklarini topish"
                : locale === "ru"
                  ? "Разместить и найти подборы"
                  : "Post and find AI matches"}
          </button>
        </aside>
      </form>
    </div>
  );
}

const inputClass =
  "w-full rounded-lg border border-input bg-card px-3 py-2.5 text-sm outline-none transition-colors focus:border-primary";

function Field({
  label,
  error,
  children,
}: {
  label: string;
  error?: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <label className="font-mono text-[10px] uppercase tracking-[0.16em] text-muted-foreground">
        {label}
      </label>
      <div className="mt-1.5">{children}</div>
      {error && <p className="mt-1 text-[11px] text-destructive">{error}</p>}
    </div>
  );
}
