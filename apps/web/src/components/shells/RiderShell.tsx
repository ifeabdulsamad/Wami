"use client";

import React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { AdireStripe, BrandMark, Icon } from "@/components/ui/BrandPrimitives";
import { NotificationBell } from "@/components/ui/NotificationBell";
import { isAuthConfigured, signOut } from "@/lib/auth";

/**
 * Responsive Rider Portal shell matching Docs/Design/rider_delivery_110f55.png:
 * - Full-bleed Deep Forest header with `Wámi Rider` brand mark + live subtitle
 * - Mobile-first (`max-w-3xl`) centered workspace that scales cleanly on desktop
 */
export function RiderShell({
  subtitle,
  maxWidthClass = "max-w-3xl",
  children,
}: {
  subtitle?: string;
  maxWidthClass?: string;
  children: React.ReactNode;
}) {
  const router = useRouter();
  const authConfigured = isAuthConfigured();

  async function handleSignOut() {
    await signOut();
    router.replace("/sign-in");
  }

  return (
    <div className="flex min-h-screen w-full flex-col bg-warm-ivory text-on-background">
      <AdireStripe />

      <header className="border-b-2 border-deep-forest bg-deep-forest text-on-deep-forest">
        <div
          className={`mx-auto flex w-full ${maxWidthClass} items-center justify-between gap-3 px-4 py-3.5 sm:px-6`}
        >
          <Link href="/rider/deliveries" className="min-w-0">
            <BrandMark inverted label="Wámi Rider" size="sm" subtitle={subtitle} />
          </Link>
          <div className="flex items-center gap-2">
            <NotificationBell inverted />
            {authConfigured ? (
              <button
                type="button"
                onClick={handleSignOut}
                className="inline-flex shrink-0 items-center gap-1 rounded-full bg-soft-sand px-3 py-1 font-label text-label-md text-on-soft-sand hover:bg-warm-ivory"
              >
                <Icon name="logout" className="text-label-md" />
                <span>Sign out</span>
              </button>
            ) : (
              <span className="inline-flex shrink-0 items-center rounded-full bg-soft-sand px-3 py-1 font-label text-label-md text-on-soft-sand">
                Dev bypass
              </span>
            )}
          </div>
        </div>
      </header>

      <main
        className={`mx-auto flex w-full ${maxWidthClass} flex-1 flex-col gap-5 px-4 pb-12 pt-5 sm:px-6`}
      >
        {children}
      </main>
    </div>
  );
}
