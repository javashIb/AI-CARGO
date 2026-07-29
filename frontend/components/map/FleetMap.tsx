"use client";

import { useEffect, useRef, useState } from "react";
import maplibregl, { type GeoJSONSource, type Map as MapLibreMap } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

import { wsUrl } from "@/lib/api";
import type { VehicleItem } from "@/lib/types";

/**
 * Operations view of the whole fleet.
 *
 * CARTO's dark raster tiles are used directly rather than a hosted style, so
 * the map needs no API key and nothing can expire between now and the pitch
 * (CLAUDE.md §2).
 *
 * Positions arrive over the fleet websocket and are interpolated toward their
 * new coordinates rather than snapped, because trucks teleporting across the
 * map reads as a refresh loop, not live tracking.
 */

const UZBEKISTAN_CENTER: [number, number] = [64.6, 41.0];

const STATUS_COLORS: Record<string, string> = {
  AVAILABLE: "#34d399",
  EN_ROUTE: "#38bdf8",
  RETURNING_EMPTY: "#fbbf24",
  MAINTENANCE: "#a78bfa",
  OFFLINE: "#52525b",
};

/** Metres per animation frame budget — how fast a marker slides to its target. */
const INTERPOLATION_RATE = 0.06;

interface Tracked {
  vehicle: VehicleItem;
  lng: number;
  lat: number;
  targetLng: number;
  targetLat: number;
}

function toFeatureCollection(tracked: Map<string, Tracked>): GeoJSON.FeatureCollection {
  return {
    type: "FeatureCollection",
    features: [...tracked.values()].map((entry) => ({
      type: "Feature",
      geometry: { type: "Point", coordinates: [entry.lng, entry.lat] },
      properties: {
        id: entry.vehicle.id,
        status: entry.vehicle.status,
        plate: entry.vehicle.plate_number,
        color: STATUS_COLORS[entry.vehicle.status] ?? "#52525b",
      },
    })),
  };
}

