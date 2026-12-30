"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { AdireStripe, BrandMark, Icon } from "@/components/ui/BrandPrimitives";
import { NotificationBell } from "@/components/ui/NotificationBell";
import {
  fetchAdminAuditLogs,
  fetchAdminOverview,
  fetchAdminRiders,
  fetchAdminVendors,
  fetchAuthMe,
  setAdminVendorStatus,
  type AdminOverview,
  type AdminVendorItem,
  type AuditLogItem,
  type RiderProfile,
} from "@/lib/api";
import { isAuthConfigured, signOut } from "@/lib/auth";

export default function AdminPage() {
  const router = useRouter();
  const [tab, setTab] = useState<"vendors" | "riders" | "audit">("vendors");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [vendors, setVendors] = useState<AdminVendorItem[]>([]);
  const [riders, setRiders] = useState<RiderProfile[]>([]);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [busyVendorId, setBusyVendorId] = useState<string | null>(null);

  const authConfigured = isAuthConfigured();

  const load = useCallback(async () => {
    setLoading(true);
    const meRes = await fetchAuthMe();
    if (!meRes.ok) {
      setError(meRes.reason);
      setLoading(false);
      return;
    }
    if (meRes.me.role !== "admin") {
      setError("Admin access required.");
      setLoading(false);
      return;
    }

    const [ovRes, venRes, ridRes, logRes] = await Promise.all([
      fetchAdminOverview(),
      fetchAdminVendors(),
      fetchAdminRiders(),
      fetchAdminAuditLogs(),
    ]);
    if (!ovRes.ok) {
      setError(ovRes.reason);
      setLoading(false);
      return;
    }
    setOverview(ovRes.overview);
    if (venRes.ok) setVendors(venRes.items);
    if (ridRes.ok) setRiders(ridRes.items);
    if (logRes.ok) setLogs(logRes.items);
    setError(null);
    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const toggleVendor = useCallback(
    async (vendor: AdminVendorItem) => {
      setBusyVendorId(vendor.id);
      const res = await setAdminVendorStatus(vendor.id, !vendor.is_active);
      setBusyVendorId(null);
      if (res.ok) {
        setVendors((prev) => prev.map((v) => (v.id === vendor.id ? res.vendor : v)));
        await load();
      }
    },
    [load],
  );

  async function handleSignOut() {
    await signOut();
    router.replace("/sign-in");
  }

  return (
    <div className="flex min-h-screen flex-col bg-warm-ivory text-on-background">
      <AdireStripe />

      <header className="border-b-2 border-deep-forest bg-deep-forest text-on-deep-forest">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 lg:px-8">
          <Link href="/admin" className="inline-flex items-center">
            <BrandMark inverted size="sm" subtitle="Platform Admin" />
          </Link>
          <div className="flex items-center gap-2.5">
            <NotificationBell inverted />
            {authConfigured ? (
              <button
                type="button"
                onClick={() => void handleSignOut()}
                className="inline-flex items-center gap-1 rounded border border-on-deep-forest/60 px-3 py-1.5 font-label text-label-md text-on-deep-forest hover:bg-emerald"
              >
                <Icon name="logout" className="text-label-lg" />
                <span>Sign out</span>
              </button>
            ) : null}
          </div>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-7xl flex-1 flex-col gap-6 px-4 py-8 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display text-display-lg-mobile text-deep-forest lg:text-display-lg">
              Platform Operations
            </h1>
            <p className="mt-1 font-body text-body-md text-muted-text">
              Vendor oversight, rider availability, and immutable audit logs.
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
        </div>

        {loading ? (
          <div className="h-44 animate-pulse rounded-lg border-2 border-deep-forest bg-soft-sand" />
        ) : error ? (
          <section
            role="alert"
            className="rounded-lg border-2 border-deep-forest bg-terracotta-soft p-6 text-on-terracotta-soft wami-card-shadow"
          >
            <h2 className="font-headline text-headline-sm text-deep-forest">Access unavailable</h2>
            <p className="mt-1 font-body text-body-md">{error}</p>
            <Link
              href="/sign-in"
              className="mt-4 inline-flex rounded border-2 border-deep-forest bg-emerald px-4 py-2 font-label text-label-md text-on-emerald"
            >
              Sign in
            </Link>
          </section>
        ) : overview ? (
          <>
            <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              <div className="rounded-lg border-2 border-deep-forest bg-surface p-4 wami-card-shadow-sm">
                <div className="font-label text-label-sm uppercase text-muted-text">
                  Active Vendors
                </div>
                <div className="mt-1 font-headline text-headline-md text-deep-forest">
                  {overview.active_vendors} / {overview.total_vendors}
                </div>
              </div>
              <div className="rounded-lg border-2 border-deep-forest bg-muted-sage p-4 wami-card-shadow-sm">
                <div className="font-label text-label-sm uppercase text-deep-forest">
                  Available Riders
                </div>
                <div className="mt-1 font-headline text-headline-md text-deep-forest">
                  {overview.available_riders} / {overview.total_riders}
                </div>
              </div>
              <div className="rounded-lg border-2 border-deep-forest bg-gold-soft p-4 wami-card-shadow-sm">
                <div className="font-label text-label-sm uppercase text-on-gold-soft">
                  Deliveries
                </div>
                <div className="mt-1 font-headline text-headline-md text-deep-forest">
                  {overview.total_deliveries}
                </div>
              </div>
              <div className="rounded-lg border-2 border-deep-forest bg-surface p-4 wami-card-shadow-sm">
                <div className="font-label text-label-sm uppercase text-muted-text">
                  Confirmed Addresses
                </div>
                <div className="mt-1 font-headline text-headline-md text-emerald">
                  {overview.confirmed_deliveries}
                </div>
              </div>
            </section>

            <div className="flex flex-wrap gap-2">
              {(
                [
                  ["vendors", `Vendors (${vendors.length})`],
                  ["riders", `Riders (${riders.length})`],
                  ["audit", `Audit Logs (${logs.length})`],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setTab(key)}
                  className={`rounded-full border-2 border-deep-forest px-4 py-1.5 font-label text-label-md transition-colors ${
                    tab === key
                      ? "bg-deep-forest text-on-deep-forest"
                      : "bg-surface text-deep-forest hover:bg-soft-sand"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {tab === "vendors" ? (
              <section className="overflow-hidden rounded-lg border-2 border-deep-forest bg-surface wami-card-shadow">
                <ul className="divide-y divide-outline-variant">
                  {vendors.map((v) => (
                    <li
                      key={v.id}
                      className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center"
                    >
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-title text-title-md text-deep-forest">
                            {v.business_name}
                          </span>
                          <span
                            className={`rounded-full px-2.5 py-0.5 font-label text-label-sm ${
                              v.is_active
                                ? "bg-muted-sage text-on-muted-sage"
                                : "bg-terracotta-soft text-on-terracotta-soft"
                            }`}
                          >
                            {v.is_active ? "Active" : "Suspended"}
                          </span>
                        </div>
                        <p className="mt-0.5 font-body text-body-sm text-muted-text">
                          Owner: {v.owner_name ?? "—"} · {v.business_email ?? v.business_phone ?? "—"}
                        </p>
                      </div>
                      <button
                        type="button"
                        disabled={busyVendorId === v.id}
                        onClick={() => void toggleVendor(v)}
                        className={`rounded border-2 border-deep-forest px-3.5 py-1.5 font-label text-label-md disabled:opacity-50 ${
                          v.is_active
                            ? "bg-terracotta-soft text-on-terracotta-soft"
                            : "bg-emerald text-on-emerald"
                        }`}
                      >
                        {busyVendorId === v.id
                          ? "Updating..."
                          : v.is_active
                            ? "Suspend"
                            : "Activate"}
                      </button>
                    </li>
                  ))}
                </ul>
              </section>
            ) : null}

            {tab === "riders" ? (
              <section className="overflow-hidden rounded-lg border-2 border-deep-forest bg-surface wami-card-shadow">
                <ul className="divide-y divide-outline-variant">
                  {riders.map((r) => (
                    <li
                      key={r.id}
                      className="flex flex-col justify-between gap-2 p-4 sm:flex-row sm:items-center"
                    >
                      <div>
                        <p className="font-title text-title-md text-deep-forest">
                          {r.full_name ?? "Unnamed rider"}
                        </p>
                        <p className="font-body text-body-sm text-muted-text">
                          {r.vehicle_type ?? "No vehicle"}
                          {r.vehicle_registration ? ` · ${r.vehicle_registration}` : ""}
                          {r.phone_number ? ` · ${r.phone_number}` : ""}
                        </p>
                      </div>
                      <span className="self-start rounded-full bg-soft-sand px-3 py-1 font-label text-label-sm text-deep-forest">
                        {r.availability_status}
                      </span>
                    </li>
                  ))}
                </ul>
              </section>
            ) : null}

            {tab === "audit" ? (
              <section className="overflow-hidden rounded-lg border-2 border-deep-forest bg-surface wami-card-shadow">
                <ul className="divide-y divide-outline-variant">
                  {logs.map((entry) => (
                    <li key={entry.id} className="p-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-mono text-mono-sm font-bold text-deep-forest">
                          {entry.action}
                        </span>
                        <span className="font-body text-body-sm text-muted-text">
                          {new Date(entry.created_at).toLocaleString("en-NG")}
                        </span>
                      </div>
                      <p className="mt-1 font-body text-body-sm text-muted-text">
                        Actor: {entry.actor_role ?? "system"} · Entity: {entry.entity_type}
                      </p>
                    </li>
                  ))}
                </ul>
              </section>
            ) : null}
          </>
        ) : null}
      </main>
    </div>
  );
}
