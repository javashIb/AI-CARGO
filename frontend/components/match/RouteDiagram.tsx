"use client";

import { useEffect, useMemo, useRef } from "react";
import gsap from "gsap";

import { formatKm } from "@/lib/format";
import type { GeoPoint, MatchItem } from "@/lib/types";
import { cn } from "@/lib/utils";

/**
 * The route picture: the load's leg in sky, the selected truck's deadhead as a
 * dashed red line, and every other candidate as a dim ghost marker.
 *
 * Selecting a backhaul match animates the red deadhead line collapsing into the
 * solid green matched route while the empty-kilometre counter above it winds
 * down. That collapse is the single moment that explains the product, so it is
 * drawn as plain SVG rather than a map: no tile server to fail on venue wifi,
 * no basemap to distract from the one line that matters.
 */

interface Bounds {
  minLat: number;
  maxLat: number;
  minLng: number;
  maxLng: number;
}

const WIDTH = 640;
const HEIGHT = 420;
const PADDING = 56;

function computeBounds(points: GeoPoint[]): Bounds {
  const lats = points.map((point) => point.lat);
  const lngs = points.map((point) => point.lng);
  return {
    minLat: Math.min(...lats),
    maxLat: Math.max(...lats),
    minLng: Math.min(...lngs),
    maxLng: Math.max(...lngs),
  };
}

function makeProjector(bounds: Bounds) {
  const meanLat = (bounds.minLat + bounds.maxLat) / 2;
  const lonScale = Math.cos((meanLat * Math.PI) / 180);

  const x0 = bounds.minLng * lonScale;
  const x1 = bounds.maxLng * lonScale;
  const spanX = x1 - x0 || 1;
  const spanY = bounds.maxLat - bounds.minLat || 1;

  const scale = Math.min(
    (WIDTH - PADDING * 2) / spanX,
    (HEIGHT - PADDING * 2) / spanY,
  );

  return (point: GeoPoint): { x: number; y: number } => ({
    x: WIDTH / 2 + (point.lng * lonScale - (x0 + x1) / 2) * scale,
    // SVG y grows downward; latitude grows north, so it is inverted.
    y: HEIGHT / 2 - (point.lat - (bounds.minLat + bounds.maxLat) / 2) * scale,
  });
}

