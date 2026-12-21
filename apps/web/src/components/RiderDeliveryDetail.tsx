"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import {
  fetchRiderDelivery,
  reportRiderIssue,
  reportRiderStatus,
  riderStatusLabel,
  type RiderDelivery,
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

const PRECISION_LABELS: Record<string, string> = {
  rooftop: "Rooftop",
  street: "Street",
  neighbourhood: "Neighbourhood",
  gps: "Customer GPS pin",
  unknown: "Precision unknown",
};

/**
 * The statuses a rider may report from where the delivery is now.
 *
 * This mirrors DELIVERY_TRANSITIONS in apps/api/app/domain/verification.py. The API refuses
 * anything else anyway; the list exists so the screen never offers a button the server will
 * reject.
 */
const NEXT_STEPS: Record<string, string[]> = {
  assigned: ["picked_up"],
  picked_up: ["in_transit", "delivery_failed"],
  in_transit: ["arrived", "delivery_failed"],
  arrived: ["delivered", "delivery_failed"],
};

/** Statuses that end the job. Nothing can be reported from them. */
const CLOSED_STATUSES = new Set(["delivered", "delivery_failed", "cancelled"]);

const MIN_ISSUE_NOTE = 10;

function mapsUrl(delivery: RiderDelivery): string | null {
  const destination = delivery.confirmed_destination;
  if (!destination || destination.latitude === null || destination.longitude === null) {
    return null;
  }
  return `https://www.google.com/maps/search/?api=1&query=${destination.latitude},${destination.longitude}`;
}

/**
 * Rider delivery detail.
 *
 * The confirmed destination and the customer's original words are two separate blocks with
 * different shapes: a solid emerald card for what the customer confirmed and can be
 * navigated to, a dashed terracotta block for the words that were never verified. The two
 * are never merged into one address line.
 */
