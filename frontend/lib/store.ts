"use client";

import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

import { DEFAULT_LOCALE, type Locale } from "@/lib/i18n";

export interface AuthUser {
  id: string;
  phone: string;
  full_name: string;
  company_name: string | null;
  roles: string[];
  locale: string;
  rating: number;
  rating_count: number;
  completed_trips: number;
  is_verified: boolean;
}

interface AuthState {
  /** Access token lives in memory only — never localStorage. The refresh
   *  token is an httpOnly cookie the browser replays on /auth/refresh. */
  accessToken: string | null;
  user: AuthUser | null;
  hydrated: boolean;
  setSession: (token: string, user: AuthUser) => void;
  setUser: (user: AuthUser) => void;
  clear: () => void;
  markHydrated: () => void;
}

export const useAuth = create<AuthState>((set) => ({
  accessToken: null,
  user: null,
  hydrated: false,
  setSession: (accessToken, user) => set({ accessToken, user, hydrated: true }),
  setUser: (user) => set({ user }),
  clear: () => set({ accessToken: null, user: null, hydrated: true }),
  markHydrated: () => set({ hydrated: true }),
}));

interface UiState {
  locale: Locale;
  setLocale: (locale: Locale) => void;
}

/** Locale is the one thing worth persisting — a judge switching to RU should
 *  not have it reset on every navigation. */
export const useUi = create<UiState>()(
  persist(
    (set) => ({
      locale: DEFAULT_LOCALE,
      setLocale: (locale) => set({ locale }),
    }),
    {
      name: "yukai-ui",
      storage: createJSONStorage(() => localStorage),
    },
  ),
);

/** Convenience: the active locale, safe to call from any client component. */
export function useLocale(): Locale {
  return useUi((state) => state.locale);
}