export function FleetMap({
  vehicles,
  showHeatmap,
  onSelect,
  onLiveChange,
  className,
}: {
  vehicles: VehicleItem[];
  showHeatmap: boolean;
  onSelect: (vehicle: VehicleItem | null) => void;
  /** Reports whether the realtime socket is carrying positions. Hosts without
   *  websocket support (serverless) never connect, and the page falls back to
   *  stepping the fleet over REST instead. */
  onLiveChange?: (live: boolean) => void;
  className?: string;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const trackedRef = useRef<Map<string, Tracked>>(new Map());
  const [ready, setReady] = useState(false);

  // --- map init -----------------------------------------------------------
  useEffect(() => {
    const container = containerRef.current;
    if (!container || mapRef.current) return;

    const map = new maplibregl.Map({
      container,
      center: UZBEKISTAN_CENTER,
      zoom: 5.1,
      attributionControl: false,
      style: {
        version: 8,
        sources: {
          carto: {
            type: "raster",
            tiles: [
              "https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png",
              "https://b.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png",
              "https://c.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png",
            ],
            tileSize: 256,
            attribution: "© OpenStreetMap contributors © CARTO",
          },
        },
        layers: [{ id: "carto", type: "raster", source: "carto" }],
      },
    });

    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
    map.addControl(new maplibregl.AttributionControl({ compact: true }), "bottom-left");

    map.on("load", () => {
      map.addSource("vehicles", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
        cluster: true,
        // Only cluster once the view is genuinely crowded (CLAUDE.md §P9).
        clusterMaxZoom: 7,
        clusterMinPoints: 50,
        clusterRadius: 44,
      });

      map.addSource("empty-heat", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
      });

      map.addLayer({
        id: "heat",
        type: "heatmap",
        source: "empty-heat",
        layout: { visibility: "none" },
        paint: {
          "heatmap-radius": 38,
          "heatmap-opacity": 0.65,
          "heatmap-color": [
            "interpolate", ["linear"], ["heatmap-density"],
            0, "rgba(0,0,0,0)",
            0.3, "rgba(251,191,36,0.35)",
            0.7, "rgba(249,115,22,0.6)",
            1, "rgba(239,68,68,0.85)",
          ],
        },
      });

      map.addLayer({
        id: "clusters",
        type: "circle",
        source: "vehicles",
        filter: ["has", "point_count"],
        paint: {
          "circle-color": "#18181b",
          "circle-stroke-color": "#3f3f46",
          "circle-stroke-width": 1.5,
          "circle-radius": ["step", ["get", "point_count"], 16, 20, 22, 60, 28],
        },
      });
      map.addLayer({
        id: "cluster-count",
        type: "symbol",
        source: "vehicles",
        filter: ["has", "point_count"],
        layout: {
          "text-field": ["get", "point_count_abbreviated"],
          "text-size": 12,
        },
        paint: { "text-color": "#e4e4e7" },
      });

      map.addLayer({
        id: "vehicle-glow",
        type: "circle",
        source: "vehicles",
        filter: ["!", ["has", "point_count"]],
        paint: {
          "circle-color": ["get", "color"],
          "circle-radius": 11,
          "circle-opacity": 0.18,
        },
      });
      map.addLayer({
        id: "vehicle-dot",
        type: "circle",
        source: "vehicles",
        filter: ["!", ["has", "point_count"]],
        paint: {
          "circle-color": ["get", "color"],
          "circle-radius": 5,
          "circle-stroke-color": "#09090b",
          "circle-stroke-width": 1.5,
        },
      });

      map.on("click", "vehicle-dot", (event) => {
        const id = event.features?.[0]?.properties?.id as string | undefined;
        const entry = id ? trackedRef.current.get(id) : undefined;
        onSelect(entry?.vehicle ?? null);
      });
      map.on("click", "clusters", (event) => {
        const feature = event.features?.[0];
        if (!feature) return;
        map.easeTo({
          center: (feature.geometry as GeoJSON.Point).coordinates as [number, number],
          zoom: map.getZoom() + 2,
        });
      });
      for (const layer of ["vehicle-dot", "clusters"]) {
        map.on("mouseenter", layer, () => {
          map.getCanvas().style.cursor = "pointer";
        });
        map.on("mouseleave", layer, () => {
          map.getCanvas().style.cursor = "";
        });
      }

      setReady(true);
    });

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [onSelect]);

  // --- seed tracked positions from the REST snapshot ----------------------
  useEffect(() => {
    const next = new Map<string, Tracked>();
    for (const vehicle of vehicles) {
      if (!vehicle.location) continue;
      const existing = trackedRef.current.get(vehicle.id);
      next.set(vehicle.id, {
        vehicle,
        // Keep the on-screen position if we already had one, so a background
        // refetch does not undo an in-flight animation.
        lng: existing?.lng ?? vehicle.location.lng,
        lat: existing?.lat ?? vehicle.location.lat,
        targetLng: vehicle.location.lng,
        targetLat: vehicle.location.lat,
      });
    }
    trackedRef.current = next;

    const map = mapRef.current;
    if (!ready || !map) return;
    (map.getSource("vehicles") as GeoJSONSource | undefined)?.setData(
      toFeatureCollection(next),
    );
  }, [vehicles, ready]);

  // --- heatmap of where empty trucks cluster ------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;

    map.setLayoutProperty("heat", "visibility", showHeatmap ? "visible" : "none");
    if (!showHeatmap) return;

    (map.getSource("empty-heat") as GeoJSONSource | undefined)?.setData({
      type: "FeatureCollection",
      features: [...trackedRef.current.values()]
        .filter((entry) => entry.vehicle.status === "RETURNING_EMPTY")
        .map((entry) => ({
          type: "Feature",
          geometry: { type: "Point", coordinates: [entry.lng, entry.lat] },
          properties: {},
        })),
    });
  }, [showHeatmap, vehicles, ready]);

  // --- live positions over the websocket ----------------------------------
  useEffect(() => {
    if (!ready) return;

    const url = wsUrl("/api/v1/ws/fleet");
    if (!url) return;
    let socket: WebSocket | null = null;
    let closed = false;

    try {
      socket = new WebSocket(url);
    } catch {
      // Realtime is an enhancement; the REST snapshot already populated the map.
      onLiveChange?.(false);
      return;
    }

    socket.onopen = () => onLiveChange?.(true);
    socket.onerror = () => onLiveChange?.(false);
    socket.onclose = () => {
      if (!closed) onLiveChange?.(false);
    };

    socket.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data as string) as {
          type: string;
          vehicle_id?: string;
          lat?: number;
          lng?: number;
        };
        if (message.type !== "position" || !message.vehicle_id) return;
        const entry = trackedRef.current.get(message.vehicle_id);
        if (entry && message.lat !== undefined && message.lng !== undefined) {
          entry.targetLat = message.lat;
          entry.targetLng = message.lng;
        }
      } catch {
        /* malformed frame — ignore rather than kill the socket */
      }
    };

    return () => {
      closed = true;
      socket?.close();
    };
  }, [ready, onLiveChange]);

  // --- interpolate markers toward their targets ---------------------------
  useEffect(() => {
    if (!ready) return;
    let frame = 0;

    const step = () => {
      frame = requestAnimationFrame(step);
      const map = mapRef.current;
      if (!map) return;

      let moved = false;
      for (const entry of trackedRef.current.values()) {
        const dLng = entry.targetLng - entry.lng;
        const dLat = entry.targetLat - entry.lat;
        if (Math.abs(dLng) < 1e-6 && Math.abs(dLat) < 1e-6) continue;
        entry.lng += dLng * INTERPOLATION_RATE;
        entry.lat += dLat * INTERPOLATION_RATE;
        moved = true;
      }

      if (moved) {
        (map.getSource("vehicles") as GeoJSONSource | undefined)?.setData(
          toFeatureCollection(trackedRef.current),
        );
      }
    };

    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [ready]);

  return <div ref={containerRef} className={className} />;
}

export default FleetMap;
