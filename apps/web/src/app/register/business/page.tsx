"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { AuthShell } from "@/components/shells/AuthShell";
import { Icon } from "@/components/ui/BrandPrimitives";
import { registerVendorBusiness } from "@/lib/api";
import { getStoredSession, isAuthConfigured } from "@/lib/auth";

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "yo", label: "Yorùbá" },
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

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!businessName.trim()) {
      setError("Enter your business name.");
      return;
    }

    setSubmitting(true);
    setError(null);
    const session = getStoredSession();
    const result = await registerVendorBusiness({
      business_name: businessName.trim(),
      business_phone: phone.trim() || null,
      business_address: address.trim() || null,
      full_name: session?.user.user_metadata?.full_name ?? null,
    });
    setSubmitting(false);
    if (result.ok || result.status === 409) {
      router.push("/dashboard");
      return;
    }
    setError(result.reason);
  }

  return (
    <AuthShell>
      <section
        aria-labelledby="business-heading"
        className="flex w-full max-w-lg flex-col gap-5 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow sm:p-8"
      >
        <div className="flex flex-col gap-2">
          <span className="inline-flex self-start rounded-full bg-nigerian-gold px-3.5 py-1 font-label text-label-sm uppercase tracking-wider text-on-nigerian-gold">
            Step 2 of 2 · Business Details
          </span>
          <h1
            id="business-heading"
            className="font-headline text-headline-md text-deep-forest sm:text-headline-lg"
          >
            Your business profile
          </h1>
          <p className="font-body text-body-md text-muted-text text-pretty">
            Deliveries and customer records are scoped exclusively to this business.
          </p>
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
        ) : checking ? (
          <p className="font-body text-body-md text-muted-text" role="status">
            Checking session...
          </p>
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
              <div className="flex flex-col gap-1.5">
                <label
                  htmlFor="business-name"
                  className="font-label text-label-md text-deep-forest"
                >
                  Business name
                </label>
                <input
                  id="business-name"
                  value={businessName}
                  onChange={(event) => setBusinessName(event.target.value)}
                  placeholder="e.g. Lagos Craft Kitchen"
                  className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                />
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="flex flex-col gap-1.5">
                  <label
                    htmlFor="business-phone"
                    className="font-label text-label-md text-deep-forest"
                  >
                    Business phone (optional)
                  </label>
                  <input
                    id="business-phone"
                    type="tel"
                    value={phone}
                    onChange={(event) => setPhone(event.target.value)}
                    placeholder="0803 000 0000"
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md tabular-nums text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                  />
                </div>

                <div className="flex flex-col gap-1.5">
                  <label
                    htmlFor="default-language"
                    className="font-label text-label-md text-deep-forest"
                  >
                    Default language
                  </label>
                  <select
                    id="default-language"
                    value={language}
                    onChange={(event) => setLanguage(event.target.value)}
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface focus:outline-none focus:ring-2 focus:ring-emerald"
                  >
                    {LANGUAGES.map((item) => (
                      <option key={item.code} value={item.code}>
                        {item.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="flex flex-col gap-1.5">
                <label
                  htmlFor="business-address"
                  className="font-label text-label-md text-deep-forest"
                >
                  Business address (optional)
                </label>
                <input
                  id="business-address"
                  value={address}
                  onChange={(event) => setAddress(event.target.value)}
                  placeholder="e.g. Tanke, Ilorin, Kwara State"
                  className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                />
              </div>

              <button
                type="submit"
                disabled={submitting || !businessName.trim()}
                className="inline-flex w-full items-center justify-center gap-2 rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow transition-colors hover:bg-deep-forest disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? (
                  <Icon name="progress_activity" className="animate-spin text-title-md" />
                ) : null}
                <span>{submitting ? "Saving..." : "Create Vendor Account"}</span>
              </button>
            </form>

            <p className="border-t border-outline-variant pt-4 text-center font-body text-body-sm text-muted-text">
              Wrong account?{" "}
              <Link
                href="/sign-in"
                className="font-label text-label-md text-deep-forest underline hover:text-emerald"
              >
                Sign in with another
              </Link>
            </p>
          </>
        )}
      </section>
    </AuthShell>
  );
}
