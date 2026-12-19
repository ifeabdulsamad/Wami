"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { getStoredSession, isAuthConfigured } from "@/lib/auth";

/**
 * Gate for vendor screens.
 *
 * When Supabase Auth is configured in the browser, a page without a stored session is sent
 * to /sign-in. When it is not configured at all, the gate steps aside and lets the API's
 * development bypass decide, and the page shows that it is running without a login.
 */
export function VendorGuard({ children }: { children: React.ReactNode }) {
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
