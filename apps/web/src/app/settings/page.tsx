"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { VendorGuard } from "@/components/VendorGuard";
import { VendorShell } from "@/components/shells/VendorShell";
import { Icon, LANGUAGE_LABELS } from "@/components/ui/BrandPrimitives";
import { fetchAuthMe, type AuthMe } from "@/lib/api";
import { isAuthConfigured, signOut } from "@/lib/auth";

function SettingsContent() {
  const router = useRouter();
  const [me, setMe] = useState<AuthMe | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const authConfigured = isAuthConfigured();

  useEffect(() => {
    void fetchAuthMe().then((res) => {
      if (res.ok) setMe(res.me);
      else setError(res.reason);
      setLoading(false);
    });
  }, []);

  async function handleSignOut() {
    await signOut();
    router.replace("/sign-in");
  }

  return (
    <VendorShell>
      <section className="flex flex-col gap-1">
        <h1 className="font-display text-display-lg-mobile text-deep-forest lg:text-display-lg">
          Settings
        </h1>
        <p className="max-w-prose font-body text-body-md text-muted-text">
          Your business profile and account information. Profile editing endpoints have not been
          added to the backend yet, so details below are read-only.
        </p>
      </section>

      {loading ? (
        <div className="h-44 animate-pulse rounded-lg border-2 border-deep-forest bg-soft-sand" />
      ) : error ? (
        <div
          role="alert"
          className="rounded-lg border-2 border-deep-forest bg-terracotta-soft p-5 text-on-terracotta-soft"
        >
          {error}
        </div>
      ) : me ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <section className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow lg:col-span-7">
            <h2 className="font-headline text-headline-sm text-deep-forest">Business profile</h2>
            <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <dt className="font-label text-label-sm uppercase text-muted-text">Business name</dt>
                <dd className="font-title text-title-md text-deep-forest">
                  {me.vendor?.business_name ?? "Not registered"}
                </dd>
              </div>
              <div>
                <dt className="font-label text-label-sm uppercase text-muted-text">
                  Default language
                </dt>
                <dd className="font-body text-body-md text-on-surface">
                  {LANGUAGE_LABELS[me.vendor?.default_language ?? me.preferred_language] ??
                    me.preferred_language}
                </dd>
              </div>
              <div>
                <dt className="font-label text-label-sm uppercase text-muted-text">Account name</dt>
                <dd className="font-body text-body-md text-on-surface">{me.full_name || "—"}</dd>
              </div>
              <div>
                <dt className="font-label text-label-sm uppercase text-muted-text">Email</dt>
                <dd className="font-body text-body-md text-on-surface">{me.email ?? "—"}</dd>
              </div>
            </dl>
          </section>

          <section className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow lg:col-span-5">
            <h2 className="font-headline text-headline-sm text-deep-forest">Session</h2>
            <p className="font-body text-body-sm text-muted-text">
              Authentication source:{" "}
              <strong className="text-deep-forest">{me.identity_source}</strong>
            </p>
            {authConfigured ? (
              <button
                type="button"
                onClick={() => void handleSignOut()}
                className="inline-flex w-full items-center justify-center gap-2 rounded border-2 border-deep-forest bg-terracotta-soft px-4 py-2.5 font-label text-label-lg text-on-terracotta-soft hover:bg-terracotta-tint"
              >
                <Icon name="logout" className="text-title-md" />
                <span>Sign out</span>
              </button>
            ) : (
              <p className="rounded border-2 border-dashed border-nigerian-gold bg-warm-ivory p-3 font-body text-body-sm text-muted-text">
                Running with the local development auth bypass.
              </p>
            )}
          </section>
        </div>
      ) : null}
    </VendorShell>
  );
}

export default function SettingsPage() {
  return (
    <VendorGuard>
      <SettingsContent />
    </VendorGuard>
  );
}
