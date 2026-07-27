"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";

import { LocaleSwitcher } from "@/components/ui/locale-switcher";
import { ApiError, apiFetch } from "@/lib/api";
import { t } from "@/lib/i18n";
import { useAuth, useLocale, type AuthUser } from "@/lib/store";

interface TokenPair {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  user: AuthUser;
}

const DEMO_PERSONAS = {
  shipper: "+998901111111",
  carrier: "+998902222222",
  buyer: "+998903333333",
} as const;

type Persona = keyof typeof DEMO_PERSONAS;

function LoginForm() {
  const locale = useLocale();
  const router = useRouter();
  const params = useSearchParams();
  const setSession = useAuth((state) => state.setSession);

  const [step, setStep] = useState<"phone" | "code">("phone");
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [demoCode, setDemoCode] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const land = useCallback(
    (pair: TokenPair) => {
      setSession(pair.access_token, pair.user);
      router.push("/dashboard");
    },
    [router, setSession],
  );

  /** One-click persona login, used by the landing page CTAs. */
  const enterAsDemo = useCallback(
    async (persona: Persona) => {
      setBusy(true);
      setError(null);
      try {
        const pair = await apiFetch<TokenPair>("/auth/demo", {
          method: "POST",
          body: { phone: DEMO_PERSONAS[persona] },
          credentials: "include",
        });
        land(pair);
      } catch (caught) {
        setError(
          caught instanceof ApiError ? caught.message : t(locale, "common.error"),
        );
        setBusy(false);
      }
    },
    [land, locale],
  );

  // `/login?demo=shipper` from the landing page signs straight in.
  useEffect(() => {
    const requested = params.get("demo");
    if (requested && requested in DEMO_PERSONAS) {
      void enterAsDemo(requested as Persona);
    }
  }, [params, enterAsDemo]);

  async function requestCode(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const result = await apiFetch<{ demo_mode: boolean; code?: string }>(
        "/auth/otp/request",
        { method: "POST", body: { phone }, credentials: "include" },
      );
      if (result.demo_mode && result.code) {
        setDemoCode(result.code);
        setCode(result.code);
      }
      setStep("code");
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : t(locale, "common.error"));
    } finally {
      setBusy(false);
    }
  }

  async function verifyCode(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const pair = await apiFetch<TokenPair>("/auth/otp/verify", {
        method: "POST",
        body: { phone, code },
        credentials: "include",
      });
      land(pair);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : t(locale, "common.error"));
      setBusy(false);
    }
  }

  return (
    <main className="relative flex min-h-dvh items-center justify-center px-6">
      <div className="absolute inset-x-0 top-0 mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <Link href="/" className="text-lg font-semibold tracking-tight">
          YUKAI
        </Link>
        <LocaleSwitcher />
      </div>

      <div className="w-full max-w-sm">
        <h1 className="text-2xl font-semibold tracking-tight">
          {t(locale, "login.title")}
        </h1>

        {step === "phone" ? (
          <form onSubmit={requestCode} className="mt-8 space-y-4">
            <div>
              <label
                htmlFor="phone"
                className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground"
              >
                {t(locale, "login.phone")}
              </label>
              <input
                id="phone"
                type="tel"
                inputMode="tel"
                autoComplete="tel"
                required
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
                placeholder={t(locale, "login.phoneHint")}
                className="mt-2 w-full rounded-lg border border-input bg-card px-4 py-3 text-base outline-none transition-colors focus:border-primary"
              />
            </div>

            <button
              type="submit"
              disabled={busy || phone.trim().length < 7}
              className="w-full rounded-lg bg-primary px-4 py-3 text-sm font-medium text-primary-foreground transition-opacity disabled:opacity-40"
            >
              {busy ? `${t(locale, "common.loading")}…` : t(locale, "login.sendCode")}
            </button>
          </form>
        ) : (
          <form onSubmit={verifyCode} className="mt-8 space-y-4">
            <div>
              <label
                htmlFor="code"
                className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground"
              >
                {t(locale, "login.code")}
              </label>
              <input
                id="code"
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
                required
                value={code}
                onChange={(event) =>
                  setCode(event.target.value.replace(/\D/g, "").slice(0, 6))
                }
                className="num mt-2 w-full rounded-lg border border-input bg-card px-4 py-3 text-center text-2xl tracking-[0.5em] outline-none transition-colors focus:border-primary"
              />
              <p className="mt-2 text-xs text-muted-foreground">
                {demoCode ? t(locale, "login.demoNote") : t(locale, "login.codeHint")}
              </p>
            </div>

            <button
              type="submit"
              disabled={busy || code.length < 4}
              className="w-full rounded-lg bg-primary px-4 py-3 text-sm font-medium text-primary-foreground transition-opacity disabled:opacity-40"
            >
              {busy ? `${t(locale, "common.loading")}…` : t(locale, "login.verify")}
            </button>
            <button
              type="button"
              onClick={() => {
                setStep("phone");
                setError(null);
              }}
              className="w-full py-1 text-xs text-muted-foreground transition-colors hover:text-foreground"
            >
              {t(locale, "login.back")}
            </button>
          </form>
        )}

        {error && (
          <p
            role="alert"
            className="mt-4 rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-destructive"
          >
            {error}
          </p>
        )}

        <div className="mt-10 border-t border-border pt-6">
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">
            {t(locale, "login.demoAs")}
          </p>
          <div className="mt-3 grid grid-cols-3 gap-2">
            {(["shipper", "carrier", "buyer"] as const).map((persona) => (
              <button
                key={persona}
                type="button"
                disabled={busy}
                onClick={() => void enterAsDemo(persona)}
                className="rounded-lg border border-border px-3 py-2.5 text-xs font-medium transition-colors hover:border-primary/50 hover:bg-secondary disabled:opacity-40"
              >
                {t(
                  locale,
                  persona === "shipper"
                    ? "login.asShipper"
                    : persona === "carrier"
                      ? "login.asCarrier"
                      : "login.asBuyer",
                )}
              </button>
            ))}
          </div>
        </div>
      </div>
    </main>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-dvh" />}>
      <LoginForm />
    </Suspense>
  );
}
