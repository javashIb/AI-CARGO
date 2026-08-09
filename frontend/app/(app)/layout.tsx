"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo } from "react";
import {
  Boxes,
  Gauge,
  LineChart,
  LogOut,
  Map as MapIcon,
  Radar,
  ShieldCheck,
  Store,
  Truck,
} from "lucide-react";

import { LocaleSwitcher } from "@/components/ui/locale-switcher";
import { RoleSwitcher } from "@/components/ui/role-switcher";
import { API_V1 } from "@/lib/api";
import { t } from "@/lib/i18n";
import { ROLE_LABEL, navFor, primaryRole, type NavIcon } from "@/lib/roles";
import { useAuth, useLocale } from "@/lib/store";
import { cn } from "@/lib/utils";

const ICONS: Record<NavIcon, typeof Gauge> = {
  dashboard: Gauge,
  loads: Boxes,
  jobs: Truck,
  tracking: Radar,
  map: MapIcon,
  trade: Store,
  impact: LineChart,
  verify: ShieldCheck,
};

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const locale = useLocale();
  const pathname = usePathname();
  const router = useRouter();
  const { user, hydrated, clear } = useAuth();

  const role = useMemo(() => (user ? primaryRole(user.roles) : null), [user]);
  const nav = useMemo(() => (role ? navFor(role) : []), [role]);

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

  if (!hydrated || !user || !role) {
    return (
      <div className="flex min-h-dvh items-center justify-center">
        <div className="skeleton h-8 w-32" />
      </div>
    );
  }

  const isActive = (href: string) =>
    pathname === href || pathname.startsWith(`${href}/`);

  return (
    <div className="flex min-h-dvh">
      <aside className="sticky top-0 hidden h-dvh w-56 shrink-0 flex-col border-r border-border bg-card/30 px-3 py-5 lg:flex">
        <Link href="/" className="px-3 pb-1 text-lg font-semibold tracking-tight">
          YUKAI
        </Link>
        <p className="px-3 pb-5 font-mono text-[9px] uppercase tracking-[0.18em] text-primary">
          {ROLE_LABEL[role][locale]}
        </p>

        <nav className="flex flex-1 flex-col gap-0.5">
          {nav.map((item) => {
            const Icon = ICONS[item.icon];
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors",
                  isActive(item.href)
                    ? "bg-secondary text-foreground"
                    : "text-muted-foreground hover:bg-secondary/60 hover:text-foreground",
                )}
              >
                <Icon className="size-4 shrink-0" />
                {item.label[locale]}
              </Link>
            );
          })}
        </nav>

        <div className="space-y-2.5 border-t border-border pt-4">
          <div className="px-3">
            <p className="truncate text-sm font-medium">{user.full_name}</p>
            <p className="truncate font-mono text-[10px] text-muted-foreground">
              {user.company_name ?? user.phone}
            </p>
          </div>
          <RoleSwitcher />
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
        <header className="sticky top-0 z-40 flex items-center justify-between gap-3 border-b border-border bg-background/85 px-4 py-2.5 backdrop-blur lg:hidden">
          <Link href="/" className="text-base font-semibold tracking-tight">
            YUKAI
          </Link>
          <div className="flex items-center gap-2">
            <RoleSwitcher className="w-32" />
            <LocaleSwitcher />
          </div>
        </header>

        <main className="min-w-0 pb-16 lg:pb-0">{children}</main>

        <nav className="fixed inset-x-0 bottom-0 z-40 flex border-t border-border bg-background/95 backdrop-blur lg:hidden">
          {nav.map((item) => {
            const Icon = ICONS[item.icon];
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex flex-1 flex-col items-center gap-1 py-2.5 text-[9px] transition-colors",
                  isActive(item.href) ? "text-primary" : "text-muted-foreground",
                )}
              >
                <Icon className="size-4" />
                <span className="max-w-full truncate px-0.5">{item.label[locale]}</span>
              </Link>
            );
          })}
        </nav>
      </div>
    </div>
  );
}
