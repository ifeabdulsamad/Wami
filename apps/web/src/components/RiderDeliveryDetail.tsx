"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { RiderShell } from "@/components/shells/RiderShell";
import { Icon, MapPreview } from "@/components/ui/BrandPrimitives";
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
};

const PRECISION_LABELS: Record<string, string> = {
  rooftop: "Rooftop",
  street: "Street",
  neighbourhood: "Neighbourhood",
  gps: "Customer GPS pin",
  unknown: "Precision unknown",
};

const NEXT_STEPS: Record<string, string[]> = {
  assigned: ["picked_up"],
  picked_up: ["in_transit", "delivery_failed"],
  in_transit: ["arrived", "delivery_failed"],
  arrived: ["delivered", "delivery_failed"],
};

const CLOSED_STATUSES = new Set(["delivered", "delivery_failed", "cancelled"]);
const MIN_ISSUE_NOTE = 10;

function mapsUrl(delivery: RiderDelivery): string | null {
  const destination = delivery.confirmed_destination;
  if (!destination || destination.latitude === null || destination.longitude === null) {
    return null;
  }
  return `https://www.google.com/maps/search/?api=1&query=${destination.latitude},${destination.longitude}`;
}

/** Rider delivery detail screen matching Docs/Design/rider_delivery_110f55.png. */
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
    return (
      <RiderShell subtitle="Loading...">
        <div className="h-64 animate-pulse rounded-lg bg-soft-sand" />
      </RiderShell>
    );
  }

  if (error || !delivery) {
    return (
      <RiderShell subtitle="Unavailable">
        <section
          role="alert"
          className="rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow"
        >
          <h1 className="font-headline text-headline-sm text-deep-forest">
            Delivery not available
          </h1>
          <p className="mt-2 font-body text-body-md text-muted-text">
            {error ?? "This delivery is not assigned to you."}
          </p>
          <Link
            href="/rider/deliveries"
            className="mt-4 inline-flex rounded border-2 border-deep-forest bg-emerald px-4 py-2 font-label text-label-md text-on-emerald"
          >
            Back to your deliveries
          </Link>
        </section>
      </RiderShell>
    );
  }

  const destination = delivery.confirmed_destination;
  const steps = NEXT_STEPS[delivery.status] ?? [];
  const navigate = mapsUrl(delivery);
  const phone = delivery.customer.phone_number ?? null;

  return (
    <RiderShell
      maxWidthClass="max-w-lg"
      subtitle={STATUS_LABELS[delivery.status] ?? delivery.status}
    >
      <Link
        href="/rider/deliveries"
        className="inline-flex items-center gap-1 self-start font-label text-label-md text-emerald underline"
      >
        <Icon name="arrow_back" className="text-label-lg" />
        <span>All assigned deliveries</span>
      </Link>

      {/* Reference + Verification pill */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="font-headline text-headline-md tabular-nums text-deep-forest">
          {delivery.reference}
        </h1>
        {destination ? (
          <span
            role="status"
            className="inline-flex items-center gap-1 rounded-full bg-muted-sage px-3 py-1 font-label text-label-md text-on-muted-sage"
          >
            <Icon name="check" className="text-label-lg" />
            <span>Confirmed by customer</span>
          </span>
        ) : (
          <span
            role="status"
            className="inline-flex items-center gap-1 rounded-full bg-gold-soft px-3 py-1 font-label text-label-md text-on-gold-soft"
          >
            <Icon name="diamond" className="text-label-md" />
            <span>Not confirmed</span>
          </span>
        )}
      </div>

      {/* Confirmed Destination Card (solid emerald border + emerald shadow) */}
      {destination ? (
        <article className="flex flex-col gap-3 rounded-lg border-2 border-emerald bg-surface p-4 wami-card-shadow-emerald">
          <span className="font-label text-label-sm uppercase tracking-wider text-emerald">
            Confirmed destination
          </span>

          <MapPreview
            mode="confirmed"
            latitude={destination.latitude}
            longitude={destination.longitude}
            heightClass="h-36"
          />

          <div>
            <h2 className="font-headline text-headline-sm text-deep-forest">
              {destination.formatted_address ?? destination.neighbourhood ?? "Confirmed point"}
            </h2>
            <p className="mt-0.5 font-body text-body-sm text-muted-text">
              {destination.neighbourhood ? `Area: ${destination.neighbourhood} · ` : ""}
              {PRECISION_LABELS[destination.precision_type] ?? destination.precision_type}
            </p>
          </div>

          {destination.landmarks && destination.landmarks.length > 0 ? (
            <ul
              aria-label="Confirmed landmarks"
              className="divide-y divide-outline-variant border-t border-outline-variant pt-1"
            >
              {destination.landmarks.map((landmark, idx) => (
                <li
                  key={`${landmark}-${idx}`}
                  className="flex items-center gap-2.5 py-2 font-body text-body-md text-deep-forest"
                >
                  <span className="h-2.5 w-2.5 shrink-0 rounded-full bg-deep-forest" />
                  <span>{landmark}</span>
                </li>
              ))}
            </ul>
          ) : null}

          {delivery.delivery_notes ? (
            <p className="border-t border-outline-variant pt-2.5 font-body text-body-sm text-on-surface">
              Note: {delivery.delivery_notes}
            </p>
          ) : null}
          {delivery.assignment_notes ? (
            <p className="font-body text-body-sm text-muted-text">
              Vendor note: {delivery.assignment_notes}
            </p>
          ) : null}
        </article>
      ) : (
        <article className="flex flex-col gap-2 rounded-lg border-2 border-dashed border-nigerian-gold bg-warm-ivory p-4">
          <span className="font-label text-label-sm uppercase tracking-wider text-on-gold-soft">
            Not confirmed
          </span>
          <h2 className="font-headline text-headline-sm text-deep-forest">
            No confirmed destination yet
          </h2>
          <p className="font-body text-body-sm text-muted-text">
            The customer has not confirmed a pin. Contact the vendor before navigating on the
            original description below.
          </p>
        </article>
      )}

      {/* Primary Action Buttons */}
      <div className="flex flex-col gap-2.5">
        {navigate ? (
          <a
            href={navigate}
            target="_blank"
            rel="noreferrer"
            className="inline-flex w-full items-center justify-center gap-2 rounded border-2 border-deep-forest bg-emerald px-5 py-3 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest"
          >
            <Icon name="map" className="text-title-md" />
            <span>Open in Maps</span>
          </a>
        ) : null}

        {phone ? (
          <a
            href={`tel:${phone.replace(/\s+/g, "")}`}
            className="inline-flex w-full items-center justify-center gap-2 rounded border-2 border-deep-forest bg-surface px-5 py-3 font-label text-label-lg text-deep-forest wami-btn-shadow-gold hover:bg-soft-sand"
          >
            <Icon name="call" className="text-title-md" />
            <span>Call {delivery.customer.full_name ?? "customer"}</span>
          </a>
        ) : (
          <p className="rounded-md border border-outline-variant bg-surface px-4 py-2.5 text-center font-body text-body-sm text-muted-text">
            No customer phone number on file. Contact the vendor.
          </p>
        )}
      </div>

      {/* Update Status row */}
      <section className="flex flex-col gap-2.5">
        <span className="font-label text-label-sm uppercase tracking-wider text-muted-text">
          Update status
        </span>
        {steps.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {steps.map((step, index) => (
              <button
                key={step}
                type="button"
                disabled={busy}
                onClick={() => void advance(step)}
                className={`flex-1 rounded border-2 border-deep-forest px-4 py-2.5 font-label text-label-md transition-colors disabled:opacity-50 ${
                  step === "delivery_failed"
                    ? "bg-terracotta-soft text-on-terracotta-soft hover:bg-terracotta-tint"
                    : index === 0
                      ? "bg-nigerian-gold text-on-nigerian-gold hover:bg-gold-tint"
                      : "bg-surface text-deep-forest hover:bg-soft-sand"
                }`}
              >
                {riderStatusLabel(step)}
              </button>
            ))}
          </div>
        ) : (
          <p className="font-body text-body-sm text-muted-text">
            {CLOSED_STATUSES.has(delivery.status)
              ? "This delivery is closed. Nothing left to report."
              : "No rider action available from the current status."}
          </p>
        )}
        {actionError ? (
          <p role="alert" className="font-body text-body-sm text-on-terracotta-soft">
            {actionError}
          </p>
        ) : null}
      </section>

      {/* Dashed ORIGINAL DESCRIPTION, NOT VERIFIED */}
      <section className="flex flex-col gap-1.5 rounded-lg border-2 border-dashed border-deep-forest bg-surface p-4">
        <span className="font-label text-label-sm uppercase tracking-wider text-muted-text">
          Original description, not verified
        </span>
        <p className="font-body text-body-md text-on-surface">
          &ldquo;{delivery.original_description || "No description was recorded."}&rdquo;
        </p>
      </section>

      {/* Report Issue */}
      {steps.length > 0 ? (
        <section className="flex flex-col gap-2.5 rounded-lg border-2 border-deep-forest bg-surface p-4">
          <h2 className="font-headline text-headline-sm text-deep-forest">Report an issue</h2>
          <textarea
            value={note}
            onChange={(event) => setNote(event.target.value)}
            rows={2}
            placeholder="Gate is locked and customer is not answering"
            className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-3 py-2 font-body text-body-md"
          />
          <button
            type="button"
            disabled={busy || note.trim().length < MIN_ISSUE_NOTE}
            onClick={() => void sendIssue()}
            className="rounded border-2 border-deep-forest bg-surface px-4 py-2 font-label text-label-md text-deep-forest hover:bg-soft-sand disabled:opacity-50"
          >
            Send issue note
          </button>
          {issueSent ? (
            <p role="status" className="font-body text-body-sm text-emerald">
              Issue reported to the vendor.
            </p>
          ) : null}
        </section>
      ) : null}
    </RiderShell>
  );
}
