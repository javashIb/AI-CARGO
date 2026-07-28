"use client";

import { useEffect } from "react";
import { RotateCw } from "lucide-react";

/**
 * Route-level error boundary (P14).
 *
 * A judge must never see a stack trace. The message is deliberately short and
 * the retry is one click; the detail goes to the console for us, not the room.
 */
export default function AppError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("route error:", error);
  }, [error]);

  return (
    <div className="flex min-h-[60dvh] flex-col items-center justify-center px-6 text-center">
      <div className="size-12 rounded-full border border-border bg-card" />
      <h2 className="mt-5 text-lg font-medium">Nimadir noto&apos;g&apos;ri ketdi</h2>
      <p className="mt-2 max-w-sm text-sm text-muted-foreground">
        Ma&apos;lumotlarni yuklashda xatolik yuz berdi. Qayta urinib ko&apos;ring.
      </p>
      <button
        type="button"
        onClick={reset}
        className="mt-6 inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground"
      >
        <RotateCw className="size-4" />
        Qayta urinish
      </button>
    </div>
  );
}
