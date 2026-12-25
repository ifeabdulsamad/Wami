"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { VendorShell } from "@/components/shells/VendorShell";
import { Icon } from "@/components/ui/BrandPrimitives";
import { DeliveryStatusBadge, VerificationBadge } from "@/components/ui/StatusBadge";
import { fetchAuthMe, fetchDeliveries, type AuthMe, type DeliverySummary } from "@/lib/api";

function formatRelative(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  const diffMs = Date.now() - date.getTime();
  const diffHours = Math.floor(diffMs / 3_600_000);
  if (diffHours < 1) return "Just now";
  if (diffHours < 24) return "Today";
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays === 1) return "Yesterday";
  return `${diffDays} days ago`;
}

export function VendorDashboard() {
  const [items, setItems] = useState<DeliverySummary[]>([]);
  const [identity, setIdentity] = useState<AuthMe | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    const [deliveriesRes, meRes] = await Promise.all([fetchDeliveries(), fetchAuthMe()]);
    if (meRes.ok) setIdentity(meRes.me);
    if (deliveriesRes.ok) {
      setItems(deliveriesRes.items);
    } else {
      setError(deliveriesRes.reason);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const total = items.length;
  const confirmed = items.filter((d) => d.address.verification_status === "confirmed").length;
  const needsAttention = items.filter((d) =>
    ["needs_review", "failed"].includes(d.address.verification_status),
  ).length;
  const awaiting = items.filter((d) =>
    ["pending", "in_progress", "candidate_found", "awaiting_confirmation"].includes(
      d.address.verification_status,
    ),
  ).length;
  const unconfirmedCount = total - confirmed;
  const pendingItems = items
    .filter((d) => d.address.verification_status !== "confirmed")
    .slice(0, 4);
  const recentItems = items.slice(0, 5);
  const vendorName = identity?.vendor?.business_name || identity?.full_name || "Vendor";

  return (
    <VendorShell>
      {/* Page Title */}
      <h1 className="font-display text-display-lg-mobile text-deep-forest lg:text-display-lg">
        Overview
      </h1>

      {/* Welcome Banner (Deep Forest + Nigerian Gold offset) */}
      <section className="flex flex-col items-start justify-between gap-4 rounded-lg border-2 border-deep-forest bg-deep-forest p-6 text-on-deep-forest wami-btn-shadow-gold sm:flex-row sm:items-center">
        <div className="flex flex-col gap-1">
          <h2 className="font-headline text-headline-md text-on-deep-forest">
            Welcome back, {vendorName}
          </h2>
          <p className="font-body text-body-md text-muted-sage">
            {loading
              ? "Loading your delivery verification status..."
              : total === 0
                ? "Create your first delivery to send a customer verification link."
                : `${unconfirmedCount} of ${total} ${total === 1 ? "delivery doesn't" : "deliveries don't"} have a confirmed location yet.`}
          </p>
        </div>

        <Link
          href="/deliveries/new"
          className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded border-2 border-deep-forest bg-nigerian-gold px-5 py-2.5 font-label text-label-lg text-on-nigerian-gold transition-colors hover:bg-gold-tint"
        >
          <Icon name="add" className="text-title-md" />
          <span>Create Delivery</span>
        </Link>
      </section>

      {/* KPI Row (100% live counts from GET /api/v1/deliveries) */}
      <section aria-label="Verification summary" className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <article className="flex flex-col gap-1 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow-sm">
          <span className="font-label text-label-md text-muted-text">Total deliveries</span>
          <span className="font-display text-display-lg tabular-nums text-deep-forest">
            {loading ? "—" : total}
          </span>
        </article>

        <article className="flex flex-col gap-1 rounded-lg border-2 border-deep-forest bg-gold-tint p-5 wami-card-shadow-sm">
          <span className="font-label text-label-md text-on-gold-tint">Awaiting verification</span>
          <span className="font-display text-display-lg tabular-nums text-on-gold-tint">
            {loading ? "—" : awaiting}
          </span>
        </article>

        <article className="flex flex-col gap-1 rounded-lg border-2 border-deep-forest bg-muted-sage p-5 wami-card-shadow-sm">
          <span className="font-label text-label-md text-on-muted-sage">Verified locations</span>
          <span className="font-display text-display-lg tabular-nums text-emerald">
            {loading ? "—" : confirmed}
          </span>
        </article>

        <article className="flex flex-col gap-1 rounded-lg border-2 border-deep-forest bg-terracotta-tint p-5 wami-card-shadow-sm">
          <span className="font-label text-label-md text-on-terracotta-tint">Need attention</span>
          <span className="font-display text-display-lg tabular-nums text-on-terracotta-tint">
            {loading ? "—" : needsAttention}
          </span>
        </article>
      </section>

      {error ? (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-lg border-2 border-deep-forest bg-terracotta-soft p-4 text-on-terracotta-soft"
        >
          <div className="flex items-center gap-2">
            <Icon name="error" className="text-title-md" />
            <span className="font-body text-body-md">{error}</span>
          </div>
          <button
            type="button"
            onClick={() => void load()}
            className="rounded border-2 border-deep-forest bg-surface px-3 py-1 font-label text-label-md text-deep-forest"
          >
            Retry
          </button>
        </div>
      ) : null}

      {/* Main Split: Pending Verifications + Quick Create Card */}
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-12">
        <div className="flex flex-col gap-6 lg:col-span-8">
          <section className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow sm:p-6">
            <div>
              <h2 className="font-headline text-headline-sm text-deep-forest">
                Pending location verifications
              </h2>
              <p className="font-body text-body-sm text-muted-text">
                Resolve these first so riders can find the customer.
              </p>
            </div>

            {loading ? (
              <p className="font-body text-body-md text-muted-text">Loading deliveries...</p>
            ) : pendingItems.length === 0 ? (
              <div className="rounded-md border-2 border-dashed border-outline-variant bg-warm-ivory p-4 text-center">
                <p className="font-body text-body-md text-muted-text">
                  {total === 0
                    ? "No deliveries yet. Create one to start verifying customer locations."
                    : "All current deliveries have confirmed locations."}
                </p>
              </div>
            ) : (
              <ul className="divide-y divide-outline-variant">
                {pendingItems.map((item) => (
                  <li
                    key={item.id}
                    className="flex flex-col justify-between gap-3 py-3 first:pt-0 last:pb-0 sm:flex-row sm:items-center"
                  >
                    <div className="min-w-0">
                      <p className="font-title text-title-md text-deep-forest">
                        <span className="font-mono text-mono-sm">{item.reference}</span> ·{" "}
                        {item.customer.full_name}
                      </p>
                      <p className="truncate font-body text-body-sm text-muted-text">
                        {item.address.original_description}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <VerificationBadge status={item.address.verification_status} />
                      <Link
                        href={`/deliveries/${item.id}`}
                        className="rounded border-2 border-deep-forest bg-surface px-3 py-1 font-label text-label-md text-deep-forest hover:bg-soft-sand"
                      >
                        Open
                      </Link>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* Recent Deliveries */}
          <section className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow sm:p-6">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-headline text-headline-sm text-deep-forest">Recent deliveries</h2>
              <Link
                href="/deliveries"
                className="font-label text-label-md text-emerald underline hover:text-deep-forest"
              >
                View all
              </Link>
            </div>

            {recentItems.length === 0 ? (
              <p className="font-body text-body-md text-muted-text">
                {loading ? "Loading..." : "No deliveries recorded yet."}
              </p>
            ) : (
              <>
                <div className="hidden overflow-x-auto lg:block">
                  <table className="w-full border-collapse text-left">
                    <thead>
                      <tr className="border-b-2 border-deep-forest text-muted-text">
                        <th className="py-2 pr-3 font-label text-label-sm uppercase">Reference</th>
                        <th className="py-2 pr-3 font-label text-label-sm uppercase">Customer</th>
                        <th className="py-2 pr-3 font-label text-label-sm uppercase">
                          Verification
                        </th>
                        <th className="py-2 pr-3 font-label text-label-sm uppercase">Delivery</th>
                        <th className="py-2 pr-3 font-label text-label-sm uppercase">Created</th>
                        <th className="py-2 text-right font-label text-label-sm uppercase">
                          Action
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-outline-variant">
                      {recentItems.map((item) => (
                        <tr key={item.id} className="hover:bg-warm-ivory">
                          <td className="py-3 pr-3 font-mono text-mono-sm font-bold tabular-nums text-deep-forest">
                            {item.reference}
                          </td>
                          <td className="py-3 pr-3 font-body text-body-sm text-on-surface">
                            {item.customer.full_name}
                          </td>
                          <td className="py-3 pr-3">
                            <VerificationBadge status={item.address.verification_status} />
                          </td>
                          <td className="py-3 pr-3">
                            <DeliveryStatusBadge status={item.status} />
                          </td>
                          <td className="py-3 pr-3 font-body text-body-sm text-muted-text">
                            {formatRelative(item.created_at)}
                          </td>
                          <td className="py-3 text-right">
                            <Link
                              href={`/deliveries/${item.id}`}
                              className="font-label text-label-md text-emerald underline hover:text-deep-forest"
                            >
                              View
                            </Link>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <ul className="flex flex-col gap-3 lg:hidden">
                  {recentItems.map((item) => (
                    <li key={item.id}>
                      <Link
                        href={`/deliveries/${item.id}`}
                        className="flex flex-col gap-2 rounded-md border-2 border-deep-forest bg-warm-ivory p-3.5"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-mono-sm font-bold text-deep-forest">
                            {item.reference}
                          </span>
                          <span className="font-body text-body-sm text-muted-text">
                            {formatRelative(item.created_at)}
                          </span>
                        </div>
                        <p className="font-title text-title-md text-deep-forest">
                          {item.customer.full_name}
                        </p>
                        <div className="flex flex-wrap gap-2">
                          <VerificationBadge status={item.address.verification_status} />
                          <DeliveryStatusBadge status={item.status} />
                        </div>
                      </Link>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </section>
        </div>

        {/* Right rail: Quick Create + Tip card */}
        <aside className="flex flex-col gap-6 lg:col-span-4">
          <section className="flex flex-col gap-3 rounded-lg border-2 border-deep-forest bg-nigerian-gold p-5 wami-card-shadow">
            <h2 className="font-headline text-headline-sm text-on-nigerian-gold">Quick create</h2>
            <p className="font-body text-body-md text-on-nigerian-gold">
              Add a customer&apos;s name and landmark description. Wámi guides them to confirm the
              exact spot.
            </p>
            <Link
              href="/deliveries/new"
              className="mt-1 inline-flex w-full items-center justify-center gap-2 rounded border-2 border-deep-forest bg-emerald px-4 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest"
            >
              <Icon name="add" className="text-title-md" />
              <span>Create Delivery</span>
            </Link>
          </section>

          <section className="flex flex-col gap-3 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow">
            <h2 className="font-headline text-headline-sm text-deep-forest">Verification rules</h2>
            <ul className="flex flex-col gap-2.5 font-body text-body-sm text-muted-text">
              <li className="flex items-start gap-2">
                <Icon name="lock" className="mt-0.5 shrink-0 text-title-md text-deep-forest" />
                <span>Original customer words are kept verbatim and never overwritten.</span>
              </li>
              <li className="flex items-start gap-2">
                <Icon name="verified" className="mt-0.5 shrink-0 text-title-md text-emerald" />
                <span>Only an explicit customer action marks a destination confirmed.</span>
              </li>
              <li className="flex items-start gap-2">
                <Icon name="translate" className="mt-0.5 shrink-0 text-title-md text-deep-forest" />
                <span>Supports English, Yorùbá, Nigerian Pidgin, and Hausa descriptions.</span>
              </li>
            </ul>
          </section>
        </aside>
      </div>
    </VendorShell>
  );
}
