"use client";

import { useEffect, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

import { cn } from "@/lib/utils";

/**
 * A figure that counts up when it scrolls into view.
 *
 * Numbers are the hero of this product (CLAUDE.md §9), so they get tabular
 * figures to stop the layout jittering as digits change, and the final value is
 * written immediately under reduced motion.
 */
export function AnimatedNumber({
  value,
  decimals = 0,
  duration = 1.6,
  prefix = "",
  suffix = "",
  className,
  separator = " ",
}: {
  value: number;
  decimals?: number;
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

    if (
      !Number.isFinite(value) ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      element.textContent = format(Number.isFinite(value) ? value : 0);
      return;
    }

    gsap.registerPlugin(ScrollTrigger);
    const counter = { current: 0 };
    element.textContent = format(0);

    const context = gsap.context(() => {
      gsap.to(counter, {
        current: value,
        duration,
        ease: "power2.out",
        scrollTrigger: { trigger: element, start: "top 92%", once: true },
        onUpdate: () => {
          element.textContent = format(counter.current);
        },
      });
    }, element);

    return () => context.revert();
  }, [value, decimals, duration, prefix, suffix, separator]);

  return (
    <span ref={ref} className={cn("num", className)}>
      {prefix}0{suffix}
    </span>
  );
}
