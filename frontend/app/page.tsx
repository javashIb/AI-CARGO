"use client";

import { useEffect, useRef } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

import { AnimatedNumber } from "@/components/ui/animated-number";
import { LocaleSwitcher } from "@/components/ui/locale-switcher";
import { Reveal } from "@/components/motion/Reveal";
import { SmoothScroll } from "@/components/motion/SmoothScroll";
import { api } from "@/lib/api";
import { t } from "@/lib/i18n";
import { useLocale } from "@/lib/store";

// WebGL is client-only and ~600 KB; keeping it out of the initial bundle is
// what holds the landing page inside its two-second budget.
const CorridorCanvas = dynamic(
  () => import("@/components/motion/CorridorCanvas").then((m) => m.CorridorCanvas),
  { ssr: false },
);

interface PublicStats {
  vehicles: number;
  open_loads: number;
  carriers: number;
  empty_km_saved: number;
  co2_saved_kg: number;
  trucks_returning_empty_now: number;
}

export default function LandingPage() {
  const locale = useLocale();
  const progressRef = useRef(0);
  const heroRef = useRef<HTMLElement | null>(null);
  const howRef = useRef<HTMLElement | null>(null);

  const { data: stats, isLoading } = useQuery({
    queryKey: ["public-stats"],
    queryFn: () => api.get<PublicStats>("/analytics/public"),
    // The landing page must render even with the API down; it just shows
    // skeletons where the live figures would be.
    retry: 1,
  });

  // Scroll from the hero through the problem section converts the amber
  // (empty) trucks in the canvas to emerald (matched) ones.
  useEffect(() => {
    const element = heroRef.current;
    if (!element) return;

    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      progressRef.current = 0.75;
      return;
    }

    gsap.registerPlugin(ScrollTrigger);
    // endTrigger must be the element itself, not a selector: the context below
    // is scoped to the hero, and "#how" is a sibling it cannot resolve.
    const howSection = howRef.current;

    const context = gsap.context(() => {
      ScrollTrigger.create({
        trigger: element,
        start: "top top",
        ...(howSection ? { endTrigger: howSection, end: "top center" } : { end: "+=1200" }),
        scrub: true,
        onUpdate: (self) => {
          progressRef.current = self.progress;
        },
      });
    }, element);

    return () => context.revert();
  }, []);

  return (
    <SmoothScroll>
      <div className="relative">
        <header className="fixed inset-x-0 top-0 z-50">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
            <Link href="/" className="group flex items-baseline gap-2">
              <span className="text-lg font-semibold tracking-tight">YUKAI</span>
              <span className="hidden font-mono text-[10px] uppercase tracking-[0.22em] text-muted-foreground sm:inline">
                {t(locale, "brand.tagline")}
              </span>
            </Link>
            <div className="flex items-center gap-3">
              <LocaleSwitcher />
              <Link
                href="/login"
                className="rounded-full bg-foreground px-4 py-1.5 text-xs font-medium text-background transition-opacity hover:opacity-90"
              >
                {t(locale, "hero.cta.demo")}
              </Link>
            </div>
          </div>
        </header>

        {/* ---------------------------------------------------------------- */}
        {/* hero                                                              */}
        {/* ---------------------------------------------------------------- */}
        <section
          ref={heroRef}
          className="relative flex min-h-dvh items-center overflow-hidden"
        >
          {/* The network sits to the right of the headline rather than behind
              it — as wallpaper it was both unreadable and invisible. */}
          <CorridorCanvas
            progressRef={progressRef}
            className="pointer-events-none absolute inset-y-0 right-0 w-full lg:w-[64%]"
          />
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-background via-background/85 to-background/20 lg:to-transparent" />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-40 bg-gradient-to-t from-background to-transparent" />

          <div className="relative mx-auto w-full max-w-6xl px-6 pt-24">
            <Reveal delay={0.1}>
              <p className="mb-6 font-mono text-[11px] uppercase tracking-[0.25em] text-muted-foreground">
                O&apos;zbekiston · yuk tashish · sun&apos;iy intellekt
              </p>
            </Reveal>

            <Reveal delay={0.2}>
              <h1 className="max-w-4xl text-balance text-4xl font-semibold leading-[1.08] tracking-tight sm:text-6xl lg:text-7xl">
                {t(locale, "hero.headline")}
              </h1>
            </Reveal>

            <Reveal delay={0.35}>
              <p className="mt-7 max-w-xl text-pretty text-base leading-relaxed text-muted-foreground sm:text-lg">
                {t(locale, "hero.sub")}
              </p>
            </Reveal>

            <Reveal delay={0.5}>
              <div className="mt-10 flex flex-wrap items-center gap-3">
                <Link
                  href="/login?demo=shipper"
                  className="rounded-full bg-primary px-6 py-3 text-sm font-medium text-primary-foreground transition-transform hover:scale-[1.02]"
                >
                  {t(locale, "hero.cta.demo")}
                </Link>
                <a
                  href="#how"
                  className="rounded-full border border-border px-6 py-3 text-sm font-medium text-foreground transition-colors hover:bg-secondary"
                >
                  {t(locale, "hero.cta.watch")}
                </a>
              </div>
            </Reveal>
          </div>

        </section>

        {/* ---------------------------------------------------------------- */}
        {/* problem                                                           */}
        {/* ---------------------------------------------------------------- */}
        <section className="relative border-t border-border/60 py-28 sm:py-36">
          <div className="mx-auto max-w-6xl px-6">
            <div className="grid gap-14 lg:grid-cols-[1.1fr_1fr] lg:gap-20">
              <Reveal>
                <div>
                  <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">
                    {t(locale, "problem.title")}
                  </h2>
                  <p className="mt-6 max-w-lg text-pretty leading-relaxed text-muted-foreground">
                    {t(locale, "problem.body")}
                  </p>
                </div>
              </Reveal>

              <Reveal direction="left" delay={0.15}>
                <div className="rounded-2xl border border-border bg-card/50 p-8">
                  <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">
                    {t(locale, "problem.live")}
                  </p>
                  <p className="mt-4 text-6xl font-semibold tracking-tight text-warn">
                    {isLoading || !stats ? (
                      <span className="skeleton inline-block h-14 w-28 align-middle" />
                    ) : (
                      <AnimatedNumber value={stats.trucks_returning_empty_now} />
                    )}
                  </p>
                  <p className="mt-3 text-sm text-muted-foreground">
                    {locale === "uz"
                      ? "mashina hozir yukisiz yo'lda"
                      : locale === "ru"
                        ? "машин сейчас едут порожняком"
                        : "trucks are on the road with no cargo"}
                  </p>
                </div>
              </Reveal>
            </div>
          </div>
        </section>

        {/* ---------------------------------------------------------------- */}
        {/* how it works                                                      */}
        {/* ---------------------------------------------------------------- */}
        <section
          id="how"
          ref={howRef}
          className="relative border-t border-border/60 py-28 sm:py-36"
        >
          <div className="mx-auto max-w-6xl px-6">
            <Reveal>
              <h2 className="max-w-2xl text-3xl font-semibold tracking-tight sm:text-4xl">
                {t(locale, "how.title")}
              </h2>
            </Reveal>

            <Reveal stagger={0.12} className="mt-14 grid gap-6 md:grid-cols-3">
              {(["layer1", "layer2", "layer3"] as const).map((layer, index) => (
                <div
                  key={layer}
                  className="rounded-2xl border border-border bg-card/40 p-7 transition-colors hover:border-primary/40"
                >
                  <span className="font-mono text-xs text-primary">
                    0{index + 1}
                  </span>
                  <h3 className="mt-5 text-lg font-medium tracking-tight">
                    {t(locale, `how.${layer}.title`)}
                  </h3>
                  <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                    {t(locale, `how.${layer}.body`)}
                  </p>
                </div>
              ))}
            </Reveal>
          </div>
        </section>

        {/* ---------------------------------------------------------------- */}
        {/* live platform stats                                               */}
        {/* ---------------------------------------------------------------- */}
        <section className="relative border-t border-border/60 py-28 sm:py-36">
          <div className="mx-auto max-w-6xl px-6">
            <Reveal stagger={0.08} className="grid gap-x-8 gap-y-12 sm:grid-cols-2 lg:grid-cols-4">
              <StatBlock
                label={t(locale, "stats.emptyKmSaved")}
                value={stats?.empty_km_saved}
                suffix=" km"
                loading={isLoading}
                accent
              />
              <StatBlock
                label={t(locale, "stats.co2Saved")}
                value={stats?.co2_saved_kg}
                suffix=" kg"
                loading={isLoading}
              />
              <StatBlock
                label={t(locale, "stats.vehicles")}
                value={stats?.vehicles}
                loading={isLoading}
              />
              <StatBlock
                label={t(locale, "stats.openLoads")}
                value={stats?.open_loads}
                loading={isLoading}
              />
            </Reveal>
          </div>
        </section>

        {/* ---------------------------------------------------------------- */}
        {/* trade differentiator                                              */}
        {/* ---------------------------------------------------------------- */}
        <section className="relative border-t border-border/60 py-28 sm:py-36">
          <div className="mx-auto max-w-6xl px-6">
            <Reveal>
              <h2 className="max-w-3xl text-balance text-3xl font-semibold leading-tight tracking-tight sm:text-5xl">
                {t(locale, "trade.title")}
              </h2>
            </Reveal>
            <Reveal delay={0.15}>
              <p className="mt-6 max-w-xl text-pretty leading-relaxed text-muted-foreground">
                {t(locale, "trade.body")}
              </p>
            </Reveal>
            <Reveal delay={0.3}>
              <Link
                href="/login?demo=buyer"
                className="mt-10 inline-flex rounded-full border border-border px-6 py-3 text-sm font-medium transition-colors hover:bg-secondary"
              >
                {t(locale, "hero.cta.demo")}
              </Link>
            </Reveal>
          </div>
        </section>

        <footer className="border-t border-border/60 py-12">
          <div className="mx-auto flex max-w-6xl flex-col gap-4 px-6 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm font-medium">YUKAI</p>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">
              President Tech Award · O&apos;zbekiston · 2026
            </p>
          </div>
        </footer>
      </div>
    </SmoothScroll>
  );
}

function StatBlock({
  label,
  value,
  suffix,
  loading,
  accent = false,
}: {
  label: string;
  value: number | undefined;
  suffix?: string;
  loading: boolean;
  accent?: boolean;
}) {
  return (
    <div>
      <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">
        {label}
      </p>
      <p
        className={`mt-3 text-4xl font-semibold tracking-tight ${
          accent ? "text-primary" : "text-foreground"
        }`}
      >
        {loading || value === undefined ? (
          <span className="skeleton inline-block h-9 w-24 align-middle" />
        ) : (
          <AnimatedNumber value={value} suffix={suffix} />
        )}
      </p>
    </div>
  );
}
