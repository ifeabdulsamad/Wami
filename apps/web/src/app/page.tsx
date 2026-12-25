import Link from "next/link";

import { HealthCheck } from "@/components/HealthCheck";
import {
  AdireFooterBand,
  AdireStripe,
  BrandMark,
  Icon,
  MapPreview,
} from "@/components/ui/BrandPrimitives";

const principles = [
  {
    icon: "verified",
    title: "Customer confirmation matters",
    body: "An AI suggestion is never shown as a verified destination. Only an explicit customer confirmation counts.",
  },
  {
    icon: "format_quote",
    title: "Keep the original words",
    body: "The description a customer typed is stored unchanged and kept next to any structured location data.",
  },
  {
    icon: "help_outline",
    title: "Ask when uncertain",
    body: "When a description is ambiguous the assistant asks a follow-up question instead of inventing a pin.",
  },
];

const steps = [
  {
    num: "1",
    title: "Create a delivery",
    body: "Paste whatever the customer told you — no formal street address required.",
  },
  {
    num: "2",
    title: "Wámi clarifies & searches",
    body: "Customers reply in English, Yorùbá, Nigerian Pidgin, or Hausa using landmarks they know.",
  },
  {
    num: "3",
    title: "Explicit confirmation",
    body: "Your rider gets a confirmed pin separately from the customer's original words.",
  },
];

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col justify-between bg-warm-ivory text-on-background">
      <div>
        <AdireStripe />

        <header className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4 lg:px-8">
          <Link href="/" className="inline-flex items-center">
            <BrandMark />
          </Link>

          <nav aria-label="Primary" className="flex flex-wrap items-center gap-2 sm:gap-3">
            <Link
              href="/rider/deliveries"
              className="hidden rounded border-2 border-deep-forest bg-surface px-3 py-1.5 font-label text-label-md text-deep-forest wami-btn-shadow-gold transition-colors hover:bg-soft-sand sm:inline-flex"
            >
              Rider portal
            </Link>
            <Link
              href="/sign-in"
              className="rounded border-2 border-deep-forest bg-surface px-3 py-1.5 font-label text-label-md text-deep-forest wami-btn-shadow-gold transition-colors hover:bg-soft-sand"
            >
              Sign in
            </Link>
            <Link
              href="/register"
              className="rounded border-2 border-deep-forest bg-emerald px-4 py-1.5 font-label text-label-md text-on-emerald wami-btn-shadow transition-colors hover:bg-deep-forest"
            >
              Get Started
            </Link>
          </nav>
        </header>

        <main className="mx-auto flex w-full max-w-6xl flex-col gap-10 px-4 pb-16 pt-6 lg:px-8">
          {/* Hero */}
          <section className="grid items-center gap-8 lg:grid-cols-12">
            <div className="flex flex-col items-start gap-5 lg:col-span-7">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-nigerian-gold px-3.5 py-1 font-label text-label-sm uppercase tracking-wider text-on-nigerian-gold">
                <Icon name="location_on" className="text-label-md" filled />
                <span>Location verification for Nigerian deliveries</span>
              </span>

              <h1 className="font-display text-display-lg-mobile text-deep-forest sm:text-display-lg">
                Every location has a way. Wámi finds it.
              </h1>

              <p className="max-w-2xl font-body text-body-lg text-muted-text text-pretty">
                Wámi AI helps delivery businesses turn informal landmark descriptions into
                destinations the customer has explicitly confirmed — built for English, Yorùbá,
                Nigerian Pidgin, and Hausa.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <Link
                  href="/dashboard"
                  className="inline-flex items-center gap-2 rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow transition-colors hover:bg-deep-forest"
                >
                  <span>Open Vendor Portal</span>
                  <Icon name="arrow_forward" className="text-title-md" />
                </Link>
                <Link
                  href="/rider/deliveries"
                  className="inline-flex items-center gap-2 rounded border-2 border-deep-forest bg-surface px-5 py-2.5 font-label text-label-lg text-deep-forest wami-btn-shadow-gold transition-colors hover:bg-soft-sand"
                >
                  <Icon name="two_wheeler" className="text-title-md" />
                  <span>Rider Deliveries</span>
                </Link>
              </div>
            </div>

            {/* Illustration card showing unverified vs confirmed split */}
            <div className="flex flex-col gap-3 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow lg:col-span-5">
              <div className="rounded-md border-2 border-dashed border-deep-forest bg-warm-ivory p-3">
                <span className="inline-flex items-center gap-1 rounded-full bg-gold-soft px-2.5 py-0.5 font-label text-label-sm text-on-gold-soft">
                  <Icon name="diamond" className="text-label-sm" />
                  <span>Original description · Not verified</span>
                </span>
                <p className="mt-2 font-body text-body-sm text-on-surface">
                  &ldquo;My house dey behind the filling station for Tanke, near the yellow gate.&rdquo;
                </p>
              </div>

              <div className="flex justify-center text-deep-forest" aria-hidden="true">
                <Icon name="arrow_downward" className="text-headline-sm" />
              </div>

              <div className="rounded-md border-2 border-emerald bg-surface p-3 wami-card-shadow-emerald">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <span className="font-label text-label-sm uppercase tracking-wider text-emerald">
                    Confirmed destination
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full bg-muted-sage px-2.5 py-0.5 font-label text-label-sm text-on-muted-sage">
                    <Icon name="check" className="text-label-sm" />
                    <span>Illustrative example</span>
                  </span>
                </div>
                <MapPreview mode="confirmed" heightClass="h-28" />
              </div>
            </div>
          </section>

          {/* Principles */}
          <section className="grid gap-4 sm:grid-cols-3">
            {principles.map((principle) => (
              <article
                key={principle.title}
                className="flex flex-col gap-2 rounded-lg border-2 border-deep-forest bg-surface p-5 wami-card-shadow-sm"
              >
                <span className="inline-flex h-9 w-9 items-center justify-center rounded bg-muted-sage text-deep-forest">
                  <Icon name={principle.icon} className="text-title-md" />
                </span>
                <h2 className="font-headline text-headline-sm text-deep-forest">
                  {principle.title}
                </h2>
                <p className="font-body text-body-md text-muted-text">{principle.body}</p>
              </article>
            ))}
          </section>

          {/* How it works + API Health */}
          <section id="how-it-works" className="grid gap-6 lg:grid-cols-12">
            <div className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-muted-sage p-6 wami-card-shadow lg:col-span-7">
              <h2 className="font-headline text-headline-md text-deep-forest">How Wámi AI works</h2>
              <ol className="flex flex-col gap-4">
                {steps.map((step) => (
                  <li key={step.num} className="flex items-start gap-3">
                    <span className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-deep-forest font-label text-label-md tabular-nums text-on-deep-forest">
                      {step.num}
                    </span>
                    <div>
                      <p className="font-title text-title-md text-deep-forest">{step.title}</p>
                      <p className="font-body text-body-md text-on-muted-sage">{step.body}</p>
                    </div>
                  </li>
                ))}
              </ol>
            </div>

            <div className="lg:col-span-5">
              <HealthCheck />
            </div>
          </section>
        </main>
      </div>

      <footer className="w-full pb-6">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 lg:px-8">
          <AdireFooterBand />
          <div className="flex flex-wrap items-center justify-between gap-2 text-muted-text">
            <span className="font-label text-label-md text-deep-forest">Wámi AI</span>
            <span className="font-body text-body-sm">
              Every location has a way. Wámi finds it.
            </span>
            <span className="font-body text-body-sm">© 2026 Wámi AI</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
