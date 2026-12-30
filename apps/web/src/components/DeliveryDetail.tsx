"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { VendorShell } from "@/components/shells/VendorShell";
import { Icon, LANGUAGE_LABELS, MapPreview } from "@/components/ui/BrandPrimitives";
import { DeliveryStatusBadge, VerificationBadge } from "@/components/ui/StatusBadge";
import {
  assignRiderToDelivery,
  cancelDelivery,
  fetchDelivery,
  fetchDeliveryAssignments,
  fetchRiders,
  startVerificationSession,
  updateDelivery,
  type DeliverySummary,
  type RiderAssignment,
  type RiderProfile,
} from "@/lib/api";

function stepState(status: string): number {
  if (status === "confirmed") return 4;
  if (status === "candidate_found" || status === "awaiting_confirmation") return 3;
  if (status === "in_progress") return 2;
  return 1;
}

export function DeliveryDetail({ deliveryId }: { deliveryId: string }) {
  const [delivery, setDelivery] = useState<DeliverySummary | null>(null);
  const [assignments, setAssignments] = useState<RiderAssignment[]>([]);
  const [riders, setRiders] = useState<RiderProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [link, setLink] = useState<string | null>(null);
  const [linkExpiry, setLinkExpiry] = useState<string | null>(null);
  const [linkBusy, setLinkBusy] = useState(false);
  const [linkError, setLinkError] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<"link" | "pin" | null>(null);

  const [selectedRiderId, setSelectedRiderId] = useState("");
  const [assignNotes, setAssignNotes] = useState("");
  const [overrideReason, setOverrideReason] = useState("");
  const [assignBusy, setAssignBusy] = useState(false);
  const [assignError, setAssignError] = useState<string | null>(null);
  const [assignSuccess, setAssignSuccess] = useState<string | null>(null);

  const [editingNotes, setEditingNotes] = useState(false);
  const [orderRefDraft, setOrderRefDraft] = useState("");
  const [notesDraft, setNotesDraft] = useState("");
  const [editBusy, setEditBusy] = useState(false);
  const [editError, setEditError] = useState<string | null>(null);

  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancelReason, setCancelReason] = useState("");
  const [cancelBusy, setCancelBusy] = useState(false);
  const [cancelError, setCancelError] = useState<string | null>(null);

  const load = useCallback(async () => {
    const [delRes, assignRes, ridersRes] = await Promise.all([
      fetchDelivery(deliveryId),
      fetchDeliveryAssignments(deliveryId),
      fetchRiders(),
    ]);
    if (delRes.ok) {
      setDelivery(delRes.delivery);
      setOrderRefDraft(delRes.delivery.order_reference ?? "");
      setNotesDraft(delRes.delivery.delivery_notes ?? "");
      setError(null);
    } else {
      setError(delRes.reason);
    }
    if (assignRes.ok) setAssignments(assignRes.items);
    if (ridersRes.ok) {
      setRiders(ridersRes.items);
    }
    setLoading(false);
  }, [deliveryId]);

  useEffect(() => {
    void load();
  }, [load]);

  const createLink = useCallback(async () => {
    setLinkBusy(true);
    setLinkError(null);
    const result = await startVerificationSession(deliveryId);
    setLinkBusy(false);
    if (result.ok) {
      setLink(result.verifyUrl);
      setLinkExpiry(result.expiresAt);
      await load();
    } else {
      setLinkError(result.reason);
    }
  }, [deliveryId, load]);

  const copyText = useCallback(async (text: string, which: "link" | "pin") => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(which);
      setTimeout(() => setCopiedKey(null), 2000);
    } catch {
      // Clipboard may be blocked in non-HTTPS contexts; keep text selectable on screen.
    }
  }, []);

  const handleAssign = useCallback(async () => {
    if (!selectedRiderId) return;
    setAssignBusy(true);
    setAssignError(null);
    setAssignSuccess(null);
    const result = await assignRiderToDelivery(deliveryId, {
      rider_id: selectedRiderId,
      notes: assignNotes.trim() || null,
      override_reason: overrideReason.trim() || null,
    });
    setAssignBusy(false);
    if (result.ok) {
      setAssignSuccess(`Assigned to ${result.assignment.rider_name ?? "rider"}.`);
      setSelectedRiderId("");
      setAssignNotes("");
      setOverrideReason("");
      await load();
    } else {
      setAssignError(result.reason);
    }
  }, [assignNotes, deliveryId, load, overrideReason, selectedRiderId]);

  const handleSaveNotes = useCallback(async () => {
    setEditBusy(true);
    setEditError(null);
    const res = await updateDelivery(deliveryId, {
      order_reference: orderRefDraft.trim() || null,
      delivery_notes: notesDraft.trim() || null,
    });
    setEditBusy(false);
    if (res.ok) {
      setDelivery(res.delivery);
      setEditingNotes(false);
    } else {
      setEditError(res.reason);
    }
  }, [deliveryId, notesDraft, orderRefDraft]);

  const handleCancelDelivery = useCallback(async () => {
    setCancelBusy(true);
    setCancelError(null);
    const res = await cancelDelivery(deliveryId, cancelReason.trim() || null);
    setCancelBusy(false);
    if (res.ok) {
      setDelivery(res.delivery);
      setCancelOpen(false);
      setCancelReason("");
      await load();
    } else {
      setCancelError(res.reason);
    }
  }, [cancelReason, deliveryId, load]);

  const topLeft = (
    <Link
      href="/deliveries"
      className="inline-flex items-center gap-1.5 font-label text-label-lg text-deep-forest hover:text-emerald"
    >
      <Icon name="arrow_back" className="text-title-md" />
      <span>Back to Deliveries</span>
    </Link>
  );

  if (loading) {
    return (
      <VendorShell topLeftSlot={topLeft}>
        <div className="flex flex-col gap-4">
          <div className="h-12 w-64 animate-pulse rounded bg-soft-sand" />
          <div className="h-28 animate-pulse rounded-lg bg-soft-sand" />
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="h-72 animate-pulse rounded-lg bg-soft-sand lg:col-span-7" />
            <div className="h-72 animate-pulse rounded-lg bg-soft-sand lg:col-span-5" />
          </div>
        </div>
      </VendorShell>
    );
  }

  if (error || !delivery) {
    return (
      <VendorShell topLeftSlot={topLeft}>
        <section
          role="alert"
          className="rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow"
        >
          <h1 className="font-headline text-headline-sm text-deep-forest">
            Delivery not available
          </h1>
          <p className="mt-2 font-body text-body-md text-muted-text">{error ?? "Not found"}</p>
          <Link
            href="/deliveries"
            className="mt-4 inline-flex rounded border-2 border-deep-forest bg-emerald px-4 py-2 font-label text-label-md text-on-emerald"
          >
            Back to deliveries
          </Link>
        </section>
      </VendorShell>
    );
  }

  const confirmed = delivery.address.verification_status === "confirmed";
  const currentStep = stepState(delivery.address.verification_status);
  const activeAssignment = assignments.find((a) => a.status === "active") ?? null;
  const availableRiders = riders.filter(
    (r) => r.is_active && r.availability_status === "available",
  );
  const canAssign =
    delivery.status === "awaiting_address" ||
    delivery.status === "address_confirmed" ||
    delivery.status === "assigned";
  const canCancel = canAssign;
  const canEdit =
    delivery.status !== "delivered" &&
    delivery.status !== "delivery_failed" &&
    delivery.status !== "cancelled";
  const needsOverride = delivery.status === "awaiting_address" && !confirmed;
  const coords =
    delivery.address.latitude !== null && delivery.address.longitude !== null
      ? `${delivery.address.latitude.toFixed(5)}, ${delivery.address.longitude.toFixed(5)}`
      : null;
  const mapsUrl = coords
    ? `https://www.google.com/maps/search/?api=1&query=${delivery.address.latitude},${delivery.address.longitude}`
    : null;

  const progressItems = [
    { num: 1, title: "Delivery Created", desc: delivery.reference },
    { num: 2, title: "Customer Clarifying", desc: confirmed ? "Completed" : "Via web link" },
    { num: 3, title: "Candidates Found", desc: currentStep >= 3 ? "Ready to review" : "Waiting" },
    {
      num: 4,
      title: "Customer Confirmed",
      desc: confirmed ? "Pin verified" : "Not confirmed yet",
    },
  ];

  return (
    <VendorShell topLeftSlot={topLeft}>
      {/* Identity & Actions */}
      <section className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div className="flex flex-col gap-1.5">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="font-display text-display-lg-mobile tabular-nums text-deep-forest lg:text-display-lg">
              {delivery.reference}
            </h1>
            <VerificationBadge status={delivery.address.verification_status} />
            <DeliveryStatusBadge status={delivery.status} />
          </div>
          <p className="font-body text-body-md text-muted-text">
            Customer: <strong className="text-on-surface">{delivery.customer.full_name}</strong>
            {delivery.order_reference ? (
              <>
                {" "}
                · Order <span className="font-mono text-mono-sm">{delivery.order_reference}</span>
              </>
            ) : null}{" "}
            · Language:{" "}
            {LANGUAGE_LABELS[delivery.customer.preferred_language] ??
              delivery.customer.preferred_language}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {!confirmed ? (
            <button
              type="button"
              disabled={linkBusy}
              onClick={() => void createLink()}
              className="inline-flex items-center gap-1.5 rounded border-2 border-deep-forest bg-surface px-4 py-2 font-label text-label-lg text-deep-forest wami-btn-shadow-gold hover:bg-soft-sand disabled:opacity-50"
            >
              <Icon name="link" className="text-title-md" />
              <span>{linkBusy ? "Creating..." : "Create verification link"}</span>
            </button>
          ) : null}
          {canAssign ? (
            <a
              href="#assign-rider"
              className="inline-flex items-center gap-1.5 rounded border-2 border-deep-forest bg-emerald px-5 py-2 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest"
            >
              <Icon name="two_wheeler" className="text-title-md" />
              <span>{activeAssignment ? "Reassign Rider" : "Assign Rider"}</span>
            </a>
          ) : null}
          {canCancel ? (
            <button
              type="button"
              onClick={() => setCancelOpen((open) => !open)}
              className="inline-flex items-center gap-1.5 rounded border-2 border-deep-forest bg-terracotta-soft px-4 py-2 font-label text-label-lg text-on-terracotta-soft hover:bg-terracotta-tint"
            >
              <Icon name="cancel" className="text-title-md" />
              <span>Cancel delivery</span>
            </button>
          ) : null}
        </div>
      </section>

      {cancelOpen && canCancel ? (
        <section
          role="region"
          aria-label="Cancel delivery confirmation"
          className="flex flex-col gap-3 rounded-lg border-2 border-deep-forest bg-terracotta-soft p-5 text-on-terracotta-soft wami-card-shadow-sm"
        >
          <h2 className="font-headline text-headline-sm text-deep-forest">
            Cancel {delivery.reference}?
          </h2>
          <p className="font-body text-body-sm">
            {activeAssignment
              ? "This will unassign the current rider and mark the delivery as cancelled."
              : "This will mark the delivery as cancelled."}
          </p>
          <input
            value={cancelReason}
            onChange={(e) => setCancelReason(e.target.value)}
            placeholder="Optional cancellation reason (e.g. Customer rescheduled)"
            className="rounded-md border-2 border-deep-forest bg-surface px-3.5 py-2 font-body text-body-md text-on-surface"
          />
          {cancelError ? (
            <p role="alert" className="font-body text-body-sm text-deep-forest">
              {cancelError}
            </p>
          ) : null}
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={cancelBusy}
              onClick={() => void handleCancelDelivery()}
              className="rounded border-2 border-deep-forest bg-deep-forest px-4 py-2 font-label text-label-md text-on-deep-forest disabled:opacity-50"
            >
              {cancelBusy ? "Cancelling..." : "Confirm cancellation"}
            </button>
            <button
              type="button"
              onClick={() => setCancelOpen(false)}
              className="rounded border-2 border-deep-forest bg-surface px-4 py-2 font-label text-label-md text-deep-forest"
            >
              Keep delivery
            </button>
          </div>
        </section>
      ) : null}

      {/* 4-Step Verification Progress Stepper */}
      <section
        aria-label="Verification progress"
        className="rounded-lg border-2 border-deep-forest bg-surface p-4 wami-card-shadow sm:p-5"
      >
        <div className="mb-3 flex items-center justify-between gap-2">
          <span className="font-label text-label-md uppercase tracking-wider text-muted-text">
            Verification Progress
          </span>
          <span className="font-label text-label-md tabular-nums text-emerald">
            Step {currentStep} of 4{confirmed ? " · Complete" : ""}
          </span>
        </div>

        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
          {progressItems.map((step) => {
            const done = step.num < currentStep || (step.num === 4 && confirmed);
            const active = step.num === currentStep && !confirmed;
            return (
              <div
                key={step.num}
                className={`flex items-center gap-2.5 rounded px-3.5 py-2.5 ${
                  done
                    ? "border border-emerald bg-muted-sage text-on-muted-sage"
                    : active
                      ? "border-2 border-deep-forest bg-gold-soft text-on-gold-soft"
                      : "border border-outline-variant bg-warm-ivory text-muted-text"
                }`}
              >
                <span
                  className={`inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full font-label text-label-md ${
                    done
                      ? "bg-emerald text-on-emerald"
                      : active
                        ? "bg-deep-forest text-on-deep-forest"
                        : "bg-soft-sand text-on-soft-sand"
                  }`}
                >
                  {done ? <Icon name="check" className="text-label-md" /> : step.num}
                </span>
                <div className="min-w-0">
                  <p className="font-label text-label-md">{step.title}</p>
                  <p className="truncate font-body text-body-sm opacity-80">{step.desc}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Two-Column Split */}
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-12">
        {/* LEFT COLUMN (7 cols): Verification Link, Delivery Notes & Rider Assignment */}
        <div className="flex flex-col gap-6 lg:col-span-7">
          {!confirmed ? (
            <section className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow sm:p-6">
              <div className="flex items-start gap-3">
                <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded bg-gold-soft text-on-gold-soft">
                  <Icon name="link" className="text-title-md" />
                </span>
                <div>
                  <h2 className="font-headline text-headline-sm text-deep-forest">
                    Customer verification link
                  </h2>
                  <p className="font-body text-body-sm text-muted-text">
                    Send this private link to the customer so they can clarify landmarks, share GPS,
                    and confirm their exact destination. Creating a new link cancels any earlier
                    one.
                  </p>
                </div>
              </div>

              {linkError ? (
                <p role="alert" className="font-body text-body-sm text-on-terracotta-soft">
                  {linkError}
                </p>
              ) : null}

              {link ? (
                <div className="flex flex-col gap-3 rounded-md border-2 border-dashed border-deep-forest bg-warm-ivory p-4">
                  <p className="font-label text-label-md text-muted-text">
                    Shown once. Valid until{" "}
                    {linkExpiry ? new Date(linkExpiry).toLocaleString("en-NG") : "expiry"}.
                  </p>
                  <a
                    href={link}
                    className="block break-all font-mono text-mono-sm text-emerald underline"
                  >
                    {link}
                  </a>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => void copyText(link, "link")}
                      className="inline-flex items-center gap-1.5 rounded border-2 border-deep-forest bg-surface px-3.5 py-1.5 font-label text-label-md text-deep-forest wami-btn-shadow-gold hover:bg-soft-sand"
                    >
                      <Icon name="content_copy" className="text-label-lg" />
                      <span>{copiedKey === "link" ? "Copied!" : "Copy link"}</span>
                    </button>
                    <a
                      href={link}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 rounded border-2 border-deep-forest bg-emerald px-3.5 py-1.5 font-label text-label-md text-on-emerald wami-btn-shadow hover:bg-deep-forest"
                    >
                      <Icon name="open_in_new" className="text-label-lg" />
                      <span>Open link</span>
                    </a>
                  </div>
                </div>
              ) : (
                <div>
                  <button
                    type="button"
                    disabled={linkBusy}
                    onClick={() => void createLink()}
                    className="inline-flex items-center gap-2 rounded border-2 border-deep-forest bg-deep-forest px-4 py-2 font-label text-label-md text-on-deep-forest wami-btn-shadow hover:bg-emerald disabled:opacity-50"
                  >
                    <Icon name="add_link" className="text-title-md" />
                    <span>{linkBusy ? "Creating..." : "Create verification link"}</span>
                  </button>
                </div>
              )}
            </section>
          ) : null}

          <section className="rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow sm:p-6">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-headline text-headline-sm text-deep-forest">
                Order &amp; delivery notes
              </h2>
              {canEdit && !editingNotes ? (
                <button
                  type="button"
                  onClick={() => setEditingNotes(true)}
                  className="inline-flex items-center gap-1 rounded border border-deep-forest bg-warm-ivory px-3 py-1 font-label text-label-sm text-deep-forest hover:bg-soft-sand"
                >
                  <Icon name="edit" className="text-label-md" />
                  <span>Edit</span>
                </button>
              ) : null}
            </div>

            {editingNotes ? (
              <div className="mt-3 flex flex-col gap-3">
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-sm text-deep-forest">
                    Order reference
                  </span>
                  <input
                    value={orderRefDraft}
                    onChange={(e) => setOrderRefDraft(e.target.value)}
                    placeholder="ORD-8821"
                    className="rounded-md border-2 border-deep-forest bg-warm-ivory px-3 py-2 font-body text-body-md"
                  />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-sm text-deep-forest">Delivery notes</span>
                  <textarea
                    rows={3}
                    value={notesDraft}
                    onChange={(e) => setNotesDraft(e.target.value)}
                    placeholder="Gate instructions, fragile item note..."
                    className="rounded-md border-2 border-deep-forest bg-warm-ivory px-3 py-2 font-body text-body-md"
                  />
                </label>
                {editError ? (
                  <p role="alert" className="font-body text-body-sm text-on-terracotta-soft">
                    {editError}
                  </p>
                ) : null}
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    disabled={editBusy}
                    onClick={() => void handleSaveNotes()}
                    className="rounded border-2 border-deep-forest bg-emerald px-4 py-1.5 font-label text-label-md text-on-emerald disabled:opacity-50"
                  >
                    {editBusy ? "Saving..." : "Save changes"}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setEditingNotes(false);
                      setOrderRefDraft(delivery.order_reference ?? "");
                      setNotesDraft(delivery.delivery_notes ?? "");
                      setEditError(null);
                    }}
                    className="rounded border-2 border-deep-forest bg-surface px-4 py-1.5 font-label text-label-md text-deep-forest"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <div className="mt-2 flex flex-col gap-1.5 font-body text-body-md text-on-surface">
                <p>
                  <span className="font-label text-label-sm uppercase text-muted-text">
                    Order ref:{" "}
                  </span>
                  {delivery.order_reference || "—"}
                </p>
                <p>{delivery.delivery_notes || "No delivery notes."}</p>
              </div>
            )}
          </section>

          {/* Rider Assignment & History (wired to T-015 backend endpoints!) */}
          <section
            id="assign-rider"
            className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow sm:p-6"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded bg-muted-sage text-deep-forest">
                  <Icon name="two_wheeler" className="text-title-md" />
                </span>
                <div>
                  <h2 className="font-headline text-headline-sm text-deep-forest">
                    Rider assignment
                  </h2>
                  <p className="font-body text-body-sm text-muted-text">
                    {activeAssignment
                      ? `Currently assigned to ${activeAssignment.rider_name ?? "rider"}`
                      : "No rider actively assigned yet."}
                  </p>
                </div>
              </div>
              {activeAssignment ? <DeliveryStatusBadge status={delivery.status} /> : null}
            </div>

            {canAssign ? (
              <div className="flex flex-col gap-3 border-t border-outline-variant pt-4">
                {needsOverride ? (
                  <div className="flex items-start gap-2 rounded-md border-2 border-dashed border-terracotta bg-terracotta-soft p-3 text-on-terracotta-soft">
                    <Icon name="warning" className="mt-0.5 shrink-0 text-title-md" />
                    <p className="font-body text-body-sm">
                      This destination is not confirmed yet. Assigning a rider now requires an
                      override reason (at least 10 characters), logged for audit (ADR-008 D-5).
                    </p>
                  </div>
                ) : null}

                {availableRiders.length === 0 ? (
                  <p className="font-body text-body-sm text-muted-text">
                    No riders are currently available. A rider must be active and marked available
                    to be assigned.
                  </p>
                ) : (
                  <>
                    <div className="flex flex-col gap-1.5">
                      <label
                        htmlFor="rider-select"
                        className="font-label text-label-md text-deep-forest"
                      >
                        Choose available rider
                      </label>
                      <select
                        id="rider-select"
                        value={selectedRiderId}
                        onChange={(event) => setSelectedRiderId(event.target.value)}
                        className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md text-on-surface focus:outline-none focus:ring-2 focus:ring-emerald"
                      >
                        <option value="">Select a rider...</option>
                        {availableRiders.map((rider) => (
                          <option key={rider.id} value={rider.id}>
                            {rider.full_name || "Rider"}
                            {rider.vehicle_type ? ` · ${rider.vehicle_type}` : ""}
                          </option>
                        ))}
                      </select>
                    </div>

                    {needsOverride ? (
                      <div className="flex flex-col gap-1.5">
                        <label
                          htmlFor="override-reason"
                          className="font-label text-label-md text-deep-forest"
                        >
                          Override reason (required, 10+ characters)
                        </label>
                        <input
                          id="override-reason"
                          value={overrideReason}
                          onChange={(event) => setOverrideReason(event.target.value)}
                          placeholder="e.g. Customer asked us to dispatch urgently and call on arrival"
                          className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md text-on-surface focus:outline-none focus:ring-2 focus:ring-emerald"
                        />
                      </div>
                    ) : null}

                    <div className="flex flex-col gap-1.5">
                      <label
                        htmlFor="assign-notes"
                        className="font-label text-label-md text-deep-forest"
                      >
                        Note for rider (optional)
                      </label>
                      <input
                        id="assign-notes"
                        value={assignNotes}
                        onChange={(event) => setAssignNotes(event.target.value)}
                        placeholder="e.g. Call customer when at junction"
                        className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2 font-body text-body-md text-on-surface focus:outline-none focus:ring-2 focus:ring-emerald"
                      />
                    </div>

                    <div className="flex flex-wrap items-center gap-3">
                      <button
                        type="button"
                        disabled={
                          assignBusy ||
                          !selectedRiderId ||
                          (needsOverride && overrideReason.trim().length < 10)
                        }
                        onClick={() => void handleAssign()}
                        className="inline-flex items-center gap-1.5 rounded border-2 border-deep-forest bg-emerald px-4 py-2 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest disabled:opacity-50"
                      >
                        <Icon name="two_wheeler" className="text-title-md" />
                        <span>
                          {assignBusy
                            ? "Assigning..."
                            : activeAssignment
                              ? "Reassign rider"
                              : "Assign rider"}
                        </span>
                      </button>
                    </div>
                  </>
                )}

                {assignError ? (
                  <p role="alert" className="font-body text-body-sm text-on-terracotta-soft">
                    {assignError}
                  </p>
                ) : null}
                {assignSuccess ? (
                  <p role="status" className="font-body text-body-sm text-emerald">
                    {assignSuccess}
                  </p>
                ) : null}
              </div>
            ) : null}

            {assignments.length > 0 ? (
              <div className="border-t border-outline-variant pt-4">
                <h3 className="mb-2 font-label text-label-sm uppercase tracking-wider text-muted-text">
                  Assignment history
                </h3>
                <ul className="divide-y divide-outline-variant">
                  {assignments.map((row) => (
                    <li
                      key={row.id}
                      className="flex flex-wrap items-center justify-between gap-2 py-2 font-body text-body-sm"
                    >
                      <span className="text-on-surface">
                        <strong className="text-deep-forest">{row.rider_name ?? "Rider"}</strong>
                        {row.notes ? ` · ${row.notes}` : ""}
                      </span>
                      <span className="rounded-full bg-soft-sand px-2.5 py-0.5 font-label text-label-sm capitalize text-on-soft-sand">
                        {row.status}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
          </section>
        </div>

        {/* RIGHT COLUMN (5 cols): Unverified Input vs Confirmed Destination */}
        <div className="flex flex-col gap-6 lg:col-span-5">
          {/* UNVERIFIED: Original Customer Description */}
          <article className="flex flex-col gap-3 rounded-lg border-2 border-dashed border-deep-forest bg-warm-ivory p-5 sm:p-6">
            <header className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-label text-label-sm uppercase tracking-wider text-muted-text">
                Original description · Not verified
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-gold-soft px-2.5 py-0.5 font-label text-label-sm text-on-gold-soft">
                <Icon name="diamond" className="text-label-sm" />
                <span>Unverified input</span>
              </span>
            </header>
            <p className="font-body text-body-lg text-on-surface text-pretty">
              &ldquo;{delivery.address.original_description}&rdquo;
            </p>
            <p className="font-body text-body-sm text-muted-text">
              Preserved verbatim for context. Wámi never routes riders to unverified text without
              customer confirmation.
            </p>
          </article>

          {/* VERIFIED: Confirmed Destination */}
          {confirmed ? (
            <article className="flex flex-col gap-4 rounded-lg border-2 border-emerald bg-surface p-5 wami-card-shadow-emerald sm:p-6">
              <header className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-label text-label-sm uppercase tracking-wider text-emerald">
                  Confirmed destination
                </span>
                <span className="inline-flex items-center gap-1 rounded-full bg-muted-sage px-2.5 py-0.5 font-label text-label-sm text-on-muted-sage">
                  <Icon name="verified" className="text-label-sm" />
                  <span>Customer Verified</span>
                </span>
              </header>

              <MapPreview
                mode="confirmed"
                latitude={delivery.address.latitude}
                longitude={delivery.address.longitude}
                heightClass="h-44"
              />

              {coords ? (
                <p className="font-mono text-mono-sm tabular-nums text-deep-forest">{coords}</p>
              ) : null}

              <footer className="flex flex-wrap items-center gap-2.5">
                {mapsUrl ? (
                  <a
                    href={mapsUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex flex-1 items-center justify-center gap-1.5 rounded border-2 border-deep-forest bg-emerald px-4 py-2 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest"
                  >
                    <Icon name="map" className="text-title-md" />
                    <span>Open in Maps</span>
                  </a>
                ) : null}
                {coords ? (
                  <button
                    type="button"
                    onClick={() => void copyText(coords, "pin")}
                    className="inline-flex items-center justify-center gap-1.5 rounded border-2 border-deep-forest bg-surface px-4 py-2 font-label text-label-lg text-deep-forest wami-btn-shadow-gold hover:bg-soft-sand"
                  >
                    <Icon name="content_copy" className="text-title-md" />
                    <span>{copiedKey === "pin" ? "Copied" : "Copy Pin"}</span>
                  </button>
                ) : null}
              </footer>
            </article>
          ) : (
            <article className="flex flex-col gap-2 rounded-lg border-2 border-dashed border-nigerian-gold bg-surface p-5 sm:p-6">
              <span className="font-label text-label-sm uppercase tracking-wider text-on-gold-soft">
                Awaiting confirmation
              </span>
              <h2 className="font-headline text-headline-sm text-deep-forest">
                No confirmed destination yet
              </h2>
              <p className="font-body text-body-sm text-muted-text">
                Nothing becomes confirmed until the customer explicitly picks a candidate or shares
                and confirms their GPS position.
              </p>
            </article>
          )}
        </div>
      </div>
    </VendorShell>
  );
}
