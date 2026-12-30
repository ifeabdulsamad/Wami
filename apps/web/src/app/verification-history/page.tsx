"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { VendorGuard } from "@/components/VendorGuard";
import { VendorShell } from "@/components/shells/VendorShell";
import { Icon } from "@/components/ui/BrandPrimitives";
import { VerificationBadge } from "@/components/ui/StatusBadge";
import {
  escalateVerificationSession,
  fetchVerificationHistory,
  type VerificationHistoryItem,
} from "@/lib/api";

const SESSION_LABELS: Record<string, string> = {
  pending: "Pending",
  collecting_information: "Collecting info",
  awaiting_gps: "Awaiting GPS",
  awaiting_confirmation: "Awaiting confirmation",
  confirmed: "Confirmed",
  rejected: "Rejected",
  expired: "Expired",
  escalated: "Escalated",
  failed: "Failed",
};

function VerificationHistoryContent() {
  const [items, setItems] = useState<VerificationHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const load = useCallback(async () => {
    const res = await fetchVerificationHistory();
    if (res.ok) {
      setItems(res.items);
      setError(null);
    } else {
      setError(res.reason);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleEscalate = useCallback(
    async (sessionId: string) => {
      setBusyId(sessionId);
      setActionError(null);
      const res = await escalateVerificationSession(sessionId);
      setBusyId(null);
      if (res.ok) {
        await load();
      } else {
        setActionError(res.reason);
      }
    },
    [load],
  );

  return (
    <VendorShell>
      <section className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-display-lg-mobile text-deep-forest lg:text-display-lg">
            Verification History
          </h1>
          <p className="mt-1 max-w-prose font-body text-body-md text-muted-text">
            Session-by-session verification links, confirmation channels, and escalations across your
            deliveries.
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

      {actionError ? (
        <div
          role="alert"
          className="rounded-lg border-2 border-deep-forest bg-terracotta-soft p-4 font-body text-body-sm text-on-terracotta-soft"
        >
          {actionError}
        </div>
      ) : null}

      {loading ? (
        <div className="h-40 animate-pulse rounded-lg border-2 border-deep-forest bg-soft-sand" />
      ) : error ? (
        <div
          role="alert"
          className="rounded-lg border-2 border-deep-forest bg-terracotta-soft p-5 text-on-terracotta-soft"
        >
          {error}
        </div>
      ) : items.length === 0 ? (
        <div className="flex flex-col items-center gap-3 rounded-lg border-2 border-dashed border-deep-forest bg-surface p-10 text-center">
          <Icon name="history" className="text-display-lg text-muted-text" />
          <p className="font-body text-body-md text-muted-text">
            No verification sessions yet. Create a delivery and issue a verification link to begin.
          </p>
        </div>
      ) : (
        <section className="overflow-hidden rounded-lg border-2 border-deep-forest bg-surface wami-card-shadow">
          <ul className="divide-y divide-outline-variant">
            {items.map((item) => {
              const canEscalate =
                !item.customer_confirmed &&
                !item.revoked_at &&
                item.session_status !== "confirmed" &&
                item.session_status !== "escalated" &&
                item.verification_status !== "confirmed";

              return (
                <li
                  key={item.id}
                  className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center sm:p-5"
                >
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-mono-sm font-bold text-deep-forest">
                        {item.delivery_reference}
                      </span>
                      <span className="font-title text-title-md text-deep-forest">
                        {item.customer_name}
                      </span>
                      <span className="rounded-full bg-soft-sand px-2.5 py-0.5 font-label text-label-sm text-deep-forest">
                        {SESSION_LABELS[item.session_status] ?? item.session_status}
                      </span>
                      {item.revoked_at ? (
                        <span className="rounded-full bg-terracotta-soft px-2.5 py-0.5 font-label text-label-sm text-on-terracotta-soft">
                          Revoked
                        </span>
                      ) : null}
                    </div>
                    <p className="mt-1 truncate font-body text-body-sm text-muted-text">
                      {item.original_description}
                    </p>
                    <p className="mt-1 font-body text-body-sm text-muted-text">
                      Link <span className="font-mono">{item.token_prefix}…</span> ·{" "}
                      {new Date(item.created_at).toLocaleString("en-NG")}
                      {item.confirmed_at
                        ? ` · Confirmed via ${item.confirmed_by_channel ?? "web"}`
                        : ""}
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap items-center gap-2.5">
                    <VerificationBadge status={item.verification_status} />
                    {canEscalate ? (
                      <button
                        type="button"
                        disabled={busyId === item.id}
                        onClick={() => void handleEscalate(item.id)}
                        className="rounded border-2 border-deep-forest bg-gold-soft px-3 py-1 font-label text-label-md text-on-gold-soft hover:bg-nigerian-gold disabled:opacity-50"
                      >
                        {busyId === item.id ? "Escalating..." : "Escalate"}
                      </button>
                    ) : null}
                    <Link
                      href={`/deliveries/${item.delivery_id}`}
                      className="rounded border-2 border-deep-forest bg-surface px-3 py-1 font-label text-label-md text-deep-forest hover:bg-soft-sand"
                    >
                      Open
                    </Link>
                  </div>
                </li>
              );
            })}
          </ul>
        </section>
      )}
    </VendorShell>
  );
}

export default function VerificationHistoryPage() {
  return (
    <VendorGuard>
      <VerificationHistoryContent />
    </VendorGuard>
  );
}
