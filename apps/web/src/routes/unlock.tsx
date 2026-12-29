import { Button } from "@manim-app/ui/components/button";
import { Input } from "@manim-app/ui/components/input";
import { Label } from "@manim-app/ui/components/label";
import { createFileRoute } from "@tanstack/react-router";
import { AlertCircle, Eye, EyeOff, Film, Loader2, Lock, ShieldCheck } from "lucide-react";
import { type FormEvent, useEffect, useMemo, useState } from "react";

type UnlockSearch = {
  redirect?: string;
};

const TAB_UNLOCK_KEY = "ms_tab_unlocked";

function sanitizeClientRedirect(raw: string | undefined): string {
  if (!raw || !raw.startsWith("/") || raw.startsWith("//") || raw.startsWith("/\\") || raw.includes("\\")) {
    return "/studio";
  }
  try {
    const parsed = new URL(raw, window.location.origin);
    if (parsed.origin !== window.location.origin) {
      return "/studio";
    }
    if (
      parsed.pathname === "/" ||
      parsed.pathname === "/unlock" ||
      parsed.pathname.startsWith("/unlock/") ||
      parsed.pathname.startsWith("/api/") ||
      parsed.pathname.startsWith("/_serverFn")
    ) {
      return "/studio";
    }
    return `${parsed.pathname}${parsed.search}${parsed.hash}`;
  } catch {
    return "/studio";
  }
}

function formatCountdown(seconds: number): string {
  const clamped = Math.max(0, Math.floor(seconds));
  const mins = Math.floor(clamped / 60);
  const secs = clamped % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}

export const Route = createFileRoute("/unlock")({
  validateSearch: (search: Record<string, unknown>): UnlockSearch => ({
    redirect: typeof search.redirect === "string" ? search.redirect : undefined,
  }),
  head: () => ({
    meta: [
      { title: "Protected Website — ManimStudio" },
      { name: "robots", content: "noindex, nofollow" },
    ],
  }),
  component: UnlockPage,
});

