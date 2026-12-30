"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { AuthShell } from "@/components/shells/AuthShell";
import { Icon } from "@/components/ui/BrandPrimitives";
import { registerRider } from "@/lib/api";
import { getStoredSession, isAuthConfigured } from "@/lib/auth";

const VEHICLE_TYPES = ["Motorcycle", "Bicycle", "Car", "Van", "Tricycle (Keke)"] as const;

export default function RegisterRiderPage() {
  const router = useRouter();
  const configured = isAuthConfigured();
  const [checking, setChecking] = useState(configured);
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [vehicleType, setVehicleType] = useState<string>("Motorcycle");
  const [vehicleRegistration, setVehicleRegistration] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!configured) return;
    const session = getStoredSession();
    if (!session) {
      router.replace("/sign-in?next=%2Fregister%2Frider");
      return;
    }
    const metaName = session.user.user_metadata?.full_name;
    if (metaName && !fullName) {
      setFullName(metaName);
    }
    setChecking(false);
  }, [configured, fullName, router]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!phone.trim()) {
      setError("Enter your phone number so vendors and dispatchers can reach you.");
      return;
    }

    setSubmitting(true);
    setError(null);
    const session = getStoredSession();
    const result = await registerRider({
      full_name: fullName.trim() || session?.user.user_metadata?.full_name || null,
      phone_number: phone.trim(),
      vehicle_type: vehicleType.trim() || null,
      vehicle_registration: vehicleRegistration.trim() || null,
    });
    setSubmitting(false);

    if (result.ok || result.status === 409) {
      router.push("/rider/deliveries");
      return;
    }
    setError(result.reason);
  }

  return (
    <AuthShell>
      <section
        aria-labelledby="rider-reg-heading"
        className="flex w-full max-w-lg flex-col gap-5 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow sm:p-8"
      >
        <div className="flex flex-col gap-2">
          <span className="inline-flex self-start rounded-full bg-nigerian-gold px-3.5 py-1 font-label text-label-sm uppercase tracking-wider text-on-nigerian-gold">
            Step 2 of 2 · Rider Details
          </span>
          <h1
            id="rider-reg-heading"
            className="font-headline text-headline-md text-deep-forest sm:text-headline-lg"
          >
            Your rider profile
          </h1>
          <p className="font-body text-body-md text-muted-text text-pretty">
            Complete your vehicle and contact details so vendors can assign deliveries to you.
          </p>
        </div>

        {!configured ? (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-md border-2 border-dashed border-terracotta bg-terracotta-soft p-4 text-on-terracotta-soft"
          >
            <Icon name="warning" className="shrink-0 text-title-md" />
            <p className="font-body text-body-sm">
              Set <code>NEXT_PUBLIC_SUPABASE_URL</code> and{" "}
              <code>NEXT_PUBLIC_SUPABASE_ANON_KEY</code> in <code>apps/web/.env.local</code>, then
              restart the web server.
            </p>
          </div>
        ) : checking ? (
          <p className="font-body text-body-md text-muted-text" role="status">
            Checking session...
          </p>
        ) : (
          <>
            {error ? (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded-md border-2 border-deep-forest bg-terracotta-soft p-3.5 text-on-terracotta-soft"
              >
                <Icon name="error" className="shrink-0 text-title-md" />
                <p className="font-body text-body-sm">{error}</p>
              </div>
            ) : null}

            <form onSubmit={handleSubmit} className="flex flex-col gap-4" noValidate>
              <div className="flex flex-col gap-1.5">
                <label htmlFor="rider-name" className="font-label text-label-md text-deep-forest">
                  Full name
                </label>
                <input
                  id="rider-name"
                  autoComplete="name"
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  placeholder="Musa Ibrahim"
                  className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label htmlFor="rider-phone" className="font-label text-label-md text-deep-forest">
                  Phone number
                </label>
                <input
                  id="rider-phone"
                  type="tel"
                  autoComplete="tel"
                  value={phone}
                  onChange={(event) => setPhone(event.target.value)}
                  placeholder="+234 803 000 0000"
                  className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                />
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="flex flex-col gap-1.5">
                  <label
                    htmlFor="vehicle-type"
                    className="font-label text-label-md text-deep-forest"
                  >
                    Vehicle type
                  </label>
                  <select
                    id="vehicle-type"
                    value={vehicleType}
                    onChange={(event) => setVehicleType(event.target.value)}
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-3.5 py-2.5 font-body text-body-md text-on-surface focus:outline-none focus:ring-2 focus:ring-emerald"
                  >
                    {VEHICLE_TYPES.map((type) => (
                      <option key={type} value={type}>
                        {type}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="flex flex-col gap-1.5">
                  <label
                    htmlFor="vehicle-reg"
                    className="font-label text-label-md text-deep-forest"
                  >
                    Plate number (optional)
                  </label>
                  <input
                    id="vehicle-reg"
                    value={vehicleRegistration}
                    onChange={(event) => setVehicleRegistration(event.target.value)}
                    placeholder="KWL 123 AB"
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting || !phone.trim()}
                className="inline-flex w-full items-center justify-center gap-2 rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow transition-colors hover:bg-deep-forest disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? (
                  <Icon name="progress_activity" className="animate-spin text-title-md" />
                ) : null}
                <span>{submitting ? "Registering..." : "Open Rider Portal"}</span>
              </button>
            </form>

            <div className="border-t border-outline-variant pt-4 text-center font-body text-body-sm text-muted-text">
              Registering a delivery business instead?{" "}
              <Link
                href="/register/business"
                className="font-label text-label-md text-deep-forest underline hover:text-emerald"
              >
                Vendor onboarding
              </Link>
            </div>
          </>
        )}
      </section>
    </AuthShell>
  );
}
