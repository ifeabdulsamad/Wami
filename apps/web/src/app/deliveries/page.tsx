"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import {
  createDelivery,
  fetchAuthMe,
  fetchDeliveries,
  type AuthMe,
  type DeliverySummary,
} from "@/lib/api";
import { getStoredSession, isAuthConfigured, signOut } from "@/lib/auth";

const STATUS_LABELS: Record<string, string> = {
  awaiting_address: "Awaiting address",
  address_confirmed: "Address confirmed",
  assigned: "Assigned",
  picked_up: "Picked up",
  in_transit: "In transit",
  arrived: "Arrived",
  delivered: "Delivered",
  delivery_failed: "Delivery failed",
  cancelled: "Cancelled",
};

const VERIFICATION_LABELS: Record<string, string> = {
  pending: "Not started",
  in_progress: "In progress",
  candidate_found: "Location found",
  awaiting_confirmation: "Awaiting confirmation",
  confirmed: "Confirmed by customer",
  needs_review: "Needs review",
  failed: "Failed",
};

export default function DeliveriesPage() {
  const router = useRouter();
  const [items, setItems] = useState<DeliverySummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [identity, setIdentity] = useState<AuthMe | null>(null);
  const authConfigured = isAuthConfigured();

  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [description, setDescription] = useState("");
  const [orderReference, setOrderReference] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const load = useCallback(async () => {
    const result = await fetchDeliveries();
    if (result.ok) {
      setItems(result.items);
      setError(null);
    } else {
      setError(result.reason);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    // Without a stored session there is nothing to send, so ask for a sign in instead of
    // rendering a page that can only fail with 401. When auth is not configured at all the
    // API decides, which is the development bypass case.
    if (authConfigured && !getStoredSession()) {
      router.replace("/sign-in");
      return;
    }
    void load();
    void fetchAuthMe().then((result) => {
      if (result.ok) setIdentity(result.me);
    });
  }, [authConfigured, load, router]);

  const logout = useCallback(async () => {
    await signOut();
    router.replace("/sign-in");
  }, [router]);

  const submit = useCallback(async () => {
    setSubmitting(true);
    setFormError(null);
    const result = await createDelivery({
      customer: { full_name: fullName, phone_number: phone || null, preferred_language: "en" },
      address: { original_description: description },
      order_reference: orderReference || null,
    });
    setSubmitting(false);
    if (result.ok) {
      setFullName("");
      setPhone("");
      setDescription("");
      setOrderReference("");
      await load();
    } else {
      setFormError(result.reason);
    }
  }, [description, fullName, load, orderReference, phone]);

  return (
    <main className="mx-auto min-h-screen w-full max-w-4xl px-4 pb-16 pt-8 sm:px-6">
      <div
        aria-hidden
        className="h-2 w-full bg-[repeating-linear-gradient(90deg,#123C32_0px,#123C32_18px,#D9A441_18px,#D9A441_36px,#C87553_36px,#C87553_54px,#FAF8F2_54px,#FAF8F2_72px)]"
      />

      <header className="pt-6">
        <p className="font-label text-label-md uppercase tracking-[0.2em] text-muted-text">
          Vendor
        </p>
        <h1 className="mt-1 font-display text-display-lg-mobile text-deep-forest sm:text-display-lg">
          Deliveries
        </h1>
        <p className="mt-2 font-body text-body-md text-muted-text">
          Every delivery keeps the customer&apos;s own words until they confirm a destination.
        </p>
        {identity ? (
          <p className="mt-3 font-body text-body-sm text-muted-text">
            Signed in as {identity.full_name || identity.email || identity.id}
            {identity.vendor ? ` (${identity.vendor.business_name})` : ""}.{" "}
            <button type="button" onClick={logout} className="underline">
              Sign out
            </button>
          </p>
        ) : null}
      </header>

      {!authConfigured ? (
        <p
          role="status"
          className="mt-4 rounded-md border-2 border-dashed border-nigerian-gold bg-warm-ivory p-3 font-body text-body-sm text-muted-text"
        >
          Sign in is not configured in this build: set NEXT_PUBLIC_SUPABASE_URL and
          NEXT_PUBLIC_SUPABASE_ANON_KEY in apps/web/.env.local. Requests currently rely on the
          API&apos;s development bypass.
        </p>
      ) : null}

      <section className="mt-8 rounded-lg border-2 border-outline-variant bg-surface p-5 shadow-card-soft">
        <h2 className="font-headline text-headline-sm text-deep-forest">New delivery</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <label className="block">
            <span className="font-label text-label-md text-muted-text">Customer name</span>
            <input
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
              placeholder="Aisha Bello"
            />
          </label>
          <label className="block">
            <span className="font-label text-label-md text-muted-text">Phone (optional)</span>
            <input
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
              className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
              placeholder="+2348012345678"
            />
          </label>
          <label className="block sm:col-span-2">
            <span className="font-label text-label-md text-muted-text">
              Where is it? Exactly as the customer said it
            </span>
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={2}
              className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
              placeholder="my house dey behind the filling station for Tanke"
            />
          </label>
          <label className="block">
            <span className="font-label text-label-md text-muted-text">Order reference (optional)</span>
            <input
              value={orderReference}
              onChange={(event) => setOrderReference(event.target.value)}
              className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
              placeholder="ORD-8821"
            />
          </label>
        </div>

        <div className="mt-4 flex items-center gap-3">
          <button
            type="button"
            onClick={submit}
            disabled={submitting || !fullName.trim() || !description.trim()}
            className="rounded-lg bg-deep-forest px-4 py-2 font-label text-label-md text-warm-ivory disabled:opacity-50"
          >
            Create delivery
          </button>
          {formError ? (
            <span role="alert" className="font-body text-body-sm text-terracotta">
              {formError}
            </span>
          ) : null}
        </div>
      </section>

      <section className="mt-8">
        <h2 className="font-headline text-headline-sm text-deep-forest">Recent deliveries</h2>

        {loading ? (
          <p className="mt-3 font-body text-body-md text-muted-text">Loading...</p>
        ) : error ? (
          <p className="mt-3 font-body text-body-md text-terracotta" role="alert">
            {error}
          </p>
        ) : items.length === 0 ? (
          <p className="mt-3 font-body text-body-md text-muted-text">
            No deliveries yet. Create one above.
          </p>
        ) : (
          <ul className="mt-3 space-y-3">
            {items.map((item) => (
              <li key={item.id}>
                <Link
                  href={`/deliveries/${item.id}`}
                  className="block rounded-lg border-2 border-outline-variant bg-surface p-4 hover:border-deep-forest"
                >
                  <span className="flex flex-wrap items-baseline justify-between gap-2">
                    <span className="font-headline text-headline-sm text-deep-forest">
                      {item.reference}
                    </span>
                    <span className="font-label text-label-md text-muted-text">
                      {STATUS_LABELS[item.status] ?? item.status}
                    </span>
                  </span>
                  <span className="mt-1 block font-body text-body-md text-muted-text">
                    {item.customer.full_name} ·{" "}
                    {VERIFICATION_LABELS[item.address.verification_status] ??
                      item.address.verification_status}
                  </span>
                  <span className="mt-2 block border-l-4 border-nigerian-gold pl-3 font-body text-body-md text-deep-forest">
                    {item.address.original_description}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}
