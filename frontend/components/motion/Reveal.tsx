"use client";

import { useEffect, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

import { cn } from "@/lib/utils";

type Direction = "up" | "left" | "right" | "none";

const OFFSETS: Record<Direction, { x: number; y: number }> = {
  up: { x: 0, y: 28 },
  left: { x: -28, y: 0 },
  right: { x: 28, y: 0 },
  none: { x: 0, y: 0 },
};

/**
 * Fade-and-lift a block as it enters the viewport.
 *
 * `stagger` treats the element's direct children as a sequence, which is how
 * the stat rows and the three-layer cards animate in one after another.
 *
 * Under `prefers-reduced-motion` the content is simply shown — never hidden,
 * because an animation that fails to run must not leave a blank page.
 */
export function Reveal({
  children,
  className,
  direction = "up",
  delay = 0,
  stagger = 0,
  duration = 0.85,
  start = "top 85%",
  as: Tag = "div",
}: {
  children: React.ReactNode;
  className?: string;
  direction?: Direction;
  delay?: number;
  stagger?: number;
  duration?: number;
  start?: string;
  as?: "div" | "section" | "header" | "ul" | "li";
}) {
  const ref = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const element = ref.current;
    if (!element) return;

    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      gsap.set(element, { opacity: 1, x: 0, y: 0 });
      return;
    }

    gsap.registerPlugin(ScrollTrigger);
    const offset = OFFSETS[direction];
    const targets = stagger > 0 ? Array.from(element.children) : [element];

    const context = gsap.context(() => {
      gsap.fromTo(
        targets,
        { opacity: 0, x: offset.x, y: offset.y },
        {
          opacity: 1,
          x: 0,
          y: 0,
          duration,
          delay,
          stagger,
          ease: "power3.out",
          scrollTrigger: { trigger: element, start, once: true },
        },
      );
    }, element);

    return () => context.revert();
  }, [direction, delay, stagger, duration, start]);

  return (
    <Tag
      ref={ref as never}
      className={cn(className)}
      // Start hidden only for the JS path; `Reveal` always resolves to visible.
      style={{ opacity: stagger > 0 ? 1 : 0 }}
    >
      {children}
    </Tag>
  );
}
