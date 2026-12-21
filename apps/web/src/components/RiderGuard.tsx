"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { getStoredSession, isAuthConfigured } from "@/lib/auth";

/**
 * Gate for rider screens.
 *
 * Same rule as the vendor guard: a stored session is required when Supabase Auth is
 * configured, and the gate steps aside when it is not so the API's development bypass can
 * decide. Who the account actually is (rider or not) is the API's answer, not this gate's:
 * a vendor token gets 403 from /riders/me and the screen shows that.
 */
export function RiderGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [state, setState] = useState<"checking" | "allowed" | "denied">(() =>
    isAuthConfigured() ? "checking" : "allowed",
  );

  useEffect(() => {
    if (!isAuthConfigured()) return;
    if (!getStoredSession()) {
      setState("denied");
      router.replace("/sign-in");
      return;
    }
    setState("allowed");
  }, [router]);

  if (state === "checking") {
    return (
      <p className="font-body text-body-md text-muted-text" role="status">
        Checking session...
      </p>
    );
  }

  if (state === "denied") {
    return (
      <p className="font-body text-body-md text-terracotta" role="alert">
        Sign in required.{" "}
        <Link href="/sign-in" className="underline">
          Go to sign in
        </Link>
        .
      </p>
    );
  }

  return <>{children}</>;
}
