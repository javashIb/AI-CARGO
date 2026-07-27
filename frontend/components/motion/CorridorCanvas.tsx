"use client";

import { useEffect, useRef, type MutableRefObject } from "react";
import * as THREE from "three";

import { CITIES, CORRIDORS, PRIMARY_CITIES, projectCities } from "@/lib/geo-uz";

/**
 * The hero visual: Uzbekistan's freight network as points and lines, with
 * trucks flowing along the corridors.
 *
 * The visual *is* the argument. Amber particles are trucks running empty;
 * emerald ones are carrying freight. `progressRef` (0→1, driven by scroll)
 * converts amber to emerald, so scrolling the page literally performs the
 * thing the product does.
 *
 * Deliberately minimal geometry — points, lines and a procedurally generated
 * sprite. No models, no textures, no external assets, so it stays inside the
 * two-second landing-page budget and needs no network fetch.
 */

const PARTICLES_PER_CORRIDOR = 9;
const CITY_COLOR = new THREE.Color("#fafafa"); // zinc-50
const LANE_COLOR = new THREE.Color("#3f3f46"); // zinc-700 — secondary lanes
const LANE_PRIMARY = new THREE.Color("#71717a"); // zinc-500 — main corridors
const EMPTY_COLOR = new THREE.Color("#f87171"); // red-400 — wasted kilometres
const LOADED_COLOR = new THREE.Color("#34d399"); // emerald-400 — earning

interface Particle {
  from: THREE.Vector2;
  to: THREE.Vector2;
  t: number;
  speed: number;
  /** Stable 0–1 rank; converts to loaded once progress passes it. */
  rank: number;
}

