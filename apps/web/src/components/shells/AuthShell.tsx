"use client";

import React from "react";
import Link from "next/link";

import { AdireFooterBand, AdireStripe, BrandMark } from "@/components/ui/BrandPrimitives";

/** Shared layout shell for Authentication and Vendor Registration screens. */
export function AuthShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col justify-between bg-warm-ivory text-on-background">
      <div className="w-full">
        <AdireStripe />
        <header className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4 lg:px-8">
          <Link href="/" className="inline-flex items-center">
            <BrandMark />
          </Link>
          <div className="flex items-center gap-3">
            <Link
              href="/rider/deliveries"
              className="hidden rounded border-2 border-deep-forest bg-surface px-3 py-1.5 font-label text-label-md text-deep-forest wami-btn-shadow-gold transition-colors hover:bg-soft-sand sm:inline-flex"
            >
              Rider portal
            </Link>
          </div>
        </header>
      </div>

      <main className="flex flex-1 flex-col items-center justify-center gap-4 px-4 py-6">
        {children}
      </main>

      <footer className="w-full pb-4">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 lg:px-8">
          <AdireFooterBand />
          <div className="flex flex-wrap items-center justify-between gap-2 text-muted-text">
            <span className="font-label text-label-md text-deep-forest">Wámi AI</span>
            <span className="font-body text-body-sm">Every location has a way. Wámi finds it.</span>
            <span className="font-body text-body-sm">© 2026 Wámi AI</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
