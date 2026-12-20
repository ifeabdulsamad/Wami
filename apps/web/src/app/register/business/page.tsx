"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { registerVendorBusiness } from "@/lib/api";
import { getStoredSession, isAuthConfigured } from "@/lib/auth";

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "yo", label: "Yoruba" },
  { code: "pcm", label: "Nigerian Pidgin" },
  { code: "ha", label: "Hausa" },
] as const;

export default function RegisterBusinessPage() {
  const router = useRouter();
  const configured = isAuthConfigured();
  const [checking, setChecking] = useState(configured);
  const [businessName, setBusinessName] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [language, setLanguage] = useState<string>("en");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!configured) return;
    if (!getStoredSession()) {
      router.replace("/sign-in");
      return;
    }
    setChecking(false);
  }, [configured, router]);

  async function submit() {
    setSubmitting(true);
    setError(null);
    const session = getStoredSession();
    const result = await registerVendorBusiness({
      business_name: businessName,
      business_phone: phone || null,
      business_address: address || null,
      full_name: session?.user.user_metadata?.full_name ?? null,
    });
    setSubmitting(false);
    if (result.ok) {
      router.push("/deliveries");
      return;
    }
    // 409: the business row already exists, so there is nothing left to do here.
    if (result.status === 409) {
      router.push("/deliveries");
      return;
    }
    setError(result.reason);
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
          Your business
        </h1>
        <p className="mt-2 font-body text-body-md text-muted-text">
          Step 2 of 2. Deliveries and customers are scoped to this business.
        </p>
      </header>

      {!configured ? (
        <section
          role="alert"
          className="mt-6 rounded-lg border-2 border-dashed border-terracotta bg-warm-ivory p-5"
        >
          <h2 className="font-headline text-headline-sm text-deep-forest">Registration is not configured</h2>
          <p className="mt-2 font-body text-body-md text-muted-text">
            Set <code>NEXT_PUBLIC_SUPABASE_URL</code> and{" "}
            <code>NEXT_PUBLIC_SUPABASE_ANON_KEY</code> in <code>apps/web/.env.local</code>, then restart
            the web server.
          </p>
        </section>
      ) : checking ? (
        <p className="mt-6 font-body text-body-md text-muted-text" role="status">
          Checking session...
        </p>
      ) : (
        <section className="mt-6 rounded-lg border-2 border-outline-variant bg-surface p-5 shadow-card-soft">
          <div className="grid gap-4">
            <label className="block">
              <span className="font-label text-label-md text-muted-text">Business name</span>
              <input
                value={businessName}
                onChange={(event) => setBusinessName(event.target.value)}
                className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
                placeholder="LUIPHYX Stores"
              />
            </label>
            <label className="block">
              <span className="font-label text-label-md text-muted-text">Business phone (optional)</span>
              <input
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
                className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
                placeholder="+234****0000"
              />
            </label>
            <label className="block">
              <span className="font-label text-label-md text-muted-text">Business address (optional)</span>
              <input
                value={address}
                onChange={(event) => setAddress(event.target.value)}
                className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
                placeholder="Ilorin, Kwara State"
              />
            </label>
            <label className="block">
              <span className="font-label text-label-md text-muted-text">Default language</span>
              <select
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
                className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
              >
                {LANGUAGES.map((item) => (
                  <option key={item.code} value={item.code}>
                    {item.label}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={submit}
              disabled={submitting || !businessName.trim()}
              className="rounded-lg bg-deep-forest px-4 py-2 font-label text-label-md text-warm-ivory disabled:opacity-50"
            >
              {submitting ? "Saving..." : "Finish registration"}
            </button>
            {error ? (
              <span role="alert" className="font-body text-body-sm text-terracotta">
                {error}
              </span>
            ) : null}
          </div>

          <p className="mt-4 font-body text-body-sm text-muted-text">
            Wrong account?{" "}
            <Link href="/sign-in" className="underline">
              Sign in with another
            </Link>
            .
          </p>
        </section>
      )}
    </main>
  );
}
