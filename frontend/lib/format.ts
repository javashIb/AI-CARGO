/**
 * Display formatting (CLAUDE.md §4, §9).
 *
 * Money is UZS, rendered with space separators and the `so'm` suffix —
 * never `$`, never a decimal.
 */

const NBSP = " ";

/** 12400000 -> "12 400 000 so'm" */
export function formatUZS(amount: number | string, options?: { suffix?: boolean }): string {
  const value = typeof amount === "string" ? Number(amount) : amount;
  if (!Number.isFinite(value)) return "—";
  const grouped = Math.round(value)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, NBSP);
  return options?.suffix === false ? grouped : `${grouped}${NBSP}so'm`;
}

/** Compact money for dense tables: 12400000 -> "12.4 mln so'm" */
export function formatUZSCompact(amount: number | string): string {
  const value = typeof amount === "string" ? Number(amount) : amount;
  if (!Number.isFinite(value)) return "—";
  if (Math.abs(value) >= 1_000_000_000) return `${(value / 1_000_000_000).toFixed(1)}${NBSP}mlrd${NBSP}so'm`;
  if (Math.abs(value) >= 1_000_000) return `${(value / 1_000_000).toFixed(1)}${NBSP}mln${NBSP}so'm`;
  if (Math.abs(value) >= 1_000) return `${(value / 1_000).toFixed(0)}${NBSP}ming${NBSP}so'm`;
  return formatUZS(value);
}

/** 421.7 -> "422 km" (distances are whole kilometres on screen). */
export function formatKm(km: number | string, digits = 0): string {
  const value = typeof km === "string" ? Number(km) : km;
  if (!Number.isFinite(value)) return "—";
  return `${value.toFixed(digits).replace(/\B(?=(\d{3})+(?!\d))/g, NBSP)}${NBSP}km`;
}

/** 18000 -> "18 t" for anything at or above a tonne, otherwise "850 kg". */
export function formatWeight(kg: number | string): string {
  const value = typeof kg === "string" ? Number(kg) : kg;
  if (!Number.isFinite(value)) return "—";
  if (value >= 1000) {
    const tonnes = value / 1000;
    return `${Number.isInteger(tonnes) ? tonnes : tonnes.toFixed(1)}${NBSP}t`;
  }
  return `${Math.round(value)}${NBSP}kg`;
}

/** 0.8342 -> "83%" */
export function formatPercent(ratio: number, digits = 0): string {
  if (!Number.isFinite(ratio)) return "—";
  return `${(ratio * 100).toFixed(digits)}%`;
}

/** Score in [0,1] -> a percentage width string for the score bars. */
export function scoreWidth(score: number): string {
  return `${Math.max(0, Math.min(1, score)) * 100}%`;
}

const TASHKENT_TZ = "Asia/Tashkent";

/**
 * Timestamps are stored UTC and always displayed in Tashkent local time.
 *
 * Numeric months, deliberately. `Intl` renders short month names for the `uz`
 * locale as "M07", which looked like a bug on screen; `28.07 23:36` is
 * unambiguous in all three languages and fits a dense operational table.
 */
function tashkentParts(iso: string): Record<string, string> | null {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return null;

  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: TASHKENT_TZ,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(date);

  return Object.fromEntries(
    parts.filter((part) => part.type !== "literal").map((part) => [part.type, part.value]),
  );
}

export function formatDateTime(iso: string): string {
  const p = tashkentParts(iso);
  if (!p) return "—";
  return `${p.day}.${p.month} ${p.hour}:${p.minute}`;
}

export function formatDate(iso: string): string {
  const p = tashkentParts(iso);
  if (!p) return "—";
  return `${p.day}.${p.month}.${p.year}`;
}

/** "2 soat 15 daq" style duration for ETAs. */
export function formatDuration(hours: number): string {
  if (!Number.isFinite(hours) || hours < 0) return "—";
  const whole = Math.floor(hours);
  const minutes = Math.round((hours - whole) * 60);
  if (whole === 0) return `${minutes}${NBSP}daq`;
  if (minutes === 0) return `${whole}${NBSP}soat`;
  return `${whole}${NBSP}soat${NBSP}${minutes}${NBSP}daq`;
}
