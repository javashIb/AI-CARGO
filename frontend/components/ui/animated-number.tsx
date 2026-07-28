"use client";

import { useEffect, useRef } from "react";

import { cn } from "@/lib/utils";

/**
 * A figure that counts up when it scrolls into view.
 *
 * Self-contained: requestAnimationFrame plus an IntersectionObserver, with no
 * dependency on GSAP's process-global ticker.
 *
 * Numbers are the hero of this product (CLAUDE.md §9), so the important
 * property is that the *final* value always lands. Browsers throttle or
 * suspend rAF in background tabs, which would otherwise leave a headline stat
 * frozen at zero the moment someone switches away and back. A settle timer
 * writes the true value regardless of whether a single frame ever ran.
 *
 * Tabular figures stop the layout jittering as digits change, and the final
 * value is written immediately under reduced motion.
 */
export function AnimatedNumber({
  value,
  decimals = 0,
  duration = 1400,
  prefix = "",
  suffix = "",
  className,
  separator = " ",
}: {
  value: number;
  decimals?: number;
  /** Milliseconds. */
  duration?: number;
  prefix?: string;
  suffix?: string;
  className?: string;
  separator?: string;
}) {
  const ref = useRef<HTMLSpanElement | null>(null);

  useEffect(() => {
    const element = ref.current;
    if (!element) return;

    const format = (raw: number): string => {
      const fixed = raw.toFixed(decimals);
      const [whole = "0", fraction] = fixed.split(".");
      const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, separator);
      return `${prefix}${fraction ? `${grouped}.${fraction}` : grouped}${suffix}`;
    };

    const target = Number.isFinite(value) ? value : 0;

    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      element.textContent = format(target);
      return;
    }

    let frame = 0;
    let started = 0;
    let done = false;

    // Ease-out cubic: quick off the mark, gentle landing.
    const ease = (t: number) => 1 - Math.pow(1 - t, 3);

    const settle = () => {
      done = true;
      cancelAnimationFrame(frame);
      element.textContent = format(target);
    };

    const step = (now: number) => {
      if (done) return;
      if (!started) started = now;
      const progress = Math.min((now - started) / duration, 1);
      element.textContent = format(target * ease(progress));
      if (progress < 1) frame = requestAnimationFrame(step);
      else done = true;
    };

    const start = () => {
      cancelAnimationFrame(frame);
      started = 0;
      frame = requestAnimationFrame(step);
    };

    element.textContent = format(0);

    // Above-the-fold figures animate as soon as they are seen; the observer
    // covers the rest.
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            start();
            observer.disconnect();
          }
        }
      },
      { threshold: 0.1 },
    );
    observer.observe(element);

    // Safety net: whatever happened to rAF, the real figure is on screen by now.
    const settleTimer = window.setTimeout(settle, duration + 600);

    return () => {
      observer.disconnect();
      window.clearTimeout(settleTimer);
      cancelAnimationFrame(frame);
    };
  }, [value, decimals, duration, prefix, suffix, separator]);

  return (
    <span ref={ref} className={cn("num", className)}>
      {prefix}0{suffix}
    </span>
  );
}
