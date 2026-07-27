"use client";

import { useEffect } from "react";
import Lenis from "lenis";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

/**
 * Smooth scrolling, driven by Lenis and handed to GSAP's ticker.
 *
 * Two things matter here. Lenis must feed ScrollTrigger its position or every
 * scroll-linked animation lags a frame behind the content. And GSAP's own RAF
 * loop must drive Lenis rather than Lenis running a second loop, so the page
 * only ever has one animation frame in flight.
 *
 * Honours `prefers-reduced-motion`: when set, no smoothing is installed at all
 * and the browser's native scroll is left alone.
 */
export function SmoothScroll({ children }: { children: React.ReactNode }) {
  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) return;

    gsap.registerPlugin(ScrollTrigger);

    const lenis = new Lenis({
      duration: 1.1,
      // Gentle exponential ease-out — fast to respond, slow to settle.
      easing: (t: number) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      smoothWheel: true,
      // Touch devices already smooth-scroll natively; doubling up feels laggy.
      syncTouch: false,
    });

    lenis.on("scroll", ScrollTrigger.update);

    const raf = (time: number) => {
      lenis.raf(time * 1000);
    };
    gsap.ticker.add(raf);
    gsap.ticker.lagSmoothing(0);

    ScrollTrigger.refresh();

    return () => {
      gsap.ticker.remove(raf);
      lenis.destroy();
      ScrollTrigger.getAll().forEach((trigger) => trigger.kill());
    };
  }, []);

  return <>{children}</>;
}
