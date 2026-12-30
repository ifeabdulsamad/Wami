"use client";

import React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { AdireStripe, BrandMark, Icon } from "@/components/ui/BrandPrimitives";
import { NotificationBell } from "@/components/ui/NotificationBell";
import { isAuthConfigured, signOut } from "@/lib/auth";

/** Mobile-first Deep Forest header shell matching Docs/Design/rider_delivery_110f55.png. */
export function RiderShell({
  subtitle,
  children,
}: {
  subtitle?: string;
  children: React.ReactNode;
}) {
  const router = useRouter();
  const authConfigured = isAuthConfigured();

  async function handleSignOut() {
    await signOut();
    router.replace("/sign-in");
  }

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-md flex-col bg-warm-ivory text-on-background">
      <AdireStripe />

      <header className="flex items-center justify-between gap-3 bg-deep-forest px-4 py-3.5 text-on-deep-forest">
        <Link href="/rider/deliveries" className="min-w-0">
          <BrandMark inverted size="sm" subtitle={subtitle} />
        </Link>
        <div className="flex items-center gap-2">
          <NotificationBell inverted />
          {authConfigured ? (
            <button
              type="button"
              onClick={handleSignOut}
              className="inline-flex shrink-0 items-center gap-1 rounded-full bg-soft-sand px-3 py-1 font-label text-label-md text-on-soft-sand"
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
      </header>

      <main className="flex flex-1 flex-col gap-5 px-4 pb-12 pt-5">{children}</main>
    </div>
  );
}