export function RiderDeliveryDetail({ deliveryId }: { deliveryId: string }) {
  const [delivery, setDelivery] = useState<RiderDelivery | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [issueSent, setIssueSent] = useState<string | null>(null);

  const load = useCallback(async () => {
    const result = await fetchRiderDelivery(deliveryId);
    if (result.ok) {
      setDelivery(result.delivery);
      setError(null);
    } else {
      setError(result.reason);
    }
    setLoading(false);
  }, [deliveryId]);

  useEffect(() => {
    void load();
  }, [load]);

  const advance = useCallback(
    async (status: string) => {
      setBusy(true);
      setActionError(null);
      const result = await reportRiderStatus(deliveryId, status);
      setBusy(false);
      if (result.ok) {
        setDelivery(result.delivery);
        setIssueSent(null);
      } else {
        setActionError(result.reason);
        // A refused step means the row moved under us; reload so the buttons match reality.
        await load();
      }
    },
    [deliveryId, load],
  );

  const sendIssue = useCallback(async () => {
    setBusy(true);
    setActionError(null);
    const result = await reportRiderIssue(deliveryId, note);
    setBusy(false);
    if (result.ok) {
      setIssueSent(result.reportedAt);
      setNote("");
    } else {
      setActionError(result.reason);
    }
  }, [deliveryId, note]);

  if (loading) {
    return <p className="font-body text-body-md text-muted-text">Loading delivery...</p>;
  }

  if (error || !delivery) {
    return (
      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6">
        <h1 className="font-headline text-headline-sm text-deep-forest">Delivery not available</h1>
        <p className="mt-2 font-body text-body-md text-muted-text">
          {error ?? "This delivery is not assigned to you."}
        </p>
        <Link href="/rider/deliveries" className="mt-4 inline-block font-label text-label-md text-emerald">
          Back to your deliveries
        </Link>
      </section>
    );
  }

  const destination = delivery.confirmed_destination;
  const steps = NEXT_STEPS[delivery.status] ?? [];
  const navigate = mapsUrl(delivery);
  const phone = delivery.customer.phone_number ?? null;

  return (
    <div className="space-y-6">
      <div>
        <Link href="/rider/deliveries" className="font-label text-label-md text-emerald">
          Back to your deliveries
        </Link>
      </div>

      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6 shadow-card-soft">
        <p className="font-label text-label-md uppercase tracking-[0.2em] text-muted-text">
          {delivery.order_reference ?? "No order reference"}
        </p>
        <h1 className="mt-1 font-headline text-headline-md text-deep-forest">{delivery.reference}</h1>
        <p className="mt-2 font-body text-body-md text-muted-text">
          {delivery.customer.full_name ?? "Customer"} ·{" "}
          <strong className="text-deep-forest">
            {STATUS_LABELS[delivery.status] ?? delivery.status}
          </strong>
        </p>
        {delivery.delivery_notes ? (
          <p className="mt-1 font-body text-body-md text-muted-text">{delivery.delivery_notes}</p>
        ) : null}
        {delivery.assignment_notes ? (
          <p className="mt-1 font-body text-body-md text-muted-text">
            Vendor note: {delivery.assignment_notes}
          </p>
        ) : null}
      </section>

      {destination ? (
        <section className="rounded-lg border-2 border-emerald bg-surface p-6 shadow-card-confirmed">
          <p className="font-label text-label-sm uppercase tracking-[0.2em] text-emerald">
            Confirmed destination
          </p>
          <h2 className="mt-2 font-headline text-headline-sm text-deep-forest">
            {destination.formatted_address ?? "Confirmed point"}
          </h2>
          <p className="mt-2 font-body text-body-md text-muted-text">
            {PRECISION_LABELS[destination.precision_type] ?? destination.precision_type}
            {destination.latitude !== null && destination.longitude !== null
              ? ` · ${destination.latitude.toFixed(5)}, ${destination.longitude.toFixed(5)}`
              : ""}
          </p>
          <p className="mt-2 font-body text-body-sm text-muted-text">
            The customer confirmed this point. Navigate here.
          </p>
          {navigate ? (
            <a
              href={navigate}
              target="_blank"
              rel="noreferrer"
              className="mt-4 inline-block rounded-lg bg-emerald px-4 py-2 font-label text-label-md text-on-emerald"
            >
              Open in Maps
            </a>
          ) : null}
        </section>
      ) : (
        <section className="rounded-lg border-2 border-dashed border-nigerian-gold bg-warm-ivory p-6">
          <p className="font-label text-label-sm uppercase tracking-[0.2em] text-on-gold-soft">
            Not confirmed
          </p>
          <h2 className="mt-2 font-headline text-headline-sm text-deep-forest">
            No confirmed destination for this delivery
          </h2>
          <p className="mt-2 font-body text-body-md text-muted-text">
            The customer has not confirmed a point. What is below is their own description and
            there is nothing to navigate to yet. Contact the vendor before moving.
          </p>
        </section>
      )}

      <section className="rounded-lg border-2 border-dashed border-terracotta bg-surface p-6">
        <p className="font-label text-label-sm uppercase tracking-[0.2em] text-terracotta">
          Original description, not verified
        </p>
        <blockquote className="mt-3 border-l-4 border-terracotta pl-4 font-body text-body-lg text-deep-forest">
          {delivery.original_description || "No description was recorded."}
        </blockquote>
        <p className="mt-3 font-body text-body-sm text-muted-text">
          These are the customer&apos;s exact words. They were used to find the destination,
          not as the destination.
        </p>
      </section>

      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6">
        <h2 className="font-headline text-headline-sm text-deep-forest">Customer contact</h2>
        {phone ? (
          <a
            href={`tel:${phone.replace(/\s+/g, "")}`}
            className="mt-2 inline-block font-label text-label-md text-emerald underline"
          >
            Call {delivery.customer.full_name ?? "customer"} on {phone}
          </a>
        ) : (
          <p className="mt-2 font-body text-body-md text-muted-text">
            No phone number on file. Contact the vendor.
          </p>
        )}
      </section>

      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6">
        <h2 className="font-headline text-headline-sm text-deep-forest">Delivery status</h2>
        {steps.length > 0 ? (
          <div className="mt-3 flex flex-wrap gap-3">
            {steps.map((step) => (
              <button
                key={step}
                type="button"
                onClick={() => advance(step)}
                disabled={busy}
                className={
                  step === "delivery_failed"
                    ? "rounded-lg border-2 border-terracotta px-4 py-2 font-label text-label-md text-terracotta disabled:opacity-50"
                    : "rounded-lg bg-deep-forest px-4 py-2 font-label text-label-md text-warm-ivory disabled:opacity-50"
                }
              >
                Mark {riderStatusLabel(step).toLowerCase()}
              </button>
            ))}
          </div>
        ) : (
          <p className="mt-2 font-body text-body-md text-muted-text">
            {CLOSED_STATUSES.has(delivery.status)
              ? "This delivery is closed. Nothing left to report."
              : `No rider step from ${(
                  STATUS_LABELS[delivery.status] ?? delivery.status
                ).toLowerCase()}. Contact the vendor before moving.`}
          </p>
        )}
        <p className="mt-3 font-body text-body-sm text-muted-text">
          Steps cannot be skipped. Delivered or delivery failed closes the job and frees you for
          the next delivery.
        </p>
        {actionError ? (
          <p role="alert" className="mt-3 font-body text-body-sm text-terracotta">
            {actionError}
          </p>
        ) : null}
      </section>

      {steps.length > 0 ? (
        <section className="rounded-lg border-2 border-outline-variant bg-surface p-6">
          <h2 className="font-headline text-headline-sm text-deep-forest">Report an issue</h2>
          <p className="mt-2 font-body text-body-md text-muted-text">
            Tell the vendor what went wrong. This does not end the delivery by itself.
          </p>
          <textarea
            value={note}
            onChange={(event) => setNote(event.target.value)}
            rows={3}
            className="mt-3 w-full rounded-md border-2 border-outline-variant px-3 py-2 font-body text-body-md"
            placeholder="Gate is locked and the customer is not picking up the phone"
          />
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={sendIssue}
              disabled={busy || note.trim().length < MIN_ISSUE_NOTE}
              className="rounded-lg border-2 border-deep-forest px-4 py-2 font-label text-label-md text-deep-forest disabled:opacity-50"
            >
              Report issue
            </button>
            <span className="font-body text-body-sm text-muted-text">
              At least {MIN_ISSUE_NOTE} characters.
            </span>
          </div>
          {issueSent ? (
            <p role="status" className="mt-3 font-body text-body-sm text-emerald">
              Issue reported to the vendor.
            </p>
          ) : null}
        </section>
      ) : null}
    </div>
  );
}
