"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { fetchAuthMe } from "@/lib/api";
import { isAuthConfigured, signInWithPassword } from "@/lib/auth";

export default function SignInPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const configured = isAuthConfigured();

  async function submit() {
    setSubmitting(true);
    setError(null);
    const result = await signInWithPassword(email, password);
    if (!result.ok) {
      setSubmitting(false);
      setError(result.reason);
      return;
    }

    // Decide where to land: a completed vendor goes to deliveries, an account with no
    // business row yet finishes registration first.
    const me = await fetchAuthMe();
    setSubmitting(false);
    if (me.ok && me.me.vendor) {
      router.push("/deliveries");
      return;
    }
    if (me.ok && !me.me.vendor && me.me.role === "vendor") {
      router.push("/register/business");
      return;
    }
    if (!me.ok && me.status === 403) {
      router.push("/register/business");
      return;
    }
    router.push("/deliveries");
  }

  return (
    <main className="mx-auto min-h-screen w-full max-w-md px-4 pb-16 pt-8 sm:px-6">
      <div
        aria-hidden
        className="h-2 w-full bg-[repeating-linear-gradient(90deg,#123C32_0px,#123C32_18px,#D9A441_18px,#D9A441_36px,#C87553_36px,#C87553_54px,#FAF8F2_54px,#FAF8F2_72px)]"
      />
      <header className="pt-6">
        <p className="font-label text-label-md uppercase tracking-[0.2em] text-muted-text">Vendor</p>
        <h1 className="mt-1 font-display text-display-lg-mobile text-deep-forest sm:text-display-lg">
          Sign in
        </h1>
        <p className="mt-2 font-body text-body-md text-muted-text">
          Your deliveries are scoped to your vendor account.
        </p>
      </header>

      {!configured ? (
        <section
          role="alert"
          className="mt-6 rounded-lg border-2 border-dashed border-terracotta bg-warm-ivory p-5"
        >
          <h2 className="font-headline text-headline-sm text-deep-forest">Sign in is not configured</h2>
          <p className="mt-2 font-body text-body-md text-muted-text">
            Set <code>NEXT_PUBLIC_SUPABASE_URL</code> and{" "}
            <code>NEXT_PUBLIC_SUPABASE_ANON_KEY</code> in <code>apps/web/.env.local</code>, then restart
            the web server. Until then the API can only be reached through its development bypass,
            which is refused outside development.
          </p>
        </section>
      ) : (
        <section className="mt-6 rounded-lg border-2 border-outline-variant bg-surface p-5 shadow-card-soft">
          <div className="grid gap-4">
            <label className="block">
              <span className="font-label text-label-md text-muted-text">Email</span>
              <input
                type="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
                placeholder="you@business.com"
              />
            </label>
            <label className="block">
              <span className="font-label text-label-md text-muted-text">Password</span>
              <input
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
              />
            </label>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={submit}
              disabled={submitting || !email.trim() || !password}
              className="rounded-lg bg-deep-forest px-4 py-2 font-label text-label-md text-warm-ivory disabled:opacity-50"
            >
              {submitting ? "Signing in..." : "Sign in"}
            </button>
            {error ? (
              <span role="alert" className="font-body text-body-sm text-terracotta">
                {error}
              </span>
            ) : null}
          </div>

          <p className="mt-4 font-body text-body-sm text-muted-text">
            No account yet?{" "}
            <Link href="/register" className="underline">
              Register your business
            </Link>
            .
          </p>
        </section>
      )}
    </main>
  );
}
