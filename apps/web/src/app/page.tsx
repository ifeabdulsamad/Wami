import Link from "next/link";

import { HealthCheck } from "@/components/HealthCheck";

const principles = [
  {
    title: "Customer confirmation matters",
    body: "An AI suggestion is never shown as a verified destination. Only an explicit customer confirmation counts.",
  },
  {
    title: "Keep the original words",
    body: "The description a customer typed is stored unchanged and kept next to any structured location data.",
  },
  {
    title: "Ask when uncertain",
    body: "When a description is ambiguous the assistant asks a follow up question instead of inventing a pin.",
  },
];

export default function HomePage() {
  return (
    <main className="mx-auto min-h-screen w-full max-w-5xl px-4 pb-16 pt-0 sm:px-6 lg:px-8">
      <div
        aria-hidden
        className="h-2 w-full bg-[repeating-linear-gradient(90deg,#123C32_0px,#123C32_18px,#D9A441_18px,#D9A441_36px,#C87553_36px,#C87553_54px,#FAF8F2_54px,#FAF8F2_72px)]"
      />

      <header className="pt-10">
        <p className="font-label text-label-md uppercase tracking-[0.2em] text-muted-text">
          Location verification for Nigerian deliveries
        </p>
        <h1 className="mt-2 font-display text-display-lg-mobile text-deep-forest sm:text-display-lg">
          Wámi AI
        </h1>
        <p className="mt-4 max-w-2xl font-body text-body-lg text-muted-text">
          Turns an informal Nigerian location description into a destination the customer has
          confirmed. Built for vendors, riders, and the people who describe home by landmarks.
        </p>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <Link
            href="/deliveries"
            className="inline-block rounded-lg bg-deep-forest px-4 py-2 font-label text-label-md text-warm-ivory"
          >
            Open deliveries
          </Link>
          <Link
            href="/rider/deliveries"
            className="inline-block rounded-lg border-2 border-deep-forest px-4 py-2 font-label text-label-md text-deep-forest"
          >
            Rider deliveries
          </Link>
          <Link
            href="/sign-in"
            className="inline-block rounded-lg border-2 border-deep-forest px-4 py-2 font-label text-label-md text-deep-forest"
          >
            Sign in
          </Link>
          <Link href="/register" className="font-label text-label-md text-deep-forest underline">
            Register a business
          </Link>
        </div>
      </header>

      <div className="mt-10 grid gap-4 sm:grid-cols-3">
        {principles.map((principle) => (
          <article
            key={principle.title}
            className="rounded-lg border-2 border-outline-variant bg-surface p-5 shadow-card-soft"
          >
            <h2 className="font-headline text-headline-sm text-deep-forest">{principle.title}</h2>
            <p className="mt-2 font-body text-body-md text-muted-text">{principle.body}</p>
          </article>
        ))}
      </div>

      <div className="mt-10 grid gap-6 lg:grid-cols-2">
        <HealthCheck />

        <section
          aria-labelledby="scope-heading"
          className="rounded-lg border-2 border-dashed border-deep-forest bg-warm-ivory p-6"
        >
          <h2 id="scope-heading" className="font-headline text-headline-sm text-deep-forest">
            What exists right now
          </h2>
          <ul className="mt-3 space-y-2 font-body text-body-md text-muted-text">
            <li>Monorepo foundation: Next.js web app, FastAPI service, shared API contracts.</li>
            <li>Health endpoint at /api/v1/health, which probes the database before saying ready.</li>
            <li>Vendor delivery creation and a customer verification link, stored in Supabase.</li>
            <li>Customer screen at /verify/[token]: share a position, then confirm the destination.</li>
            <li>
              Vendor sign in with Supabase Auth (email and password). Protected endpoints verify
              the access token with Supabase before doing anything, and the browser never holds a
              service role key.
            </li>
            <li>
              Customer assistant at /verify/[token]: the customer types where the place is, the
              assistant asks follow up questions, and it never confirms anything itself.
            </li>
            <li>
              Rider screen at /rider/deliveries: the confirmed destination drawn separately from
              the customer&apos;s original words, with the delivery status chain the rider owns.
            </li>
          </ul>
          <p className="mt-4 font-body text-body-sm text-muted-text">
            Task status is tracked in state.md. Nothing here claims a feature that has not been
            built and tested.
          </p>
        </section>
      </div>
    </main>
  );
}