export function RouteDiagram({
  pickup,
  dropoff,
  pickupCity,
  dropoffCity,
  matches,
  selected,
  hovered,
  className,
}: {
  pickup: GeoPoint;
  dropoff: GeoPoint;
  pickupCity: string;
  dropoffCity: string;
  matches: MatchItem[];
  selected: MatchItem | null;
  hovered: MatchItem | null;
  className?: string;
}) {
  const active = hovered ?? selected;
  const counterRef = useRef<HTMLSpanElement | null>(null);
  const deadheadRef = useRef<SVGLineElement | null>(null);

  const project = useMemo(() => {
    const points: GeoPoint[] = [pickup, dropoff, ...matches.map((m) => m.vehicle_location)];
    return makeProjector(computeBounds(points));
  }, [pickup, dropoff, matches]);

  const p = project(pickup);
  const d = project(dropoff);

  // Wind the empty-km counter down as a match is selected. The number lands on
  // the real saving; nothing here is decorative.
  useEffect(() => {
    const element = counterRef.current;
    if (!element) return;

    const saving = active?.empty_km_saved ?? 0;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      element.textContent = Math.round(saving).toString();
      return;
    }

    const counter = { value: 0 };
    const tween = gsap.to(counter, {
      value: saving,
      duration: 1.1,
      ease: "power2.out",
      onUpdate: () => {
        element.textContent = Math.round(counter.value).toString();
      },
    });
    return () => {
      tween.kill();
    };
  }, [active]);

  // Collapse the dashed deadhead line when a backhaul is chosen.
  useEffect(() => {
    const line = deadheadRef.current;
    if (!line || !active) return;

    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const context = gsap.context(() => {
      gsap.fromTo(
        line,
        { opacity: 0, strokeDashoffset: 60 },
        { opacity: 1, strokeDashoffset: 0, duration: 0.8, ease: "power2.out" },
      );
    });
    return () => context.revert();
  }, [active]);

  return (
    <div className={cn("relative overflow-hidden rounded-xl border border-border bg-card/30", className)}>
      <div className="absolute inset-x-0 top-0 z-10 flex items-baseline justify-between gap-3 px-5 py-4">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">
            bo&apos;sh km / empty km
          </p>
          <p className="num mt-1 text-3xl font-semibold tracking-tight text-primary">
            <span ref={counterRef}>0</span>
            <span className="ml-1 text-base text-muted-foreground">km</span>
          </p>
        </div>
        {active && (
          <p className="text-right text-[11px] text-muted-foreground">
            <span className="font-mono">{active.plate_number}</span>
            <br />
            {formatKm(active.deadhead_km)} deadhead
          </p>
        )}
      </div>

      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="h-full w-full"
        role="img"
        aria-label={`${pickupCity} to ${dropoffCity} route`}
      >
        {/* ghost candidates */}
        {matches.map((match) => {
          if (active && match.vehicle_id === active.vehicle_id) return null;
          const v = project(match.vehicle_location);
          return (
            <circle
              key={match.vehicle_id}
              cx={v.x}
              cy={v.y}
              r={3}
              className="fill-zinc-700"
            />
          );
        })}

        {/* the load's own leg */}
        <line
          x1={p.x}
          y1={p.y}
          x2={d.x}
          y2={d.y}
          className={cn(
            "transition-colors duration-500",
            active?.is_backhaul ? "stroke-primary" : "stroke-sky-400",
          )}
          strokeWidth={2.5}
          strokeLinecap="round"
        />

        {/* deadhead: vehicle -> pickup */}
        {active && (
          <line
            ref={deadheadRef}
            x1={project(active.vehicle_location).x}
            y1={project(active.vehicle_location).y}
            x2={p.x}
            y2={p.y}
            className="stroke-red-400"
            strokeWidth={2}
            strokeDasharray="6 6"
            strokeLinecap="round"
          />
        )}

        {/* endpoints */}
        <g>
          <circle cx={p.x} cy={p.y} r={7} className="fill-background stroke-sky-400" strokeWidth={2.5} />
          <text x={p.x} y={p.y - 15} textAnchor="middle" className="fill-zinc-300 text-[11px]">
            {pickupCity}
          </text>
        </g>
        <g>
          <circle
            cx={d.x}
            cy={d.y}
            r={7}
            className={cn(
              "fill-background",
              active?.is_backhaul ? "stroke-primary" : "stroke-sky-400",
            )}
            strokeWidth={2.5}
          />
          <text x={d.x} y={d.y - 15} textAnchor="middle" className="fill-zinc-300 text-[11px]">
            {dropoffCity}
          </text>
        </g>

        {/* selected vehicle */}
        {active && (
          <g>
            <circle
              cx={project(active.vehicle_location).x}
              cy={project(active.vehicle_location).y}
              r={6}
              className="fill-red-400"
            />
            {active.is_backhaul && (
              <circle
                cx={project(active.home_base).x}
                cy={project(active.home_base).y}
                r={4}
                className="fill-primary/60"
              />
            )}
          </g>
        )}
      </svg>

      <div className="absolute inset-x-0 bottom-0 flex flex-wrap gap-4 px-5 py-3 text-[10px] text-muted-foreground">
        <Legend className="bg-sky-400" label="yuk yo'nalishi" />
        <Legend className="bg-red-400" label="bo'sh yo'l" />
        <Legend className="bg-primary" label="qaytish yuki" />
      </div>
    </div>
  );
}

function Legend({ className, label }: { className: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className={cn("inline-block h-0.5 w-4 rounded-full", className)} />
      {label}
    </span>
  );
}
