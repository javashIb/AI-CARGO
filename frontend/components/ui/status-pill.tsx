import { cn } from "@/lib/utils";

const TONE: Record<string, string> = {
  ASSIGNED: "border-zinc-600 text-zinc-300",
  AT_PICKUP: "border-sky-400/50 bg-sky-400/10 text-sky-400",
  LOADED: "border-sky-400/50 bg-sky-400/10 text-sky-400",
  IN_TRANSIT: "border-primary/50 bg-primary/10 text-primary",
  AT_DROPOFF: "border-warn/50 bg-warn/10 text-warn",
  DELIVERED: "border-border bg-secondary text-muted-foreground",
  CANCELLED: "border-destructive/40 bg-destructive/10 text-destructive",
  OPEN: "border-primary/40 bg-primary/10 text-primary",
  MATCHED: "border-sky-400/40 bg-sky-400/10 text-sky-400",
};

/** Trip and load status, coloured consistently everywhere it appears. */
export function StatusPill({
  status,
  className,
}: {
  status: string;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "shrink-0 rounded-full border px-2.5 py-1 text-[10px] font-medium",
        TONE[status] ?? TONE.ASSIGNED,
        className,
      )}
    >
      {status.replace(/_/g, " ")}
    </span>
  );
}
