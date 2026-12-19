"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import {
  fetchDelivery,
  startVerificationSession,
  type DeliverySummary,
} from "@/lib/api";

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

export function DeliveryDetail({ deliveryId }: { deliveryId: string }) {
  const [delivery, setDelivery] = useState<DeliverySummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [link, setLink] = useState<string | null>(null);
  const [linkExpiry, setLinkExpiry] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [linkError, setLinkError] = useState<string | null>(null);

  const load = useCallback(async () => {
    const result = await fetchDelivery(deliveryId);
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

  const createLink = useCallback(async () => {
    setBusy(true);
    setLinkError(null);
    const result = await startVerificationSession(deliveryId);
    setBusy(false);
    if (result.ok) {
      setLink(result.verifyUrl);
      setLinkExpiry(result.expiresAt);
      await load();
    } else {
      setLinkError(result.reason);
    }
  }, [deliveryId, load]);

  if (loading) {
    return <p className="font-body text-body-md text-muted-text">Loading delivery...</p>;
  }

  if (error || !delivery) {
    return (
      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6">
        <h1 className="font-headline text-headline-sm text-deep-forest">Delivery not available</h1>
        <p className="mt-2 font-body text-body-md text-muted-text">{error ?? "Not found"}</p>
        <Link href="/deliveries" className="mt-4 inline-block font-label text-label-md text-emerald">
          Back to deliveries
        </Link>
      </section>
    );
  }

  const confirmed = delivery.address.verification_status === "confirmed";

  return (
    <div className="space-y-6">
      <div>
        <Link href="/deliveries" className="font-label text-label-md text-emerald">
          Back to deliveries
        </Link>
      </div>

      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6 shadow-card-soft">
        <p className="font-label text-label-md uppercase tracking-[0.2em] text-muted-text">
          {delivery.order_reference ?? "No order reference"}
        </p>
        <h1 className="mt-1 font-headline text-headline-md text-deep-forest">
          {delivery.reference}
        </h1>
        <p className="mt-2 font-body text-body-md text-muted-text">
          {delivery.customer.full_name} · {STATUS_LABELS[delivery.status] ?? delivery.status}
        </p>
      </section>

      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6">
        <h2 className="font-headline text-headline-sm text-deep-forest">
          What the customer said
        </h2>
        <blockquote className="mt-3 border-l-4 border-nigerian-gold pl-4 font-body text-body-lg text-deep-forest">
          {delivery.address.original_description}
        </blockquote>
        <p className="mt-4 font-body text-body-md text-muted-text">
          Verification:{" "}
          <strong className="text-deep-forest">
            {VERIFICATION_LABELS[delivery.address.verification_status] ??
              delivery.address.verification_status}
          </strong>
        </p>

        {confirmed && delivery.address.latitude !== null && delivery.address.longitude !== null ? (
          <p className="mt-2 font-body text-body-md text-muted-text">
            Confirmed destination: {delivery.address.latitude.toFixed(5)},{" "}
            {delivery.address.longitude.toFixed(5)}
          </p>
        ) : (
          <p className="mt-2 font-body text-body-md text-muted-text">
            No destination yet. Nothing is confirmed until the customer says so.
          </p>
        )}
      </section>

      {!confirmed ? (
        <section className="rounded-lg border-2 border-outline-variant bg-surface p-6">
          <h2 className="font-headline text-headline-sm text-deep-forest">Customer link</h2>
          <p className="mt-2 font-body text-body-md text-muted-text">
            Sends the customer to a private page where they choose or reject the destination.
            Creating a new link cancels the previous one.
          </p>
          <button
            type="button"
            onClick={createLink}
            disabled={busy}
            className="mt-4 rounded-lg bg-deep-forest px-4 py-2 font-label text-label-md text-warm-ivory disabled:opacity-50"
          >
            Create verification link
          </button>

          {linkError ? (
            <p role="alert" className="mt-3 font-body text-body-sm text-terracotta">
              {linkError}
            </p>
          ) : null}

          {link ? (
            <div className="mt-4 rounded-md border-2 border-dashed border-deep-forest p-4">
              <p className="font-label text-label-md text-muted-text">
                Shown once. Valid until {linkExpiry ?? "it expires"}.
              </p>
              <a
                href={link}
                className="mt-2 block break-all font-mono text-mono-sm text-emerald underline"
              >
                {link}
              </a>
            </div>
          ) : null}
        </section>
      ) : null}
    </div>
  );
}
