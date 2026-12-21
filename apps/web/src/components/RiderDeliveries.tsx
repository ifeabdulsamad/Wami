"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import {
  fetchMyRider,
  fetchRiderDeliveries,
  registerRider,
  setRiderAvailability,
  type RiderDelivery,
  type RiderProfile,
} from "@/lib/api";

const STATUS_LABELS: Record<string, string> = {
  assigned: "Assigned",
  picked_up: "Picked up",
  in_transit: "In transit",
  arrived: "Arrived",
  delivered: "Delivered",
  delivery_failed: "Delivery failed",
  awaiting_address: "Awaiting address",
  address_confirmed: "Address confirmed",
  cancelled: "Cancelled",
};

const AVAILABILITY_LABELS: Record<string, string> = {
  available: "Available for work",
  offline: "Offline",
  busy: "Busy on a delivery",
};

/**
 * Rider home: the rider's own deliveries and their availability.
 *
 * A signed in account with no rider profile gets the registration form instead of an error,
 * because POST /riders is the only way to become a rider. A vendor account is refused by
 * the same route and the message is shown as the API worded it.
 */
export function RiderDeliveries() {
  const [phase, setPhase] = useState<"loading" | "ready" | "register" | "error">("loading");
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
    const result = await fetchRiderDeliveries();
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
    // 403 from /riders/me is either "no rider profile yet" (register) or a vendor account.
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

  if (phase === "loading") {
    return <p className="font-body text-body-md text-muted-text">Loading your rider profile...</p>;
  }

  if (phase === "error") {
    return (
      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6">
        <h1 className="font-headline text-headline-sm text-deep-forest">Rider account unavailable</h1>
        <p className="mt-2 font-body text-body-md text-muted-text" role="alert">
          {problem ?? "The API did not return a rider profile."}
        </p>
        <Link href="/sign-in" className="mt-4 inline-block font-label text-label-md text-emerald">
          Go to sign in
        </Link>
      </section>
    );
  }

  if (phase === "register") {
    return (
      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6 shadow-card-soft">
        <h1 className="font-headline text-headline-sm text-deep-forest">Become a rider</h1>
        <p className="mt-2 font-body text-body-md text-muted-text">
          This account is not a rider yet. Register once and the vendor will see you in their
          rider list.
        </p>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <label className="block">
            <span className="font-label text-label-md text-muted-text">Full name</span>
            <input
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
              placeholder="Musa Ibrahim"
            />
          </label>
          <label className="block">
            <span className="font-label text-label-md text-muted-text">Phone</span>
            <input
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
              className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
              placeholder="0803 000 0000"
            />
          </label>
          <label className="block">
            <span className="font-label text-label-md text-muted-text">Vehicle type</span>
            <input
              value={vehicleType}
              onChange={(event) => setVehicleType(event.target.value)}
              className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
              placeholder="Motorcycle"
            />
          </label>
          <label className="block">
            <span className="font-label text-label-md text-muted-text">Vehicle registration</span>
            <input
              value={vehicleRegistration}
              onChange={(event) => setVehicleRegistration(event.target.value)}
              className="mt-1 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
              placeholder="KWL 123 AB"
            />
          </label>
        </div>
        <div className="mt-4 flex items-center gap-3">
          <button
            type="button"
            onClick={submitRegistration}
            disabled={busy}
            className="rounded-lg bg-deep-forest px-4 py-2 font-label text-label-md text-warm-ivory disabled:opacity-50"
          >
            Register as a rider
          </button>
          {formError ? (
            <span role="alert" className="font-body text-body-sm text-terracotta">
              {formError}
            </span>
          ) : null}
        </div>
      </section>
    );
  }

  const availability = rider?.availability_status ?? "offline";

  return (
    <div className="space-y-6">
      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6 shadow-card-soft">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="font-label text-label-md uppercase tracking-[0.2em] text-muted-text">
              Rider
            </p>
            <h1 className="mt-1 font-headline text-headline-md text-deep-forest">
              {rider?.full_name ?? "Your deliveries"}
            </h1>
            <p className="mt-1 font-body text-body-md text-muted-text">
              {rider?.vehicle_type ?? "No vehicle on file"}
              {rider?.vehicle_registration ? ` · ${rider.vehicle_registration}` : ""}
            </p>
          </div>
          <span
            className={
              availability === "available"
                ? "rounded-full bg-emerald px-3 py-1 font-label text-label-md text-on-emerald"
                : "rounded-full bg-soft-sand px-3 py-1 font-label text-label-md text-on-soft-sand"
            }
          >
            {AVAILABILITY_LABELS[availability] ?? availability}
          </span>
        </div>

        {availability === "busy" ? (
          <p className="mt-3 font-body text-body-sm text-muted-text">
            You are holding a delivery. Availability is set by the assignment, not by you.
          </p>
        ) : (
          <button
            type="button"
            onClick={toggleAvailability}
            disabled={busy}
            className="mt-4 rounded-lg border-2 border-deep-forest px-4 py-2 font-label text-label-md text-deep-forest disabled:opacity-50"
          >
            {availability === "offline" ? "Go available" : "Go offline"}
          </button>
        )}

        {problem ? (
          <p role="alert" className="mt-3 font-body text-body-sm text-terracotta">
            {problem}
          </p>
        ) : null}
      </section>

      <section>
        <h2 className="font-headline text-headline-sm text-deep-forest">Assigned deliveries</h2>
        {items.length === 0 ? (
          <p className="mt-3 font-body text-body-md text-muted-text">
            Nothing assigned to you right now.
          </p>
        ) : (
          <ul className="mt-3 space-y-3">
            {items.map((item) => (
              <li key={item.id}>
                <Link
                  href={`/rider/deliveries/${item.id}`}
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
                    {item.customer.full_name ?? "Customer"}
                  </span>
                  {item.confirmed_destination ? (
                    <span className="mt-3 block rounded-md border-2 border-emerald bg-surface p-3">
                      <span className="font-label text-label-sm uppercase tracking-[0.15em] text-emerald">
                        Confirmed destination
                      </span>
                      <span className="mt-1 block font-body text-body-md text-deep-forest">
                        {item.confirmed_destination.formatted_address ??
                          `${item.confirmed_destination.latitude?.toFixed(5)}, ${item.confirmed_destination.longitude?.toFixed(5)}`}
                      </span>
                    </span>
                  ) : (
                    <span className="mt-3 block rounded-md border-2 border-dashed border-nigerian-gold bg-warm-ivory p-3 font-body text-body-sm text-muted-text">
                      No confirmed destination yet. Do not navigate on the customer&apos;s words.
                    </span>
                  )}
                  <span className="mt-2 block border-l-4 border-dashed border-terracotta pl-3 font-body text-body-sm text-muted-text">
                    Original words, not verified: {item.original_description}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