/** A soft round dot, drawn once into a canvas so we ship no image asset. */
function makeDotTexture(): THREE.Texture {
  const size = 64;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext("2d");
  if (context) {
    const gradient = context.createRadialGradient(
      size / 2, size / 2, 0, size / 2, size / 2, size / 2,
    );
    gradient.addColorStop(0, "rgba(255,255,255,1)");
    gradient.addColorStop(0.35, "rgba(255,255,255,0.9)");
    gradient.addColorStop(1, "rgba(255,255,255,0)");
    context.fillStyle = gradient;
    context.fillRect(0, 0, size, size);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.needsUpdate = true;
  return texture;
}

export function CorridorCanvas({
  progressRef,
  className,
}: {
  /** 0 = every truck empty, 1 = every truck matched. Updated by ScrollTrigger. */
  progressRef: MutableRefObject<number>;
  className?: string;
}) {
  const mountRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      // No WebGL (old device, blocked context). The page must still work —
      // the hero simply stays empty rather than throwing.
      return;
    }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(mount.clientWidth, mount.clientHeight);
    mount.appendChild(renderer.domElement);

    const scene = new THREE.Scene();

    const frustum = 1.25;
    let aspect = mount.clientWidth / Math.max(mount.clientHeight, 1);
    const camera = new THREE.OrthographicCamera(
      -frustum * aspect, frustum * aspect, frustum, -frustum, 0.1, 100,
    );
    camera.position.z = 10;

    const projected = projectCities(1.75, 0.95);

    // --- cities -------------------------------------------------------------
    const cityNames = Object.keys(CITIES);
    const cityPositions = new Float32Array(cityNames.length * 3);
    const citySizes = new Float32Array(cityNames.length);
    cityNames.forEach((name, index) => {
      const point = projected[name];
      if (!point) return;
      cityPositions[index * 3] = point.x;
      cityPositions[index * 3 + 1] = point.y;
      cityPositions[index * 3 + 2] = 0;
      citySizes[index] = PRIMARY_CITIES.has(name) ? 1 : 0.55;
    });

    const cityGeometry = new THREE.BufferGeometry();
    cityGeometry.setAttribute("position", new THREE.BufferAttribute(cityPositions, 3));

    const dot = makeDotTexture();
    const cityMaterial = new THREE.PointsMaterial({
      // Pixel-sized, not world-sized: under an orthographic camera the default
      // sizeAttenuation divides by view depth and collapses points to nothing.
      size: 9,
      sizeAttenuation: false,
      map: dot,
      color: CITY_COLOR,
      transparent: true,
      opacity: 0.9,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const cityPoints = new THREE.Points(cityGeometry, cityMaterial);
    scene.add(cityPoints);

    // --- corridors ----------------------------------------------------------
    const lanePositions: number[] = [];
    const laneColors: number[] = [];
    const particles: Particle[] = [];

    CORRIDORS.forEach(([fromName, toName], corridorIndex) => {
      const from = projected[fromName];
      const to = projected[toName];
      if (!from || !to) return;

      const isPrimary = corridorIndex < 7;
      const color = isPrimary ? LANE_PRIMARY : LANE_COLOR;

      lanePositions.push(from.x, from.y, -0.01, to.x, to.y, -0.01);
      laneColors.push(color.r, color.g, color.b, color.r, color.g, color.b);

      const a = new THREE.Vector2(from.x, from.y);
      const b = new THREE.Vector2(to.x, to.y);
      const count = isPrimary ? PARTICLES_PER_CORRIDOR : Math.ceil(PARTICLES_PER_CORRIDOR / 2);

      for (let i = 0; i < count; i += 1) {
        // Half the traffic runs each way, so the network reads as circulation
        // rather than a one-directional flow.
        const forward = i % 2 === 0;
        particles.push({
          from: forward ? a : b,
          to: forward ? b : a,
          t: i / count + Math.random() * 0.05,
          speed: 0.045 + Math.random() * 0.05,
          rank: Math.random(),
        });
      }
    });

    const laneGeometry = new THREE.BufferGeometry();
    laneGeometry.setAttribute(
      "position", new THREE.Float32BufferAttribute(lanePositions, 3),
    );
    laneGeometry.setAttribute("color", new THREE.Float32BufferAttribute(laneColors, 3));
    const laneMaterial = new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0.9,
    });
    const lanes = new THREE.LineSegments(laneGeometry, laneMaterial);
    scene.add(lanes);

    // --- trucks -------------------------------------------------------------
    const truckPositions = new Float32Array(particles.length * 3);
    const truckColors = new Float32Array(particles.length * 3);
    const truckGeometry = new THREE.BufferGeometry();
    truckGeometry.setAttribute("position", new THREE.BufferAttribute(truckPositions, 3));
    truckGeometry.setAttribute("color", new THREE.BufferAttribute(truckColors, 3));

    const truckMaterial = new THREE.PointsMaterial({
      size: 7,
      sizeAttenuation: false,
      map: dot,
      vertexColors: true,
      transparent: true,
      opacity: 1,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const trucks = new THREE.Points(truckGeometry, truckMaterial);
    scene.add(trucks);

    // --- interaction --------------------------------------------------------
    const pointer = { x: 0, y: 0 };
    const target = { x: 0, y: 0 };
    const onPointerMove = (event: PointerEvent) => {
      const rect = mount.getBoundingClientRect();
      target.x = ((event.clientX - rect.left) / rect.width - 0.5) * 2;
      target.y = ((event.clientY - rect.top) / rect.height - 0.5) * 2;
    };
    window.addEventListener("pointermove", onPointerMove, { passive: true });

    const onResize = () => {
      const width = mount.clientWidth;
      const height = Math.max(mount.clientHeight, 1);
      aspect = width / height;
      camera.left = -frustum * aspect;
      camera.right = frustum * aspect;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
    };
    const observer = new ResizeObserver(onResize);
    observer.observe(mount);

    // --- loop ---------------------------------------------------------------
    const scratch = new THREE.Color();
    let frame = 0;
    let last = performance.now();

    const render = (now: number) => {
      frame = requestAnimationFrame(render);
      const delta = Math.min((now - last) / 1000, 0.05);
      last = now;

      const progress = Math.max(0, Math.min(1, progressRef.current));

      for (let i = 0; i < particles.length; i += 1) {
        const particle = particles[i];
        if (!particle) continue;

        if (!reduced) {
          particle.t += particle.speed * delta;
          if (particle.t > 1) particle.t -= 1;
        }

        const x = particle.from.x + (particle.to.x - particle.from.x) * particle.t;
        const y = particle.from.y + (particle.to.y - particle.from.y) * particle.t;
        truckPositions[i * 3] = x;
        truckPositions[i * 3 + 1] = y;
        truckPositions[i * 3 + 2] = 0.01;

        // Rank below progress => this truck has been matched.
        const matched = particle.rank < progress;
        scratch.copy(matched ? LOADED_COLOR : EMPTY_COLOR);
        truckColors[i * 3] = scratch.r;
        truckColors[i * 3 + 1] = scratch.g;
        truckColors[i * 3 + 2] = scratch.b;
      }

      truckGeometry.attributes.position!.needsUpdate = true;
      truckGeometry.attributes.color!.needsUpdate = true;

      // Lag the pointer for a weighty, unhurried parallax.
      pointer.x += (target.x - pointer.x) * 0.04;
      pointer.y += (target.y - pointer.y) * 0.04;
      scene.rotation.y = pointer.x * 0.08;
      scene.rotation.x = -pointer.y * 0.05;

      renderer.render(scene, camera);
    };
    frame = requestAnimationFrame(render);

    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      window.removeEventListener("pointermove", onPointerMove);
      cityGeometry.dispose();
      laneGeometry.dispose();
      truckGeometry.dispose();
      cityMaterial.dispose();
      laneMaterial.dispose();
      truckMaterial.dispose();
      dot.dispose();
      renderer.dispose();
      if (renderer.domElement.parentNode === mount) {
        mount.removeChild(renderer.domElement);
      }
    };
  }, [progressRef]);

  return <div ref={mountRef} className={className} aria-hidden="true" />;
}

export default CorridorCanvas;