function UnlockPage() {
  const search = Route.useSearch();
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notConfigured, setNotConfigured] = useState(false);
  const [retryAfterSec, setRetryAfterSec] = useState(0);
  const [remainingAttempts, setRemainingAttempts] = useState<number | null>(null);

  const isLockedOut = retryAfterSec > 0;
  const redirectTarget = useMemo(() => {
    if (typeof window === "undefined") {
      return "/studio";
    }
    return sanitizeClientRedirect(search.redirect);
  }, [search.redirect]);

  useEffect(() => {
    let cancelled = false;
    fetch("/api/site-access/status", {
      method: "GET",
      credentials: "include",
      cache: "no-store",
    })
      .then(async (res) => {
        if (!res.ok || cancelled) return;
        const data = (await res.json()) as {
          unlocked?: boolean;
          configured?: boolean;
          locked?: boolean;
          retryAfterSec?: number;
          remainingAttempts?: number;
        };
        if (cancelled) return;
        if (data.unlocked) {
          if (sessionStorage.getItem(TAB_UNLOCK_KEY) === "1") {
            window.location.replace(sanitizeClientRedirect(search.redirect));
            return;
          }
          // Tab was closed and reopened while a session cookie remained active in another tab:
          // revoke the stale session so the user is asked for the password again.
          sessionStorage.removeItem(TAB_UNLOCK_KEY);
          void fetch("/api/site-access/logout", {
            method: "POST",
            credentials: "include",
          }).catch(() => {});
          return;
        }
        sessionStorage.removeItem(TAB_UNLOCK_KEY);
        if (data.configured === false) {
          setNotConfigured(true);
          setError("Website access is not configured. Contact the administrator.");
        }
        if (data.locked && data.retryAfterSec && data.retryAfterSec > 0) {
          setRetryAfterSec(data.retryAfterSec);
          setError("Too many failed attempts. Please try again later.");
        } else if (typeof data.remainingAttempts === "number" && data.remainingAttempts < 5) {
          setRemainingAttempts(data.remainingAttempts);
        }
      })
      .catch(() => {
        // Keep form usable even if status prefetch fails.
      });

    return () => {
      cancelled = true;
    };
  }, [search.redirect]);

  useEffect(() => {
    if (retryAfterSec <= 0) {
      return;
    }
    const timer = window.setInterval(() => {
      setRetryAfterSec((prev) => {
        if (prev <= 1) {
          window.clearInterval(timer);
          setError(null);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(timer);
  }, [retryAfterSec > 0]);

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (submitting || isLockedOut || notConfigured) {
      return;
    }
    if (!password) {
      setError("Incorrect password. Please try again.");
      return;
    }

    setSubmitting(true);
    setError(null);

    try {
      const response = await fetch("/api/site-access/unlock", {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          password,
          redirect: redirectTarget,
        }),
      });

      const data = (await response.json().catch(() => ({}))) as {
        ok?: boolean;
        redirectTo?: string;
        error?: string;
        code?: string;
        retryAfterSec?: number;
        remainingAttempts?: number;
      };

      if (response.ok && data.ok) {
        setPassword("");
        try {
          sessionStorage.setItem(TAB_UNLOCK_KEY, "1");
        } catch {
          // Ignore storage errors in restricted browsing modes.
        }
        const destination = sanitizeClientRedirect(data.redirectTo ?? redirectTarget);
        window.location.replace(destination);
        return;
      }

      if (response.status === 429) {
        setRetryAfterSec(Math.max(1, data.retryAfterSec ?? 900));
        setRemainingAttempts(0);
        setError(data.error ?? "Too many failed attempts. Please try again later.");
      } else if (response.status === 503) {
        setNotConfigured(true);
        setError(data.error ?? "Website access is not configured. Contact the administrator.");
      } else {
        setRemainingAttempts(
          typeof data.remainingAttempts === "number" ? data.remainingAttempts : null,
        );
        setError("Incorrect password. Please try again.");
      }
      setPassword("");
    } catch {
      setError("Unable to verify password right now. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="relative flex min-h-svh w-full items-center justify-center overflow-hidden bg-gradient-to-b from-slate-950 via-[#09090B] to-slate-950 px-4 py-12 text-slate-100">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,_rgba(59,130,246,0.16),_transparent_55%)]"
      />

      <section className="relative z-10 w-full max-w-md rounded-2xl border border-white/10 bg-slate-900/75 p-8 shadow-2xl shadow-black/50 backdrop-blur-xl">
        <div className="mb-7 flex flex-col items-center text-center">
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-500/15 text-blue-400 ring-1 ring-blue-400/30 shadow-lg shadow-blue-950/50">
            <Film className="h-7 w-7" />
          </div>

          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-white">ManimStudio</h1>
            <span className="rounded border border-emerald-500/30 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[10px] font-medium uppercase text-emerald-300">
              No-AI
            </span>
          </div>

          <p className="mt-2 inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs font-medium text-slate-300">
            <Lock className="h-3 w-3 text-blue-400" />
            Protected Website
          </p>

          <p className="mt-3 text-sm text-slate-400">
            Enter the website access password to continue to ManimStudio.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div className="space-y-2">
            <Label htmlFor="site-access-password" className="text-sm font-medium text-slate-200">
              Access Password
            </Label>
            <div className="relative">
              <Input
                id="site-access-password"
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                autoFocus
                disabled={submitting || isLockedOut || notConfigured}
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  if (error && !isLockedOut && !notConfigured) {
                    setError(null);
                  }
                }}
                placeholder="Enter password"
                aria-invalid={Boolean(error)}
                aria-describedby={error ? "site-access-error" : undefined}
                className="h-11 border-white/15 bg-slate-950/90 pr-11 text-white placeholder:text-slate-500 focus-visible:ring-blue-500"
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                disabled={submitting || notConfigured}
                className="absolute top-1/2 right-2.5 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-md text-slate-400 transition hover:bg-white/10 hover:text-white focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          {error && (
            <div
              id="site-access-error"
              role="alert"
              className="flex items-start gap-2.5 rounded-lg border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-sm text-red-200"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
              <div className="space-y-1">
                <p>{error}</p>
                {isLockedOut && (
                  <p className="font-mono text-xs text-red-300">
                    Try again in {formatCountdown(retryAfterSec)}
                  </p>
                )}
                {!isLockedOut && remainingAttempts !== null && remainingAttempts > 0 && remainingAttempts <= 3 && (
                  <p className="text-xs text-red-300/90">
                    {remainingAttempts} attempt{remainingAttempts === 1 ? "" : "s"} remaining before temporary lockout.
                  </p>
                )}
              </div>
            </div>
          )}

          <Button
            type="submit"
            size="lg"
            disabled={submitting || isLockedOut || notConfigured}
            className="h-11 w-full gap-2 bg-blue-600 font-medium text-white hover:bg-blue-500 disabled:opacity-60"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Verifying...
              </>
            ) : (
              <>
                <ShieldCheck className="h-4 w-4" />
                Unlock Website
              </>
            )}
          </Button>
        </form>

        <p className="mt-6 text-center text-xs text-slate-500">
          Verified securely on the server with encrypted HTTP-only session cookies.
        </p>
      </section>
    </main>
  );
}
