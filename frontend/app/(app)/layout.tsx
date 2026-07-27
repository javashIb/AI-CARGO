"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import {
  Boxes,
  Gauge,
  LineChart,
  LogOut,
  Map as MapIcon,
  Store,
} from "lucide-react";

import { LocaleSwitcher } from "@/components/ui/locale-switcher";
import { API_V1 } from "@/lib/api";
import { t } from "@/lib/i18n";
import { useAuth, useLocale } from "@/lib/store";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/dashboard", key: "nav.dashboard", Icon: Gauge },
  { href: "/loads", key: "nav.loads", Icon: Boxes },
  { href: "/map", key: "nav.map", Icon: MapIcon },
  { href: "/trade", key: "nav.trade", Icon: Store },
  { href: "/impact", key: "nav.impact", Icon: LineChart },
] as const;

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const locale = useLocale();
  const pathname = usePathname();
  const router = useRouter();
  const { user, hydrated, clear } = useAuth();

  // Send anonymous visitors to the login screen once session restore settles.
  useEffect(() => {
    if (hydrated && !user) router.replace("/login");
  }, [hydrated, user, router]);

  async function logout() {
    try {
      await fetch(`${API_V1}/auth/logout`, {
        method: "POST",
        credentials: "include",
      });
    } finally {
      clear();
      router.push("/");
    }
  }

  if (!hydrated || !user) {
    return (
      <div className="flex min-h-dvh items-center justify-center">
        <div className="skeleton h-8 w-32" />
      </div>
    );
  }

  return (
    <div className="flex min-h-dvh">
      {/* Desktop sidebar */}
      <aside className="sticky top-0 hidden h-dvh w-56 shrink-0 flex-col border-r border-border bg-card/30 px-3 py-5 lg:flex">
        <Link href="/" className="px-3 pb-6 text-lg font-semibold tracking-tight">
          YUKAI
        </Link>

        <nav className="flex flex-1 flex-col gap-0.5">
          {NAV.map(({ href, key, Icon }) => {
            const active = pathname === href || pathname.startsWith(`${href}/`);
            return (
              <Link
                key={href}
                href={href}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors",
                  active
                    ? "bg-secondary text-foreground"
                    : "text-muted-foreground hover:bg-secondary/60 hover:text-foreground",
                )}
              >
                <Icon className="size-4" />
                {t(locale, key)}
              </Link>
            );
          })}
        </nav>

        <div className="space-y-3 border-t border-border pt-4">
          <div className="px-3">
            <p className="truncate text-sm font-medium">{user.full_name}</p>
            <p className="truncate font-mono text-[10px] text-muted-foreground">
              {user.roles.join(" · ")}
            </p>
          </div>
          <div className="flex items-center justify-between px-1">
            <LocaleSwitcher />
            <button
              type="button"
              onClick={() => void logout()}
              title={t(locale, "nav.logout")}
              className="rounded-lg p-2 text-muted-foreground transition-colors hover:bg-secondary hover:text-foreground"
            >
              <LogOut className="size-4" />
            </button>
          </div>
        </div>
      </aside>

      <div className="min-w-0 flex-1">
        {/* Mobile top bar — judges will open this on a phone. */}
        <header className="sticky top-0 z-40 flex items-center justify-between border-b border-border bg-background/85 px-4 py-3 backdrop-blur lg:hidden">
          <Link href="/" className="text-base font-semibold tracking-tight">
            YUKAI
          </Link>
          <LocaleSwitcher />
        </header>

        <main className="min-w-0">{children}</main>

        {/* Mobile bottom nav */}
        <nav className="sticky bottom-0 z-40 flex border-t border-border bg-background/90 backdrop-blur lg:hidden">
          {NAV.map(({ href, key, Icon }) => {
            const active = pathname === href || pathname.startsWith(`${href}/`);
            return (
              <Link
                key={href}
                href={href}
                className={cn(
                  "flex flex-1 flex-col items-center gap-1 py-2.5 text-[10px] transition-colors",
                  active ? "text-primary" : "text-muted-foreground",
                )}
              >
                <Icon className="size-4" />
                {t(locale, key)}
              </Link>
            );
          })}
        </nav>
      </div>
    </div>
  );
}
