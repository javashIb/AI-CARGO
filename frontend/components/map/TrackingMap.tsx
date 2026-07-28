"use client";

import { useEffect, useRef } from "react";
import maplibregl, { type GeoJSONSource, type Map as MapLibreMap } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

import type { GeoPoint, TrailPoint } from "@/lib/types";

/**
 * Where this particular truck is, right now.
 *
 * Three layers of meaning, in the order a cargo owner reads them: the planned
 * route, the path the truck has actually taken (its GPS breadcrumbs), and the
 * live position. The gap between the planned line and the actual trail is the
 * thing worth seeing — a straight line between two pins would hide it.
 */
export function TrackingMap({
  pickup,
  dropoff,
  vehicle,
  trail,
  pickupCity,
  dropoffCity,
  className,
}: {
  pickup: GeoPoint | null;
  dropoff: GeoPoint | null;
  vehicle: GeoPoint | null;
  trail: TrailPoint[];
  pickupCity: string;
  dropoffCity: string;
  className?: string;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const markerRef = useRef<maplibregl.Marker | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || mapRef.current || !pickup || !dropoff) return;

    let map: MapLibreMap;
    try {
      map = new maplibregl.Map({
        container,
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
        bounds: [
          [Math.min(pickup.lng, dropoff.lng), Math.min(pickup.lat, dropoff.lat)],
          [Math.max(pickup.lng, dropoff.lng), Math.max(pickup.lat, dropoff.lat)],
        ],
        fitBoundsOptions: { padding: 70 },
      });
    } catch {
      // No WebGL — the page keeps its timeline and figures.
      return;
    }

    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
    map.addControl(new maplibregl.AttributionControl({ compact: true }), "bottom-left");

    map.on("load", () => {
      map.addSource("planned", {
        type: "geojson",
        data: {
          type: "Feature",
          properties: {},
          geometry: {
            type: "LineString",
            coordinates: [
              [pickup.lng, pickup.lat],
              [dropoff.lng, dropoff.lat],
            ],
          },
        },
      });
      map.addLayer({
        id: "planned",
        type: "line",
        source: "planned",
        paint: {
          "line-color": "#38bdf8",
          "line-width": 2,
          "line-dasharray": [2, 2],
          "line-opacity": 0.55,
        },
      });

      map.addSource("trail", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
      });
      map.addLayer({
        id: "trail",
        type: "line",
        source: "trail",
        layout: { "line-cap": "round", "line-join": "round" },
        paint: { "line-color": "#34d399", "line-width": 3 },
      });

      for (const [id, point, color, label] of [
        ["pickup", pickup, "#38bdf8", pickupCity],
        ["dropoff", dropoff, "#34d399", dropoffCity],
      ] as const) {
        const element = document.createElement("div");
        element.className =
          "rounded-full border-2 bg-background px-0 py-0 shadow-lg";
        element.style.width = "14px";
        element.style.height = "14px";
        element.style.borderColor = color;
        new maplibregl.Marker({ element })
          .setLngLat([point.lng, point.lat])
          .setPopup(new maplibregl.Popup({ offset: 14 }).setText(label))
          .addTo(map);
        void id;
      }
    });

    mapRef.current = map;
    return () => {
      markerRef.current?.remove();
      markerRef.current = null;
      map.remove();
      mapRef.current = null;
    };
  }, [pickup, dropoff, pickupCity, dropoffCity]);

  // Trail and live marker update independently of map construction.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded()) return;

    const source = map.getSource("trail") as GeoJSONSource | undefined;
    if (source && trail.length > 1) {
      source.setData({
        type: "Feature",
        properties: {},
        geometry: {
          type: "LineString",
          coordinates: trail.map((point) => [point.lng, point.lat]),
        },
      });
    }
  }, [trail]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !vehicle) return;

    if (!markerRef.current) {
      const element = document.createElement("div");
      element.style.cssText =
        "width:18px;height:18px;border-radius:9999px;background:#fbbf24;" +
        "border:3px solid #09090b;box-shadow:0 0 0 4px rgba(251,191,36,0.25)";
      markerRef.current = new maplibregl.Marker({ element })
        .setLngLat([vehicle.lng, vehicle.lat])
        .addTo(map);
    } else {
      markerRef.current.setLngLat([vehicle.lng, vehicle.lat]);
    }
  }, [vehicle]);

  return <div ref={containerRef} className={className} />;
}

export default TrackingMap;
