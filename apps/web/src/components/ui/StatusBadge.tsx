import React from "react";
import { Icon } from "@/components/ui/BrandPrimitives";

export const VERIFICATION_LABELS: Record<string, string> = {
  pending: "Awaiting verification",
  in_progress: "In conversation",
  candidate_found: "Location found",
  awaiting_confirmation: "Awaiting confirmation",
  confirmed: "Confirmed by customer",
  needs_review: "Needs review",
  failed: "Failed",
};

export const DELIVERY_STATUS_LABELS: Record<string, string> = {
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

/** Status pill for verification_status — always uses text + icon, never colour alone. */
export function VerificationBadge({ status }: { status: string }) {
  const label = VERIFICATION_LABELS[status] ?? status;

  if (status === "confirmed") {
    return (
      <span
        role="status"
        className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-muted-sage px-3 py-1 font-label text-label-md text-on-muted-sage"
      >
        <Icon name="check" className="text-label-lg" />
        <span>{label}</span>
      </span>
    );
  }
  if (status === "needs_review" || status === "failed") {
    return (
      <span
        role="status"
        className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-terracotta-soft px-3 py-1 font-label text-label-md text-on-terracotta-soft"
      >
        <Icon name="priority_high" className="text-label-md" />
        <span>{label}</span>
      </span>
    );
  }
  if (status === "in_progress") {
    return (
      <span
        role="status"
        className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-info-soft px-3 py-1 font-label text-label-md text-on-info-soft"
      >
        <Icon name="chat" className="text-label-md" />
        <span>{label}</span>
      </span>
    );
  }
  if (status === "candidate_found" || status === "awaiting_confirmation") {
    return (
      <span
        role="status"
        className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-gold-soft px-3 py-1 font-label text-label-md text-on-gold-soft"
      >
        <Icon name="diamond" className="text-label-md" />
        <span>{label}</span>
      </span>
    );
  }
  return (
    <span
      role="status"
      className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-soft-sand px-3 py-1 font-label text-label-md text-on-soft-sand"
    >
      <Icon name="schedule" className="text-label-md" />
      <span>{label}</span>
    </span>
  );
}

/** Status pill for deliveries.status (kept visually separate from verification_status). */
export function DeliveryStatusBadge({ status }: { status: string }) {
  const label = DELIVERY_STATUS_LABELS[status] ?? status;

  if (status === "delivered") {
    return (
      <span className="inline-flex shrink-0 items-center whitespace-nowrap rounded-full bg-muted-sage px-3 py-1 font-label text-label-md text-on-muted-sage">
        {label}
      </span>
    );
  }
  if (status === "delivery_failed" || status === "cancelled") {
    return (
      <span className="inline-flex shrink-0 items-center whitespace-nowrap rounded-full bg-terracotta-soft px-3 py-1 font-label text-label-md text-on-terracotta-soft">
        {label}
      </span>
    );
  }
  if (status === "picked_up" || status === "in_transit" || status === "arrived") {
    return (
      <span className="inline-flex shrink-0 items-center whitespace-nowrap rounded border border-deep-forest bg-nigerian-gold px-3 py-1 font-label text-label-md text-on-nigerian-gold">
        {label}
      </span>
    );
  }
  return (
    <span className="inline-flex shrink-0 items-center whitespace-nowrap rounded-full bg-soft-sand px-3 py-1 font-label text-label-md text-on-soft-sand">
      {label}
    </span>
  );
}
