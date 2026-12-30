"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { fetchAuthMe } from "@/lib/api";
import { getStoredSession, isAuthConfigured } from "@/lib/auth";

/**
 * Gate for vendor screens.
 *
 * When Supabase Auth is configured in the browser, enforces both an active session
 * and that the caller is a vendor (redirecting riders to /rider/deliveries and admins
 * to /admin so a rider never sees the vendor dashboard).
 */
export function VendorGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [state, setState] = useState<"checking" | "allowed" | "denied">(() =>
    isAuthConfigured() ? "checking" : "allowed",
  );
  const [reason, setReason] = useState<string | null>(null);

  useEffect(() => {
    if (!isAuthConfigured()) return;
    if (!getStoredSession()) {
      setState("denied");
      router.replace("/sign-in");
      return;
    }

    let cancelled = false;
    void fetchAuthMe().then((me) => {
      if (cancelled) return;
      if (!me.ok) {
        if (me.status === 401) {
          setState("denied");
          router.replace("/sign-in");
          return;
        }
        if (me.status === 403) {
          setState("denied");
          router.replace("/register/business");
          return;
        }
        // Network or transient API failure: let the page render its own error state.
        setState("allowed");
        return;
      }
      if (me.me.role === "rider") {
        setState("denied");
        setReason("This account is registered as a rider. Redirecting to Rider Portal...");
        router.replace("/rider/deliveries");
        return;
      }
      if (me.me.role === "admin") {
        setState("denied");
        setReason("This account is a platform admin. Redirecting to Admin Portal...");
        router.replace("/admin");
        return;
      }
      if (!me.me.vendor) {
        setState("denied");
        router.replace("/register/business");
        return;
      }
      setState("allowed");
    });

    return () => {
      cancelled = true;
    };
  }, [router]);

  if (state === "checking") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-warm-ivory p-6">
        <p className="font-body text-body-md text-muted-text" role="status">
          Checking vendor session...
        </p>
      </div>
    );
  }

  if (state === "denied") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-warm-ivory p-6">
        <p className="font-body text-body-md text-terracotta" role="alert">
          {reason ?? "Vendor access required."}{" "}
          <Link href="/sign-in" className="underline">
            Go to sign in
          </Link>
          .
        </p>
      </div>
    );
  }

  return <>{children}</>;
}
