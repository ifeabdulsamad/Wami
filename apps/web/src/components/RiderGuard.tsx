"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { fetchAuthMe } from "@/lib/api";
import { getStoredSession, isAuthConfigured } from "@/lib/auth";

/**
 * Gate for rider screens.
 *
 * When Supabase Auth is configured, verifies the caller is a rider (or has not yet
 * completed rider onboarding), and prevents vendor/admin accounts from hitting broken
 * 403 states inside the rider portal.
 */
export function RiderGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [state, setState] = useState<"checking" | "allowed" | "denied">(() =>
    isAuthConfigured() ? "checking" : "allowed",
  );
  const [reason, setReason] = useState<string | null>(null);

  useEffect(() => {
    if (!isAuthConfigured()) return;
    if (!getStoredSession()) {
      setState("denied");
      router.replace("/sign-in?next=%2Frider%2Fdeliveries");
      return;
    }

    let cancelled = false;
    void fetchAuthMe().then((me) => {
      if (cancelled) return;
      if (!me.ok) {
        if (me.status === 401) {
          setState("denied");
          router.replace("/sign-in?next=%2Frider%2Fdeliveries");
          return;
        }
        // 403 means no Wami profile yet -> let RiderDeliveries render the "Become a rider" onboarding.
        setState("allowed");
        return;
      }
      if (me.me.role === "vendor") {
        setState("denied");
        setReason("You are signed in as a vendor. Redirecting to your vendor dashboard...");
        router.replace("/dashboard");
        return;
      }
      if (me.me.role === "admin") {
        setState("denied");
        setReason("You are signed in as an admin. Redirecting to Admin Portal...");
        router.replace("/admin");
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
          Checking rider session...
        </p>
      </div>
    );
  }

  if (state === "denied") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-warm-ivory p-6">
        <p className="font-body text-body-md text-terracotta" role="alert">
          {reason ?? "Rider sign in required."}{" "}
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
