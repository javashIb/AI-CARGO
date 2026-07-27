"use client";

import { LOCALES, LOCALE_LABELS, type Locale } from "@/lib/i18n";
import { useUi } from "@/lib/store";
import { cn } from "@/lib/utils";

/** UZ / RU / EN toggle. Three buttons, no dropdown — one click on stage. */
export function LocaleSwitcher({ className }: { className?: string }) {
  const locale = useUi((state) => state.locale);
  const setLocale = useUi((state) => state.setLocale);

  return (
    <div
      className={cn(
        "inline-flex items-center gap-0.5 rounded-full border border-border bg-card/60 p-0.5 backdrop-blur",
        className,
      )}
      role="group"
      aria-label="Language"
    >
      {LOCALES.map((code: Locale) => (
        <button
          key={code}
          type="button"
          onClick={() => setLocale(code)}
          aria-pressed={locale === code}
          title={LOCALE_LABELS[code]}
          className={cn(
            "rounded-full px-2.5 py-1 text-[11px] font-medium uppercase tracking-wider transition-colors",
            locale === code
              ? "bg-foreground text-background"
              : "text-muted-foreground hover:text-foreground",
          )}
        >
          {code}
        </button>
      ))}
    </div>
  );
}
