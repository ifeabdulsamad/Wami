"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { VendorGuard } from "@/components/VendorGuard";
import { VendorShell } from "@/components/shells/VendorShell";
import { Icon } from "@/components/ui/BrandPrimitives";
import { VerificationBadge } from "@/components/ui/StatusBadge";
import { fetchDeliveries, type DeliverySummary } from "@/lib/api";

function VerificationHistoryContent() {
  const [items, setItems] = useState<DeliverySummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void fetchDeliveries().then((res) => {
      if (res.ok) setItems(res.items);
      else setError(res.reason);
      setLoading(false);
    });
  }, []);

  return (
    <VendorShell>
      <section className="flex flex-col gap-1">
        <h1 className="font-display text-display-lg-mobile text-deep-forest lg:text-display-lg">
          Verification History
        </h1>
        <p className="max-w-prose font-body text-body-md text-muted-text">
          Current verification outcomes derived from your deliveries. A dedicated session-by-session
          attempt history endpoint has not been added to the API yet.
        </p>
      </section>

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
            No verification records yet. Create a delivery to begin.
          </p>
        </div>
      ) : (
        <section className="overflow-hidden rounded-lg border-2 border-deep-forest bg-surface wami-card-shadow">
          <ul className="divide-y divide-outline-variant">
            {items.map((item) => (
              <li
                key={item.id}
                className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center sm:p-5"
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-mono-sm font-bold text-deep-forest">
                      {item.reference}
                    </span>
                    <span className="font-title text-title-md text-deep-forest">
                      {item.customer.full_name}
                    </span>
                  </div>
                  <p className="mt-1 truncate font-body text-body-sm text-muted-text">
                    {item.address.original_description}
                  </p>
                </div>
                <div className="flex shrink-0 items-center gap-3">
                  <VerificationBadge status={item.address.verification_status} />
                  <Link
                    href={`/deliveries/${item.id}`}
                    className="rounded border-2 border-deep-forest bg-surface px-3 py-1 font-label text-label-md text-deep-forest hover:bg-soft-sand"
                  >
                    Open
                  </Link>
                </div>
              </li>
            ))}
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
