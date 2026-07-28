/**
 * Uzbek freight geography for the client.
 *
 * Mirrors `backend/app/seed/geo_uz.py` exactly — these are real city centres,
 * and the hero visual is only meaningful if they stay real.
 */

export type Coord = readonly [lat: number, lng: number];

export const CITIES: Record<string, Coord> = {
  Tashkent: [41.2995, 69.2401],
  Samarkand: [39.627, 66.975],
  Bukhara: [39.7747, 64.4286],
  Namangan: [40.9983, 71.6726],
  Andijan: [40.7821, 72.3442],
  Nukus: [42.4531, 59.6103],
  Fergana: [40.3842, 71.7843],
  Qarshi: [38.8606, 65.7847],
  Termez: [37.2242, 67.2783],
  Urgench: [41.55, 60.6333],
  Navoiy: [40.0844, 65.3792],
  Jizzakh: [40.1158, 67.8422],
  Guliston: [40.4897, 68.7842],
  Khiva: [41.3775, 60.3639],
};

export const CORRIDORS: ReadonlyArray<readonly [string, string]> = [
  ["Tashkent", "Samarkand"],
  ["Samarkand", "Bukhara"],
  ["Bukhara", "Urgench"],
  ["Urgench", "Nukus"],
  ["Tashkent", "Andijan"],
  ["Tashkent", "Qarshi"],
  ["Qarshi", "Termez"],
  // Secondary lanes — drawn dimmer, they give the network its density.
  ["Tashkent", "Jizzakh"],
  ["Jizzakh", "Samarkand"],
  ["Namangan", "Andijan"],
  ["Andijan", "Fergana"],
  ["Bukhara", "Navoiy"],
  ["Navoiy", "Samarkand"],
  ["Urgench", "Khiva"],
  ["Tashkent", "Guliston"],
];

/** Cities that anchor the eye — rendered slightly larger. */
export const PRIMARY_CITIES = new Set([
  "Tashkent",
  "Samarkand",
  "Bukhara",
  "Nukus",
  "Andijan",
]);

/** Great-circle → road multiplier. Must match `ROAD_FACTOR` in the backend. */
export const ROAD_FACTOR = 1.32;

const EARTH_RADIUS_KM = 6371.0088;

/** Great-circle distance between two (lat, lng) points, in kilometres. */
export function haversineKm(a: Coord, b: Coord): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dPhi = toRad(b[0] - a[0]);
  const dLambda = toRad(b[1] - a[1]);
  const h =
    Math.sin(dPhi / 2) ** 2 +
    Math.cos(toRad(a[0])) * Math.cos(toRad(b[0])) * Math.sin(dLambda / 2) ** 2;
  return 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(Math.min(1, h)));
}

/** Estimated driving distance. The server recomputes this authoritatively. */
export function roadKm(a: Coord, b: Coord): number {
  return haversineKm(a, b) * ROAD_FACTOR;
}

export interface Projected {
  x: number;
  y: number;
}

/**
 * Equirectangular projection into a normalised box, aspect preserved.
 *
 * Uzbekistan spans ~37–43°N and ~56–73°E; at this latitude longitude degrees
 * are noticeably shorter than latitude degrees, so scaling by cos(lat) keeps
 * the country's shape recognisable instead of stretching it sideways.
 */
export function projectCities(width = 2, height = 1.1): Record<string, Projected> {
  const entries = Object.entries(CITIES);
  const meanLat =
    entries.reduce((sum, [, [lat]]) => sum + lat, 0) / entries.length;
  const lonScale = Math.cos((meanLat * Math.PI) / 180);

  const xs = entries.map(([, [, lng]]) => lng * lonScale);
  const ys = entries.map(([, [lat]]) => lat);

  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);

  const spanX = maxX - minX || 1;
  const spanY = maxY - minY || 1;
  const scale = Math.min(width / spanX, height / spanY);

  const result: Record<string, Projected> = {};
  for (const [name, [lat, lng]] of entries) {
    result[name] = {
      x: (lng * lonScale - (minX + maxX) / 2) * scale,
      y: (lat - (minY + maxY) / 2) * scale,
    };
  }
  return result;
}
