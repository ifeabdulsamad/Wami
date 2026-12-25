"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";

import { VendorGuard } from "@/components/VendorGuard";
import { VendorShell } from "@/components/shells/VendorShell";
import { Icon } from "@/components/ui/BrandPrimitives";
import { DeliveryStatusBadge, VerificationBadge } from "@/components/ui/StatusBadge";
import { fetchDeliveries, type DeliverySummary } from "@/lib/api";

type FilterKey =
  | "all"
  | "confirmed"
  | "needs_review"
  | "in_progress"
  | "candidate_found"
  | "pending";

function matchesFilter(item: DeliverySummary, filter: FilterKey): boolean {
  const status = item.address.verification_status;
  if (filter === "all") return true;
  if (filter === "needs_review") return status === "needs_review" || status === "failed";
  if (filter === "candidate_found") {
    return status === "candidate_found" || status === "awaiting_confirmation";
  }
  return status === filter;
}

function formatDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString("en-NG", { day: "numeric", month: "short" });
}

function DeliveriesListContent() {
  const [items, setItems] = useState<DeliverySummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState<FilterKey>("all");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    const result = await fetchDeliveries();
    if (result.ok) {
      setItems(result.items);
    } else {
      setError(result.reason);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const counts = useMemo(
    () => ({
      all: items.length,
      confirmed: items.filter((d) => matchesFilter(d, "confirmed")).length,
      needs_review: items.filter((d) => matchesFilter(d, "needs_review")).length,
      in_progress: items.filter((d) => matchesFilter(d, "in_progress")).length,
      candidate_found: items.filter((d) => matchesFilter(d, "candidate_found")).length,
      pending: items.filter((d) => matchesFilter(d, "pending")).length,
    }),
    [items],
  );

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return items.filter((item) => {
      if (!matchesFilter(item, filter)) return false;
      if (!q) return true;
      return (
        item.reference.toLowerCase().includes(q) ||
        item.customer.full_name.toLowerCase().includes(q) ||
        (item.order_reference ?? "").toLowerCase().includes(q) ||
        item.address.original_description.toLowerCase().includes(q)
      );
    });
  }, [filter, items, search]);

  const filterChips: Array<{ key: FilterKey; label: string }> = [
    { key: "all", label: `All (${counts.all})` },
    { key: "confirmed", label: `Confirmed (${counts.confirmed})` },
    { key: "needs_review", label: `Needs review (${counts.needs_review})` },
    { key: "in_progress", label: `In conversation (${counts.in_progress})` },
    { key: "candidate_found", label: `Location found (${counts.candidate_found})` },
    { key: "pending", label: `Awaiting (${counts.pending})` },
  ];

  return (
    <VendorShell>
      {/* Page Heading & Create CTA */}
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div className="flex flex-col gap-1">
          <h1 className="font-display text-display-lg-mobile text-deep-forest lg:text-display-lg">
            Deliveries
          </h1>
          <p className="max-w-prose font-body text-body-md text-muted-text">
            View, search, and track location verification across all customer deliveries. Confirmed
            pins are clearly separated from unverified descriptions.
          </p>
        </div>

        <Link
          href="/deliveries/new"
          className="inline-flex shrink-0 items-center justify-center gap-1.5 whitespace-nowrap rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow transition-colors hover:bg-deep-forest"
        >
          <Icon name="add" className="text-title-md" />
          <span>Create Delivery</span>
        </Link>
      </section>

      {/* Search & Status Filter Toolbar */}
      <section
        aria-label="Search and filter deliveries"
        className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-4 wami-card-shadow sm:p-5"
      >
        <div className="relative max-w-xl">
          <Icon
            name="search"
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-title-md text-muted-text"
          />
          <label htmlFor="delivery-search" className="sr-only">
            Search deliveries
          </label>
          <input
            id="delivery-search"
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search by reference, customer, order, or landmark..."
            className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory py-2.5 pl-10 pr-4 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
          />
        </div>

        <div
          className="flex flex-wrap items-center gap-2"
          role="group"
          aria-label="Filter by verification status"
        >
          {filterChips.map((chip) => {
            const active = filter === chip.key;
            return (
              <button
                key={chip.key}
                type="button"
                aria-pressed={active}
                onClick={() => setFilter(chip.key)}
                className={`inline-flex shrink-0 items-center whitespace-nowrap rounded-full border-2 border-deep-forest px-3.5 py-1.5 font-label text-label-md transition-colors ${
                  active
                    ? "bg-nigerian-gold text-on-nigerian-gold"
                    : "bg-surface text-deep-forest hover:bg-soft-sand"
                }`}
              >
                {chip.label}
              </button>
            );
          })}
        </div>
      </section>

      {/* States */}
      {loading ? (
        <div className="flex flex-col gap-3 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow">
          {[1, 2, 3].map((row) => (
            <div key={row} className="h-14 animate-pulse rounded bg-soft-sand" />
          ))}
        </div>
      ) : error ? (
        <section
          role="alert"
          className="flex flex-wrap items-center justify-between gap-4 rounded-lg border-2 border-deep-forest bg-terracotta-soft p-6 text-on-terracotta-soft wami-card-shadow"
        >
          <div className="flex items-start gap-2.5">
            <Icon name="error" className="shrink-0 text-headline-sm" />
            <div>
              <h2 className="font-headline text-headline-sm">Could not load deliveries</h2>
              <p className="mt-1 font-body text-body-md">{error}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => void load()}
            className="rounded border-2 border-deep-forest bg-surface px-4 py-2 font-label text-label-md text-deep-forest wami-btn-shadow-gold"
          >
            Try again
          </button>
        </section>
      ) : filtered.length === 0 ? (
        <section className="flex flex-col items-center gap-3 rounded-lg border-2 border-dashed border-deep-forest bg-surface p-10 text-center">
          <Icon name="local_shipping" className="text-display-lg text-muted-text" />
          <h2 className="font-headline text-headline-sm text-deep-forest">
            {items.length === 0 ? "No deliveries yet" : "No deliveries match your filter"}
          </h2>
          <p className="max-w-md font-body text-body-md text-muted-text">
            {items.length === 0
              ? "Create your first delivery to issue a customer location verification link."
              : "Try clearing the search query or switching to All deliveries."}
          </p>
          {items.length === 0 ? (
            <Link
              href="/deliveries/new"
              className="mt-2 inline-flex items-center gap-1.5 rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest"
            >
              <Icon name="add" className="text-title-md" />
              <span>Create Delivery</span>
            </Link>
          ) : (
            <button
              type="button"
              onClick={() => {
                setSearch("");
                setFilter("all");
              }}
              className="mt-2 rounded border-2 border-deep-forest bg-surface px-4 py-2 font-label text-label-md text-deep-forest hover:bg-soft-sand"
            >
              Clear filters
            </button>
          )}
        </section>
      ) : (
        <>
          {/* Desktop table (lg+ per responsive-specs.md section 4.3) */}
          <section
            aria-label="Deliveries table"
            className="hidden overflow-hidden rounded-lg border-2 border-deep-forest bg-surface wami-card-shadow lg:block"
          >
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left">
                <thead>
                  <tr className="border-b-2 border-deep-forest bg-warm-ivory">
                    <th className="px-4 py-3.5 font-label text-label-sm uppercase tracking-wider text-muted-text">
                      Reference
                    </th>
                    <th className="px-4 py-3.5 font-label text-label-sm uppercase tracking-wider text-muted-text">
                      Customer
                    </th>
                    <th className="px-4 py-3.5 font-label text-label-sm uppercase tracking-wider text-muted-text">
                      Destination &amp; Verification
                    </th>
                    <th className="px-4 py-3.5 font-label text-label-sm uppercase tracking-wider text-muted-text">
                      Verification Status
                    </th>
                    <th className="px-4 py-3.5 font-label text-label-sm uppercase tracking-wider text-muted-text">
                      Delivery Status
                    </th>
                    <th className="px-4 py-3.5 font-label text-label-sm uppercase tracking-wider text-muted-text">
                      Created
                    </th>
                    <th className="px-4 py-3.5 text-right font-label text-label-sm uppercase tracking-wider text-muted-text">
                      Action
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-outline-variant">
                  {filtered.map((item) => {
                    const isConfirmed = item.address.verification_status === "confirmed";
                    return (
                      <tr key={item.id} className="transition-colors hover:bg-warm-ivory">
                        <td className="px-4 py-4 align-top">
                          <span className="font-mono text-mono-sm font-bold tabular-nums text-deep-forest">
                            {item.reference}
                          </span>
                        </td>
                        <td className="px-4 py-4 align-top">
                          <p className="font-label text-label-lg text-deep-forest">
                            {item.customer.full_name}
                          </p>
                          {item.order_reference ? (
                            <p className="font-mono text-mono-sm text-muted-text">
                              {item.order_reference}
                            </p>
                          ) : null}
                        </td>
                        <td className="px-4 py-4 align-top">
                          {isConfirmed ? (
                            <div className="inline-flex max-w-xs flex-col gap-0.5 rounded border-2 border-emerald bg-surface px-3 py-1.5">
                              <span className="font-label text-label-sm uppercase text-emerald">
                                Confirmed pin
                              </span>
                              <span className="font-mono text-mono-sm tabular-nums text-on-surface">
                                {item.address.latitude !== null && item.address.longitude !== null
                                  ? `${item.address.latitude.toFixed(5)}, ${item.address.longitude.toFixed(5)}`
                                  : "Verified by customer"}
                              </span>
                            </div>
                          ) : (
                            <div className="inline-flex max-w-xs flex-col gap-0.5 rounded border-2 border-dashed border-deep-forest bg-warm-ivory px-3 py-1.5">
                              <span className="font-label text-label-sm uppercase text-muted-text">
                                Not verified
                              </span>
                              <span className="line-clamp-2 font-body text-body-sm text-on-surface">
                                {item.address.original_description}
                              </span>
                            </div>
                          )}
                        </td>
                        <td className="px-4 py-4 align-top">
                          <VerificationBadge status={item.address.verification_status} />
                        </td>
                        <td className="px-4 py-4 align-top">
                          <DeliveryStatusBadge status={item.status} />
                        </td>
                        <td className="px-4 py-4 align-top font-body text-body-sm text-muted-text">
                          {formatDate(item.created_at)}
                        </td>
                        <td className="px-4 py-4 text-right align-top">
                          <Link
                            href={`/deliveries/${item.id}`}
                            className="inline-flex items-center rounded border-2 border-deep-forest bg-surface px-3 py-1.5 font-label text-label-md text-deep-forest hover:bg-soft-sand"
                          >
                            View
                          </Link>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          {/* Mobile & Tablet stacked cards (<lg) */}
          <ul className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:hidden">
            {filtered.map((item) => {
              const isConfirmed = item.address.verification_status === "confirmed";
              return (
                <li key={item.id}>
                  <Link
                    href={`/deliveries/${item.id}`}
                    className="flex h-full flex-col gap-3 rounded-lg border-2 border-deep-forest bg-surface p-4 wami-card-shadow-sm hover:bg-warm-ivory"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="font-mono text-mono-sm font-bold text-deep-forest">
                          {item.reference}
                        </span>
                        <h2 className="font-headline text-headline-sm text-deep-forest">
                          {item.customer.full_name}
                        </h2>
                      </div>
                      <span className="font-body text-body-sm text-muted-text">
                        {formatDate(item.created_at)}
                      </span>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <VerificationBadge status={item.address.verification_status} />
                      <DeliveryStatusBadge status={item.status} />
                    </div>

                    {isConfirmed ? (
                      <div className="rounded border-2 border-emerald bg-surface p-2.5">
                        <span className="block font-label text-label-sm uppercase text-emerald">
                          Confirmed pin
                        </span>
                        <span className="font-mono text-mono-sm tabular-nums text-on-surface">
                          {item.address.latitude !== null && item.address.longitude !== null
                            ? `${item.address.latitude.toFixed(5)}, ${item.address.longitude.toFixed(5)}`
                            : "Verified by customer"}
                        </span>
                      </div>
                    ) : (
                      <div className="rounded border-2 border-dashed border-deep-forest bg-warm-ivory p-2.5">
                        <span className="block font-label text-label-sm uppercase text-muted-text">
                          Original description · Not verified
                        </span>
                        <span className="line-clamp-2 font-body text-body-sm text-on-surface">
                          {item.address.original_description}
                        </span>
                      </div>
                    )}
                  </Link>
                </li>
              );
            })}
          </ul>
        </>
      )}
    </VendorShell>
  );
}

export default function DeliveriesPage() {
  return (
    <VendorGuard>
      <DeliveriesListContent />
    </VendorGuard>
  );
}
