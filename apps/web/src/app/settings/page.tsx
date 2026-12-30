"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { VendorGuard } from "@/components/VendorGuard";
import { VendorShell } from "@/components/shells/VendorShell";
import { Icon, LANGUAGE_LABELS } from "@/components/ui/BrandPrimitives";
import { fetchAuthMe, updateMyProfile, updateMyVendor, type AuthMe } from "@/lib/api";
import { isAuthConfigured, signOut } from "@/lib/auth";

const LANGUAGES = Object.entries(LANGUAGE_LABELS);

function SettingsContent() {
  const router = useRouter();
  const [me, setMe] = useState<AuthMe | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [fullName, setFullName] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState("en");
  const [businessName, setBusinessName] = useState("");
  const [businessPhone, setBusinessPhone] = useState("");
  const [businessEmail, setBusinessEmail] = useState("");
  const [businessAddress, setBusinessAddress] = useState("");
  const [defaultLanguage, setDefaultLanguage] = useState("en");

  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null);

  const authConfigured = isAuthConfigured();

  useEffect(() => {
    void fetchAuthMe().then((res) => {
      if (res.ok) {
        setMe(res.me);
        setFullName(res.me.full_name || "");
        setPreferredLanguage(res.me.preferred_language || "en");
        setBusinessName(res.me.vendor?.business_name || "");
        setBusinessPhone(res.me.vendor?.business_phone || "");
        setBusinessEmail(res.me.vendor?.business_email || "");
        setBusinessAddress(res.me.vendor?.business_address || "");
        setDefaultLanguage(res.me.vendor?.default_language || "en");
      } else {
        setError(res.reason);
      }
      setLoading(false);
    });
  }, []);

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!fullName.trim()) {
      setSaveError("Account name cannot be blank.");
      return;
    }
    if (me?.vendor && !businessName.trim()) {
      setSaveError("Business name cannot be blank.");
      return;
    }

    setSaving(true);
    setSaveError(null);
    setSaveSuccess(null);

    const profileRes = await updateMyProfile({
      full_name: fullName.trim(),
      preferred_language: preferredLanguage,
    });
    if (!profileRes.ok) {
      setSaving(false);
      setSaveError(profileRes.reason);
      return;
    }

    if (me?.vendor) {
      const vendorRes = await updateMyVendor({
        business_name: businessName.trim(),
        business_phone: businessPhone.trim() || null,
        business_email: businessEmail.trim() || null,
        business_address: businessAddress.trim() || null,
        default_language: defaultLanguage,
      });
      if (!vendorRes.ok) {
        setSaving(false);
        setSaveError(vendorRes.reason);
        return;
      }
      setMe((prev) =>
        prev
          ? {
              ...prev,
              full_name: fullName.trim(),
              preferred_language: preferredLanguage,
              vendor: vendorRes.vendor ?? prev.vendor,
            }
          : prev,
      );
    }

    setSaving(false);
    setSaveSuccess("Settings saved.");
  }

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
          Manage your business profile, default customer verification language, and session.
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
          <form
            onSubmit={handleSave}
            className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow lg:col-span-7"
          >
            <h2 className="font-headline text-headline-sm text-deep-forest">
              Business &amp; account profile
            </h2>

            {saveError ? (
              <div
                role="alert"
                className="rounded-md border-2 border-deep-forest bg-terracotta-soft p-3 font-body text-body-sm text-on-terracotta-soft"
              >
                {saveError}
              </div>
            ) : null}

            {saveSuccess ? (
              <div
                role="status"
                className="rounded-md border-2 border-emerald bg-muted-sage p-3 font-body text-body-sm text-on-muted-sage"
              >
                {saveSuccess}
              </div>
            ) : null}

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-md text-deep-forest">Account name</span>
                <input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md"
                />
              </label>

              <label className="flex flex-col gap-1">
                <span className="font-label text-label-md text-deep-forest">
                  Account language
                </span>
                <select
                  value={preferredLanguage}
                  onChange={(e) => setPreferredLanguage(e.target.value)}
                  className="rounded-md border-2 border-deep-forest bg-warm-ivory px-3 py-2 font-body text-body-md"
                >
                  {LANGUAGES.map(([code, label]) => (
                    <option key={code} value={code}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            {me.vendor ? (
              <>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <label className="flex flex-col gap-1">
                    <span className="font-label text-label-md text-deep-forest">
                      Business name
                    </span>
                    <input
                      value={businessName}
                      onChange={(e) => setBusinessName(e.target.value)}
                      className="rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md"
                    />
                  </label>

                  <label className="flex flex-col gap-1">
                    <span className="font-label text-label-md text-deep-forest">
                      Default verification language
                    </span>
                    <select
                      value={defaultLanguage}
                      onChange={(e) => setDefaultLanguage(e.target.value)}
                      className="rounded-md border-2 border-deep-forest bg-warm-ivory px-3 py-2 font-body text-body-md"
                    >
                      {LANGUAGES.map(([code, label]) => (
                        <option key={code} value={code}>
                          {label}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <label className="flex flex-col gap-1">
                    <span className="font-label text-label-md text-deep-forest">
                      Business phone
                    </span>
                    <input
                      value={businessPhone}
                      onChange={(e) => setBusinessPhone(e.target.value)}
                      placeholder="+234 803 000 0000"
                      className="rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md"
                    />
                  </label>

                  <label className="flex flex-col gap-1">
                    <span className="font-label text-label-md text-deep-forest">
                      Business email
                    </span>
                    <input
                      type="email"
                      value={businessEmail}
                      onChange={(e) => setBusinessEmail(e.target.value)}
                      placeholder="orders@business.ng"
                      className="rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md"
                    />
                  </label>
                </div>

                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-md text-deep-forest">
                    Business address
                  </span>
                  <input
                    value={businessAddress}
                    onChange={(e) => setBusinessAddress(e.target.value)}
                    placeholder="Tanke Junction, Ilorin"
                    className="rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md"
                  />
                </label>
              </>
            ) : null}

            <div className="pt-2">
              <button
                type="submit"
                disabled={saving}
                className="inline-flex items-center justify-center gap-2 rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest disabled:opacity-60"
              >
                {saving ? (
                  <Icon name="progress_activity" className="animate-spin text-title-md" />
                ) : (
                  <Icon name="save" className="text-title-md" />
                )}
                <span>{saving ? "Saving..." : "Save settings"}</span>
              </button>
            </div>
          </form>

          <section className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow lg:col-span-5">
            <h2 className="font-headline text-headline-sm text-deep-forest">Session</h2>
            <p className="font-body text-body-sm text-muted-text">
              Signed in email: <strong className="text-deep-forest">{me.email ?? "—"}</strong>
            </p>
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
