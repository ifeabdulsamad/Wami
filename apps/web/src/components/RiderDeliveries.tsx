"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { RiderShell } from "@/components/shells/RiderShell";
import { Icon } from "@/components/ui/BrandPrimitives";
import { DeliveryStatusBadge } from "@/components/ui/StatusBadge";
import {
  fetchMyRider,
  fetchRiderDeliveries,
  registerRider,
  setRiderAvailability,
  type RiderDelivery,
  type RiderProfile,
} from "@/lib/api";

const AVAILABILITY_LABELS: Record<string, string> = {
  available: "Available",
  offline: "Offline",
  busy: "Busy",
};

const TERMINAL_STATUSES = new Set(["delivered", "delivery_failed"]);

export function RiderDeliveries() {
  const [phase, setPhase] = useState<"loading" | "ready" | "register" | "error">("loading");
  const [tab, setTab] = useState<"active" | "history">("active");
  const [rider, setRider] = useState<RiderProfile | null>(null);
  const [items, setItems] = useState<RiderDelivery[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [vehicleType, setVehicleType] = useState("");
  const [vehicleRegistration, setVehicleRegistration] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const loadDeliveries = useCallback(async () => {
    const result = await fetchRiderDeliveries(true);
    if (result.ok) {
      setItems(result.items);
      setProblem(null);
    } else {
      setProblem(result.reason);
    }
  }, []);

  const loadRider = useCallback(async () => {
    const result = await fetchMyRider();
    if (result.ok) {
      setRider(result.rider);
      setPhase("ready");
      await loadDeliveries();
      return;
    }
    if (result.status === 403 && result.reason.toLowerCase().includes("no rider profile")) {
      setPhase("register");
      return;
    }
    setProblem(result.reason);
    setPhase("error");
  }, [loadDeliveries]);

  useEffect(() => {
    void loadRider();
  }, [loadRider]);

  const toggleAvailability = useCallback(async () => {
    if (!rider) return;
    const target = rider.availability_status === "offline" ? "available" : "offline";
    setBusy(true);
    const result = await setRiderAvailability(target);
    setBusy(false);
    if (result.ok) {
      setRider(result.rider);
      setProblem(null);
    } else {
      setProblem(result.reason);
    }
  }, [rider]);

  const submitRegistration = useCallback(async () => {
    setBusy(true);
    setFormError(null);
    const result = await registerRider({
      full_name: fullName.trim() || null,
      phone_number: phone.trim() || null,
      vehicle_type: vehicleType.trim() || null,
      vehicle_registration: vehicleRegistration.trim() || null,
    });
    setBusy(false);
    if (result.ok) {
      setRider(result.rider);
      setPhase("ready");
      await loadDeliveries();
    } else {
      setFormError(result.reason);
    }
  }, [fullName, loadDeliveries, phone, vehicleRegistration, vehicleType]);

  const activeItems = items.filter((item) => !TERMINAL_STATUSES.has(item.status));
  const historyItems = items.filter((item) => TERMINAL_STATUSES.has(item.status));
  const visibleItems = tab === "active" ? activeItems : historyItems;

  const subtitle =
    phase === "ready"
      ? `${activeItems.length} ${activeItems.length === 1 ? "delivery" : "deliveries"} assigned`
      : "Rider Portal";

  if (phase === "loading") {
    return (
      <RiderShell subtitle={subtitle}>
        <div className="h-32 animate-pulse rounded-lg bg-soft-sand" />
        <div className="h-44 animate-pulse rounded-lg bg-soft-sand" />
      </RiderShell>
    );
  }

  if (phase === "error") {
    return (
      <RiderShell subtitle={subtitle}>
        <section
          role="alert"
          className="rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow"
        >
          <h1 className="font-headline text-headline-sm text-deep-forest">
            Rider account unavailable
          </h1>
          <p className="mt-2 font-body text-body-md text-muted-text">
            {problem ?? "The API did not return a rider profile."}
          </p>
          <Link
            href="/sign-in"
            className="mt-4 inline-flex rounded border-2 border-deep-forest bg-emerald px-4 py-2 font-label text-label-md text-on-emerald"
          >
            Go to sign in
          </Link>
        </section>
      </RiderShell>
    );
  }

  if (phase === "register") {
    return (
      <RiderShell subtitle="Onboarding">
        <section className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow">
          <div>
            <h1 className="font-headline text-headline-md text-deep-forest">Become a rider</h1>
            <p className="mt-1 font-body text-body-md text-muted-text">
              Register once and vendors can assign deliveries to you.
            </p>
          </div>
          <div className="flex flex-col gap-3">
            <label className="block">
              <span className="font-label text-label-md text-deep-forest">Full name</span>
              <input
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                className="mt-1 w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md"
                placeholder="Musa Ibrahim"
              />
            </label>
            <label className="block">
              <span className="font-label text-label-md text-deep-forest">Phone</span>
              <input
                value={phone}
                onChange={(event) => setPhone(event.target.value)}
                className="mt-1 w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md"
                placeholder="0803 000 0000"
              />
            </label>
            <label className="block">
              <span className="font-label text-label-md text-deep-forest">Vehicle type</span>
              <input
                value={vehicleType}
                onChange={(event) => setVehicleType(event.target.value)}
                className="mt-1 w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md"
                placeholder="Motorcycle"
              />
            </label>
            <label className="block">
              <span className="font-label text-label-md text-deep-forest">
                Vehicle registration
              </span>
              <input
                value={vehicleRegistration}
                onChange={(event) => setVehicleRegistration(event.target.value)}
                className="mt-1 w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md"
                placeholder="KWL 123 AB"
              />
            </label>
          </div>
          {formError ? (
            <p role="alert" className="font-body text-body-sm text-on-terracotta-soft">
              {formError}
            </p>
          ) : null}
          <button
            type="button"
            disabled={busy}
            onClick={() => void submitRegistration()}
            className="w-full rounded border-2 border-deep-forest bg-emerald px-4 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest disabled:opacity-50"
          >
            {busy ? "Registering..." : "Register as a rider"}
          </button>
        </section>
      </RiderShell>
    );
  }

  const availability = rider?.availability_status ?? "offline";

  return (
    <RiderShell subtitle={subtitle}>
      <section className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <span className="font-label text-label-sm uppercase tracking-wider text-muted-text">
            Rider Profile
          </span>
          <h1 className="font-headline text-headline-sm text-deep-forest">
            {rider?.full_name ?? "Your rider profile"}
          </h1>
          <p className="font-body text-body-sm text-muted-text">
            {rider?.vehicle_type ?? "No vehicle on file"}
            {rider?.vehicle_registration ? ` · ${rider.vehicle_registration}` : ""}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <span
            className={`rounded-full px-3 py-1 font-label text-label-md ${
              availability === "available"
                ? "bg-emerald text-on-emerald"
                : availability === "busy"
                  ? "bg-nigerian-gold text-on-nigerian-gold"
                  : "bg-soft-sand text-on-soft-sand"
            }`}
          >
            {AVAILABILITY_LABELS[availability] ?? availability}
          </span>

          {availability !== "busy" ? (
            <button
              type="button"
              disabled={busy}
              onClick={() => void toggleAvailability()}
              className="rounded border-2 border-deep-forest bg-surface px-4 py-2 font-label text-label-md text-deep-forest wami-btn-shadow-gold hover:bg-soft-sand disabled:opacity-50"
            >
              {availability === "offline" ? "Go available" : "Go offline"}
            </button>
          ) : null}

          <button
            type="button"
            disabled={busy}
            onClick={() => void loadDeliveries()}
            className="inline-flex items-center gap-1.5 rounded border-2 border-deep-forest bg-warm-ivory px-3 py-2 font-label text-label-md text-deep-forest hover:bg-soft-sand"
          >
            <Icon name="refresh" className="text-label-lg" />
            <span>Refresh</span>
          </button>
        </div>
      </section>

      {availability === "busy" ? (
        <p className="font-body text-body-sm text-muted-text">
          You are holding an active delivery. Availability resets once it closes.
        </p>
      ) : null}

      {problem ? (
        <p
          role="alert"
          className="rounded-lg border-2 border-deep-forest bg-terracotta-soft p-3 font-body text-body-sm text-on-terracotta-soft"
        >
          {problem}
        </p>
      ) : null}

      <section className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-headline text-headline-sm text-deep-forest">
            {tab === "active" ? "Assigned deliveries" : "Completed & failed"}
          </h2>
          <div className="inline-flex rounded-md border-2 border-deep-forest bg-surface p-0.5">
            <button
              type="button"
              onClick={() => setTab("active")}
              className={`rounded px-3 py-1 font-label text-label-sm transition-colors ${
                tab === "active"
                  ? "bg-deep-forest text-on-deep-forest"
                  : "text-deep-forest hover:bg-soft-sand"
              }`}
            >
              Active ({activeItems.length})
            </button>
            <button
              type="button"
              onClick={() => setTab("history")}
              className={`rounded px-3 py-1 font-label text-label-sm transition-colors ${
                tab === "history"
                  ? "bg-deep-forest text-on-deep-forest"
                  : "text-deep-forest hover:bg-soft-sand"
              }`}
            >
              History ({historyItems.length})
            </button>
          </div>
        </div>

        {visibleItems.length === 0 ? (
          <div className="flex flex-col items-center gap-2 rounded-lg border-2 border-dashed border-deep-forest bg-surface p-8 text-center">
            <Icon name="two_wheeler" className="text-display-lg-mobile text-muted-text" />
            <p className="font-body text-body-md text-muted-text">
              {tab === "active"
                ? "Nothing assigned to you right now."
                : "No completed or failed deliveries yet."}
            </p>
          </div>
        ) : (
          <ul className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {visibleItems.map((item) => (
              <li key={item.id}>
                <Link
                  href={`/rider/deliveries/${item.id}`}
                  className="flex h-full flex-col justify-between gap-3 rounded-lg border-2 border-deep-forest bg-surface p-4 wami-card-shadow-sm hover:bg-warm-ivory"
                >
                  <div className="flex flex-col gap-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-mono-sm font-bold text-deep-forest">
                        {item.reference}
                      </span>
                      <DeliveryStatusBadge status={item.status} />
                    </div>
                    <p className="font-title text-title-md text-deep-forest">
                      {item.customer.full_name ?? "Customer"}
                    </p>

                    {item.confirmed_destination ? (
                      <div className="rounded-md border-2 border-emerald bg-surface p-3">
                        <span className="inline-flex items-center gap-1 font-label text-label-sm uppercase text-emerald">
                          <Icon name="check" className="text-label-md" />
                          <span>Confirmed destination</span>
                        </span>
                        <p className="mt-1 font-body text-body-md text-deep-forest">
                          {item.confirmed_destination.formatted_address ??
                            item.confirmed_destination.neighbourhood ??
                            `${item.confirmed_destination.latitude?.toFixed(5)}, ${item.confirmed_destination.longitude?.toFixed(5)}`}
                        </p>
                      </div>
                    ) : (
                      <div className="rounded-md border-2 border-dashed border-nigerian-gold bg-warm-ivory p-3 font-body text-body-sm text-on-gold-soft">
                        Not confirmed yet. Contact the vendor before navigating.
                      </div>
                    )}
                  </div>

                  <div className="rounded-md border-2 border-dashed border-deep-forest bg-warm-ivory p-2.5">
                    <span className="block font-label text-label-sm uppercase text-muted-text">
                      Original description, not verified
                    </span>
                    <p className="mt-0.5 line-clamp-2 font-body text-body-sm text-on-surface">
                      &ldquo;{item.original_description}&rdquo;
                    </p>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </RiderShell>
  );
}
