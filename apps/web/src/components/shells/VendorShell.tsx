"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import {
  AdireSidebarMotif,
  AdireStripe,
  BrandMark,
  Icon,
} from "@/components/ui/BrandPrimitives";
import { NotificationBell } from "@/components/ui/NotificationBell";
import { fetchAuthMe, type AuthMe } from "@/lib/api";
import { isAuthConfigured, signOut } from "@/lib/auth";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: "grid_view" },
  { href: "/deliveries", label: "Deliveries", icon: "local_shipping" },
  { href: "/riders", label: "Riders", icon: "two_wheeler" },
  { href: "/verification-history", label: "Verification History", icon: "history" },
  { href: "/settings", label: "Settings", icon: "settings" },
] as const;

/**
 * Shared responsive vendor shell matching Docs/Design/vendor_deliveries_list/code.html:
 * - Persistent 240px (lg:w-60) Deep Forest left rail with the exact 4 approved nav items
 *   (omitting Customers per responsive-specs.md section 4.1)
 * - Collapsible mobile drawer below lg:
 * - Top Adire stripe + compact utility header with real account info & sign-out
 */
export function VendorShell({
  children,
  topLeftSlot,
}: {
  children: React.ReactNode;
  topLeftSlot?: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [menuOpen, setMenuOpen] = useState(false);
  const [identity, setIdentity] = useState<AuthMe | null>(null);
  const authConfigured = isAuthConfigured();

  useEffect(() => {
    void fetchAuthMe().then((result) => {
      if (result.ok) setIdentity(result.me);
    });
  }, []);

  async function handleSignOut() {
    await signOut();
    router.replace("/sign-in");
  }

  const initials = (identity?.vendor?.business_name || identity?.full_name || "V")
    .trim()
    .charAt(0)
    .toUpperCase();

  return (
    <div className="flex min-h-screen flex-col bg-warm-ivory text-on-background lg:flex-row">
      {/* Mobile top bar */}
      <div className="flex items-center justify-between border-b-2 border-deep-forest bg-deep-forest px-4 py-2.5 text-on-deep-forest lg:hidden">
        <Link href="/dashboard" onClick={() => setMenuOpen(false)}>
          <BrandMark inverted size="sm" />
        </Link>
        <button
          type="button"
          aria-label="Toggle navigation menu"
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen((open) => !open)}
          className="inline-flex h-10 w-10 items-center justify-center rounded border border-on-deep-forest text-on-deep-forest"
        >
          <Icon name={menuOpen ? "close" : "menu"} />
        </button>
      </div>

      {/* Left Navigation Sidebar */}
      <aside
        className={`${
          menuOpen ? "flex flex-col" : "hidden"
        } w-full shrink-0 bg-deep-forest text-on-deep-forest lg:flex lg:min-h-screen lg:w-60 lg:flex-col lg:justify-between`}
      >
        <div className="flex flex-col gap-6 p-5 lg:p-6">
          <Link href="/dashboard" className="hidden items-center lg:flex">
            <BrandMark inverted />
          </Link>

          <nav aria-label="Vendor navigation" className="flex flex-col gap-1.5">
            {NAV_ITEMS.map((item) => {
              const active =
                pathname === item.href ||
                (item.href === "/deliveries" && pathname?.startsWith("/deliveries"));
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  onClick={() => setMenuOpen(false)}
                  className={`flex items-center gap-2.5 rounded px-4 py-2.5 font-label text-label-lg transition-colors duration-state-change ${
                    active
                      ? "bg-nigerian-gold text-on-nigerian-gold"
                      : "text-on-deep-forest hover:bg-emerald"
                  }`}
                >
                  <Icon name={item.icon} className="text-title-md" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          <div className="border-t border-emerald/40 pt-4 lg:hidden">
            {identity ? (
              <p className="mb-2 font-body text-body-sm text-muted-sage">
                {identity.vendor?.business_name || identity.full_name}
              </p>
            ) : null}
            <button
              type="button"
              onClick={handleSignOut}
              className="inline-flex items-center gap-2 rounded border border-on-deep-forest/60 px-3 py-1.5 font-label text-label-md text-on-deep-forest"
            >
              <Icon name="logout" className="text-title-md" />
              <span>Sign out</span>
            </button>
          </div>
        </div>

        <div className="hidden lg:block">
          <AdireSidebarMotif />
        </div>
      </aside>

      {/* Main workspace */}
      <div className="flex min-w-0 flex-1 flex-col">
        <div className="px-4 pt-4 lg:px-8">
          <AdireStripe rounded />
        </div>

        <header className="flex flex-wrap items-center justify-between gap-3 px-4 pb-2 pt-4 lg:px-8">
          <div className="min-w-0">{topLeftSlot}</div>

          <div className="flex items-center gap-2 sm:gap-3">
            {!authConfigured ? (
              <span className="inline-flex items-center rounded-full bg-gold-soft px-3 py-1 font-label text-label-md text-on-gold-soft">
                Dev bypass
              </span>
            ) : null}
            {identity ? (
              <span className="hidden font-body text-body-sm text-muted-text sm:inline">
                {identity.vendor?.business_name || identity.full_name}
              </span>
            ) : null}
            {authConfigured && identity ? (
              <button
                type="button"
                onClick={handleSignOut}
                className="hidden items-center gap-1 rounded border-2 border-deep-forest bg-surface px-3 py-1.5 font-label text-label-md text-deep-forest wami-btn-shadow-gold transition-colors hover:bg-soft-sand lg:inline-flex"
              >
                <Icon name="logout" className="text-label-lg" />
                <span>Sign out</span>
              </button>
            ) : null}
            <NotificationBell />
            <span
              title={identity?.vendor?.business_name || identity?.full_name || "Vendor"}
              className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded border-2 border-deep-forest bg-muted-sage font-label text-label-md text-on-muted-sage"
            >
              {initials}
            </span>
          </div>
        </header>

        <main className="flex w-full max-w-7xl flex-1 flex-col gap-6 px-4 pb-12 pt-2 lg:px-8">
          {children}
        </main>
      </div>
    </div>
  );
}
