"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";

import { VendorGuard } from "@/components/VendorGuard";
import { VendorShell } from "@/components/shells/VendorShell";
import { Icon } from "@/components/ui/BrandPrimitives";
import { fetchRiders, type RiderProfile } from "@/lib/api";

type AvailabilityFilter = "all" | "available" | "busy" | "offline";

const AVAILABILITY_STYLES: Record<string, string> = {
  available: "bg-emerald text-on-emerald",
  busy: "bg-nigerian-gold text-on-nigerian-gold",
  offline: "bg-soft-sand text-on-soft-sand",
};

const AVAILABILITY_LABELS: Record<string, string> = {
  available: "Available",
  busy: "Busy",
  offline: "Offline",
};

function RidersContent() {
  const [riders, setRiders] = useState<RiderProfile[]>([]);
  const [filter, setFilter] = useState<AvailabilityFilter>("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    const res = await fetchRiders();
    if (res.ok) {
      setRiders(res.items);
      setError(null);
    } else {
      setError(res.reason);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const counts = useMemo(() => {
    return riders.reduce(
      (acc, rider) => {
        if (rider.availability_status === "available") acc.available += 1;
        else if (rider.availability_status === "busy") acc.busy += 1;
        else acc.offline += 1;
        return acc;
      },
      { available: 0, busy: 0, offline: 0 },
    );
  }, [riders]);

  const filtered = useMemo(() => {
    if (filter === "all") return riders;
    return riders.filter((rider) => rider.availability_status === filter);
  }, [filter, riders]);

  return (
    <VendorShell>
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-display-lg-mobile text-deep-forest lg:text-display-lg">
            Riders
          </h1>
          <p className="mt-1 max-w-prose font-body text-body-md text-muted-text">
            Registered delivery riders and their live availability. Assign an available rider from
            any delivery detail page.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          className="inline-flex items-center gap-2 rounded border-2 border-deep-forest bg-surface px-4 py-2 font-label text-label-md text-deep-forest wami-btn-shadow hover:bg-soft-sand"
        >
          <Icon name="refresh" className="text-title-md" />
          <span>Refresh</span>
        </button>
      </section>

      {/* KPI Strip */}
      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded-lg border-2 border-deep-forest bg-surface p-4 wami-card-shadow-sm">
          <div className="font-label text-label-sm uppercase text-muted-text">Total riders</div>
          <div className="mt-1 font-headline text-headline-md text-deep-forest">
            {riders.length}
          </div>
        </div>
        <div className="rounded-lg border-2 border-deep-forest bg-muted-sage p-4 wami-card-shadow-sm">
          <div className="font-label text-label-sm uppercase text-deep-forest">Available</div>
          <div className="mt-1 font-headline text-headline-md text-deep-forest">
            {counts.available}
          </div>
        </div>
        <div className="rounded-lg border-2 border-deep-forest bg-gold-soft p-4 wami-card-shadow-sm">
          <div className="font-label text-label-sm uppercase text-on-gold-soft">Busy</div>
          <div className="mt-1 font-headline text-headline-md text-deep-forest">{counts.busy}</div>
        </div>
        <div className="rounded-lg border-2 border-deep-forest bg-soft-sand p-4 wami-card-shadow-sm">
          <div className="font-label text-label-sm uppercase text-muted-text">Offline</div>
          <div className="mt-1 font-headline text-headline-md text-deep-forest">
            {counts.offline}
          </div>
        </div>
      </section>

      {/* Filter Pills */}
      <div className="flex flex-wrap gap-2" role="group" aria-label="Filter riders by availability">
        {(["all", "available", "busy", "offline"] as const).map((key) => {
          const active = filter === key;
          return (
            <button
              key={key}
              type="button"
              onClick={() => setFilter(key)}
              className={`rounded-full border-2 border-deep-forest px-4 py-1.5 font-label text-label-md transition-colors ${
                active
                  ? "bg-deep-forest text-on-deep-forest"
                  : "bg-surface text-deep-forest hover:bg-soft-sand"
              }`}
            >
              {key === "all" ? `All (${riders.length})` : AVAILABILITY_LABELS[key]}
            </button>
          );
        })}
      </div>

      {loading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          <div className="h-36 animate-pulse rounded-lg border-2 border-deep-forest bg-soft-sand" />
          <div className="h-36 animate-pulse rounded-lg border-2 border-deep-forest bg-soft-sand" />
          <div className="h-36 animate-pulse rounded-lg border-2 border-deep-forest bg-soft-sand" />
        </div>
      ) : error ? (
        <div
          role="alert"
          className="rounded-lg border-2 border-deep-forest bg-terracotta-soft p-5 text-on-terracotta-soft"
        >
          {error}
        </div>
      ) : filtered.length === 0 ? (
        <div className="flex flex-col items-center gap-3 rounded-lg border-2 border-dashed border-deep-forest bg-surface p-10 text-center">
          <Icon name="two_wheeler" className="text-display-lg text-muted-text" />
          <p className="font-body text-body-md text-muted-text">
            {riders.length === 0
              ? "No riders registered yet. Share the rider sign-up flow so riders can onboard."
              : "No riders match this availability filter."}
          </p>
          {riders.length === 0 ? (
            <Link
              href="/register"
              className="rounded border-2 border-deep-forest bg-emerald px-4 py-2 font-label text-label-md text-on-emerald"
            >
              Open registration
            </Link>
          ) : null}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filtered.map((rider) => (
            <article
              key={rider.id}
              className="flex flex-col justify-between gap-4 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow-sm"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <h2 className="truncate font-headline text-headline-sm text-deep-forest">
                    {rider.full_name || "Unnamed rider"}
                  </h2>
                  <p className="mt-0.5 font-body text-body-sm text-muted-text">
                    {rider.vehicle_type || "Vehicle not specified"}
                    {rider.vehicle_registration ? ` · ${rider.vehicle_registration}` : ""}
                  </p>
                </div>
                <span
                  className={`shrink-0 rounded-full px-3 py-1 font-label text-label-sm ${
                    AVAILABILITY_STYLES[rider.availability_status] ?? "bg-soft-sand text-on-soft-sand"
                  }`}
                >
                  {AVAILABILITY_LABELS[rider.availability_status] ?? rider.availability_status}
                </span>
              </div>

              <div className="flex items-center justify-between gap-2 border-t border-outline-variant pt-3">
                {rider.phone_number ? (
                  <a
                    href={`tel:${rider.phone_number}`}
                    className="inline-flex items-center gap-1.5 font-label text-label-md text-emerald underline"
                  >
                    <Icon name="call" className="text-label-lg" />
                    <span>{rider.phone_number}</span>
                  </a>
                ) : (
                  <span className="font-body text-body-sm text-muted-text">No phone on file</span>
                )}
                <Link
                  href="/deliveries"
                  className="rounded border border-deep-forest bg-warm-ivory px-3 py-1 font-label text-label-sm text-deep-forest hover:bg-soft-sand"
                >
                  Assign in deliveries
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </VendorShell>
  );
}

export default function RidersPage() {
  return (
    <VendorGuard>
      <RidersContent />
    </VendorGuard>
  );
}
