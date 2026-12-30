"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { AuthShell } from "@/components/shells/AuthShell";
import { Icon } from "@/components/ui/BrandPrimitives";
import { fetchAuthMe } from "@/lib/api";
import { isAuthConfigured, signInWithPassword } from "@/lib/auth";

export default function SignInPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const configured = isAuthConfigured();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!email.trim() || !password) {
      setError("Enter both your email address and password.");
      return;
    }

    setSubmitting(true);
    setError(null);
    setSuccessMessage(null);

    const result = await signInWithPassword(email, password);
    if (!result.ok) {
      setSubmitting(false);
      setError(result.reason);
      return;
    }

    // Route according to the authenticated role from the backend.
    const me = await fetchAuthMe();
    setSubmitting(false);

    if (me.ok && me.me.role === "admin") {
      setSuccessMessage("Signed in. Opening admin portal...");
      router.push("/admin");
      return;
    }
    if (me.ok && me.me.role === "rider") {
      setSuccessMessage("Signed in. Opening your rider deliveries...");
      router.push("/rider/deliveries");
      return;
    }
    if (me.ok && me.me.vendor) {
      setSuccessMessage("Signed in. Opening your vendor dashboard...");
      router.push("/dashboard");
      return;
    }
    if (me.ok && !me.me.vendor && me.me.role === "vendor") {
      router.push("/register/business");
      return;
    }
    if (!me.ok && me.status === 403) {
      const nextParam =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search).get("next")
          : null;
      if (nextParam === "/register/rider") {
        router.push("/register/rider");
        return;
      }
      router.push("/register/business");
      return;
    }
    router.push("/dashboard");
  }

  return (
    <AuthShell>
      <section
        aria-labelledby="auth-heading"
        className="flex w-full max-w-md flex-col gap-5 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow sm:p-8"
      >
        <div className="flex flex-col gap-2">
          <span className="inline-flex self-start rounded-full bg-nigerian-gold px-3.5 py-1 font-label text-label-sm uppercase tracking-wider text-on-nigerian-gold">
            Wámi AI Account
          </span>
          <h1
            id="auth-heading"
            className="font-headline text-headline-md text-deep-forest sm:text-headline-lg"
          >
            Welcome back
          </h1>
          <p className="font-body text-body-md text-muted-text text-pretty">
            Sign in to manage deliveries, track customer location verification, or view assigned
            rider jobs.
          </p>
        </div>

        {!configured ? (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-md border-2 border-dashed border-terracotta bg-terracotta-soft p-4 text-on-terracotta-soft"
          >
            <Icon name="warning" className="shrink-0 text-title-md" />
            <div className="font-body text-body-sm">
              <p className="font-label text-label-md">Sign in is not configured</p>
              <p className="mt-1">
                Set <code>NEXT_PUBLIC_SUPABASE_URL</code> and{" "}
                <code>NEXT_PUBLIC_SUPABASE_ANON_KEY</code> in <code>apps/web/.env.local</code>,
                then restart the web server.
              </p>
            </div>
          </div>
        ) : (
          <>
            {error ? (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded-md border-2 border-deep-forest bg-terracotta-soft p-3.5 text-on-terracotta-soft"
              >
                <Icon name="error" className="shrink-0 text-title-md" />
                <p className="font-body text-body-sm">{error}</p>
              </div>
            ) : null}

            {successMessage ? (
              <div
                role="status"
                className="flex items-start gap-2.5 rounded-md border-2 border-emerald bg-muted-sage p-3.5 text-on-muted-sage"
              >
                <Icon name="check_circle" className="shrink-0 text-title-md" />
                <p className="font-body text-body-sm">{successMessage}</p>
              </div>
            ) : null}

            <form onSubmit={handleSubmit} className="flex flex-col gap-4" noValidate>
              <div className="flex flex-col gap-1.5">
                <label htmlFor="email" className="font-label text-label-md text-deep-forest">
                  Email address
                </label>
                <input
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="name@business.ng"
                  className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label htmlFor="password" className="font-label text-label-md text-deep-forest">
                  Password
                </label>
                <div className="relative">
                  <input
                    id="password"
                    name="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    placeholder="Enter your password"
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory py-2.5 pl-4 pr-12 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                  />
                  <button
                    type="button"
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    aria-pressed={showPassword}
                    onClick={() => setShowPassword((prev) => !prev)}
                    className="absolute right-2 top-1/2 inline-flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded text-deep-forest hover:bg-soft-sand"
                  >
                    <Icon name={showPassword ? "visibility_off" : "visibility"} className="text-title-md" />
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting || !email.trim() || !password}
                className="inline-flex w-full items-center justify-center gap-2 rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow transition-colors hover:bg-deep-forest disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? (
                  <Icon name="progress_activity" className="animate-spin text-title-md" />
                ) : null}
                <span>{submitting ? "Signing in..." : "Sign In"}</span>
              </button>
            </form>

            <div className="border-t border-outline-variant pt-4 text-center font-body text-body-sm text-muted-text">
              <p>
                New to Wámi AI?{" "}
                <Link
                  href="/register"
                  className="font-label text-label-md text-deep-forest underline hover:text-emerald"
                >
                  Create a vendor account
                </Link>
              </p>
              <p className="mt-2">
                Delivering orders?{" "}
                <Link
                  href="/rider/deliveries"
                  className="font-label text-label-md text-deep-forest underline hover:text-emerald"
                >
                  Open rider deliveries
                </Link>
              </p>
            </div>
          </>
        )}
      </section>
    </AuthShell>
  );
}
