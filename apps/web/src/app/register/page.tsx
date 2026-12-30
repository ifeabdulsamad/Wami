"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { AuthShell } from "@/components/shells/AuthShell";
import { Icon } from "@/components/ui/BrandPrimitives";
import { isAuthConfigured, signUpWithPassword } from "@/lib/auth";

export default function RegisterPage() {
  const router = useRouter();
  const [role, setRole] = useState<"vendor" | "rider">("vendor");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [confirmSent, setConfirmSent] = useState(false);
  const configured = isAuthConfigured();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!fullName.trim() || !email.includes("@")) {
      setError("Enter your name and a valid email address.");
      return;
    }
    if (password.length < 8) {
      setError("Use a password of at least 8 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);
    setError(null);
    const result = await signUpWithPassword(email, password, fullName);
    setSubmitting(false);

    if (!result.ok) {
      setError(result.reason);
      return;
    }
    if (result.needsEmailConfirmation) {
      setConfirmSent(true);
      return;
    }
    router.push(role === "rider" ? "/register/rider" : "/register/business");
  }

  const nextPath = role === "rider" ? "/register/rider" : "/register/business";

  return (
    <AuthShell>
      <section
        aria-labelledby="reg-heading"
        className="flex w-full max-w-lg flex-col gap-5 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow sm:p-8"
      >
        <div className="flex flex-col gap-2">
          <span className="inline-flex self-start rounded-full bg-nigerian-gold px-3.5 py-1 font-label text-label-sm uppercase tracking-wider text-on-nigerian-gold">
            {role === "rider"
              ? "Step 1 of 2 · New Rider Account"
              : "Step 1 of 2 · New Vendor Account"}
          </span>
          <h1
            id="reg-heading"
            className="font-headline text-headline-md text-deep-forest sm:text-headline-lg"
          >
            {role === "rider" ? "Create your rider account" : "Create your vendor account"}
          </h1>
          <p className="font-body text-body-md text-muted-text text-pretty">
            {role === "rider"
              ? "Receive assigned deliveries with customer-confirmed pins, landmarks, and navigation."
              : "Start verifying customer delivery locations in minutes — no formal street addresses required."}
          </p>
        </div>

        <div className="grid grid-cols-2 gap-2" role="radiogroup" aria-label="Account type">
          <button
            type="button"
            role="radio"
            aria-checked={role === "vendor"}
            onClick={() => setRole("vendor")}
            className={`flex items-center justify-center gap-2 rounded-md border-2 border-deep-forest px-3 py-2 font-label text-label-md transition-colors ${
              role === "vendor"
                ? "bg-deep-forest text-on-deep-forest"
                : "bg-warm-ivory text-deep-forest hover:bg-soft-sand"
            }`}
          >
            <Icon name="storefront" className="text-title-md" />
            <span>Delivery Vendor</span>
          </button>
          <button
            type="button"
            role="radio"
            aria-checked={role === "rider"}
            onClick={() => setRole("rider")}
            className={`flex items-center justify-center gap-2 rounded-md border-2 border-deep-forest px-3 py-2 font-label text-label-md transition-colors ${
              role === "rider"
                ? "bg-deep-forest text-on-deep-forest"
                : "bg-warm-ivory text-deep-forest hover:bg-soft-sand"
            }`}
          >
            <Icon name="two_wheeler" className="text-title-md" />
            <span>Delivery Rider</span>
          </button>
        </div>

        {!configured ? (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-md border-2 border-dashed border-terracotta bg-terracotta-soft p-4 text-on-terracotta-soft"
          >
            <Icon name="warning" className="shrink-0 text-title-md" />
            <p className="font-body text-body-sm">
              Set <code>NEXT_PUBLIC_SUPABASE_URL</code> and{" "}
              <code>NEXT_PUBLIC_SUPABASE_ANON_KEY</code> in <code>apps/web/.env.local</code>, then
              restart the web server.
            </p>
          </div>
        ) : confirmSent ? (
          <div className="flex flex-col gap-4 rounded-md border-2 border-emerald bg-muted-sage p-5 text-on-muted-sage">
            <div className="flex items-start gap-2.5">
              <Icon name="mark_email_read" className="shrink-0 text-headline-sm" />
              <div>
                <h2 className="font-headline text-headline-sm text-deep-forest">
                  Check your email
                </h2>
                <p className="mt-1 font-body text-body-md">
                  We created the account for <strong>{email.trim()}</strong>. Confirm the address
                  using the link in the email, then sign in to finish{" "}
                  {role === "rider" ? "setting up your rider profile" : "registering your business"}.
                </p>
              </div>
            </div>
            <Link
              href={`/sign-in?next=${encodeURIComponent(nextPath)}`}
              className="inline-flex w-full items-center justify-center rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest"
            >
              Go to sign in
            </Link>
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

            <form onSubmit={handleSubmit} className="flex flex-col gap-4" noValidate>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="flex flex-col gap-1.5">
                  <label htmlFor="full-name" className="font-label text-label-md text-deep-forest">
                    Your full name
                  </label>
                  <input
                    id="full-name"
                    autoComplete="name"
                    value={fullName}
                    onChange={(event) => setFullName(event.target.value)}
                    placeholder="e.g. Aisha Bello"
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                  />
                </div>

                <div className="flex flex-col gap-1.5">
                  <label htmlFor="reg-email" className="font-label text-label-md text-deep-forest">
                    Email address
                  </label>
                  <input
                    id="reg-email"
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    placeholder="name@business.ng"
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="flex flex-col gap-1.5">
                  <label
                    htmlFor="reg-password"
                    className="font-label text-label-md text-deep-forest"
                  >
                    Password (8+ chars)
                  </label>
                  <div className="relative">
                    <input
                      id="reg-password"
                      type={showPassword ? "text" : "password"}
                      autoComplete="new-password"
                      value={password}
                      onChange={(event) => setPassword(event.target.value)}
                      placeholder="Create password"
                      className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory py-2.5 pl-4 pr-11 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                    />
                    <button
                      type="button"
                      aria-label={showPassword ? "Hide password" : "Show password"}
                      aria-pressed={showPassword}
                      onClick={() => setShowPassword((prev) => !prev)}
                      className="absolute right-1.5 top-1/2 inline-flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded text-deep-forest hover:bg-soft-sand"
                    >
                      <Icon
                        name={showPassword ? "visibility_off" : "visibility"}
                        className="text-title-md"
                      />
                    </button>
                  </div>
                </div>

                <div className="flex flex-col gap-1.5">
                  <label
                    htmlFor="reg-confirm-password"
                    className="font-label text-label-md text-deep-forest"
                  >
                    Confirm password
                  </label>
                  <input
                    id="reg-confirm-password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    value={confirmPassword}
                    onChange={(event) => setConfirmPassword(event.target.value)}
                    placeholder="Repeat password"
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={
                  submitting ||
                  !fullName.trim() ||
                  !email.trim() ||
                  password.length < 8 ||
                  password !== confirmPassword
                }
                className="inline-flex w-full items-center justify-center gap-2 rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow transition-colors hover:bg-deep-forest disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? (
                  <Icon name="progress_activity" className="animate-spin text-title-md" />
                ) : null}
                <span>
                  {submitting
                    ? "Creating account..."
                    : role === "rider"
                      ? "Continue to rider details"
                      : "Continue to business details"}
                </span>
              </button>
            </form>

            <div className="border-t border-outline-variant pt-4 text-center font-body text-body-sm text-muted-text">
              Already have an account?{" "}
              <Link
                href="/sign-in"
                className="font-label text-label-md text-deep-forest underline hover:text-emerald"
              >
                Sign in
              </Link>
            </div>
          </>
        )}
      </section>
    </AuthShell>
  );
}
