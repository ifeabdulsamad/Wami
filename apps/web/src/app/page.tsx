"use client";

import { useState } from "react";
import Link from "next/link";

import { HealthCheck } from "@/components/HealthCheck";
import {
  AdireFooterBand,
  AdireStripe,
  BrandMark,
  Icon,
  MapPreview,
} from "@/components/ui/BrandPrimitives";

const HOW_IT_WORKS = [
  {
    num: "1",
    title: "Create the delivery",
    body: "Add the customer's name and phone number. No perfect street address needed.",
    bg: "bg-gold-soft",
  },
  {
    num: "2",
    title: "Customer explains",
    body: "By web link, in their own language, using landmarks they know.",
    bg: "bg-surface",
  },
  {
    num: "3",
    title: "Wámi asks what's missing",
    body: "Short follow-up questions and a shared GPS pin when one is needed.",
    bg: "bg-muted-sage",
  },
  {
    num: "4",
    title: "Customer confirms",
    body: "The rider receives the confirmed pin, landmarks and instructions.",
    bg: "bg-terracotta-soft",
  },
] as const;

const WHY_WAMI = [
  {
    title: "Natural for customers",
    body: "People describe where they are the way they would to a neighbour. No forms, no formal addresses.",
    cardClass: "bg-emerald text-on-emerald",
    bodyClass: "text-on-emerald",
  },
  {
    title: "Honest about certainty",
    body: "Nothing is marked verified until the customer confirms it. AI guesses are always labelled as guesses.",
    cardClass: "bg-nigerian-gold text-on-nigerian-gold",
    bodyClass: "text-deep-forest",
  },
  {
    title: "Clear for riders",
    body: "Pin, landmarks and plain instructions in one place, so fewer repeat calls to the customer.",
    cardClass: "bg-terracotta-soft text-on-terracotta-soft",
    bodyClass: "text-muted-text",
  },
] as const;

export default function HomePage() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <div className="flex min-h-screen flex-col bg-warm-ivory text-on-background">
      {/* Top Navigation Bar */}
      <header className="sticky top-0 z-30 border-b-2 border-deep-forest bg-surface">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 lg:px-8">
          <Link href="/" className="inline-flex items-center">
            <BrandMark />
          </Link>

          <nav aria-label="Primary navigation" className="hidden items-center gap-8 lg:flex">
            <a
              href="#how-it-works"
              className="font-label text-label-lg text-deep-forest transition-colors hover:text-emerald"
            >
              How it works
            </a>
            <a
              href="#why-wami"
              className="font-label text-label-lg text-deep-forest transition-colors hover:text-emerald"
            >
              Why Wámi
            </a>
            <a
              href="#languages"
              className="font-label text-label-lg text-deep-forest transition-colors hover:text-emerald"
            >
              Languages
            </a>
            <Link
              href="/rider/deliveries"
              className="font-label text-label-lg text-deep-forest transition-colors hover:text-emerald"
            >
              Rider portal
            </Link>
            <Link
              href="/sign-in"
              className="font-label text-label-lg text-deep-forest transition-colors hover:text-emerald"
            >
              Sign in
            </Link>
          </nav>

          <div className="flex items-center gap-2">
            <Link
              href="/register"
              className="hidden rounded border-2 border-deep-forest bg-emerald px-4 py-1.5 font-label text-label-md text-on-emerald wami-btn-shadow hover:bg-deep-forest sm:inline-flex"
            >
              Get Started
            </Link>
            <button
              type="button"
              aria-label="Toggle navigation menu"
              aria-expanded={menuOpen}
              onClick={() => setMenuOpen((prev) => !prev)}
              className="inline-flex h-10 w-10 items-center justify-center rounded border-2 border-deep-forest bg-surface text-deep-forest lg:hidden"
            >
              <Icon name={menuOpen ? "close" : "menu"} />
            </button>
          </div>
        </div>

        {menuOpen ? (
          <nav
            aria-label="Mobile navigation"
            className="flex flex-col gap-2 border-t-2 border-deep-forest bg-warm-ivory px-4 py-4 lg:hidden"
          >
            <a
              href="#how-it-works"
              onClick={() => setMenuOpen(false)}
              className="py-1 font-label text-label-lg text-deep-forest"
            >
              How it works
            </a>
            <a
              href="#why-wami"
              onClick={() => setMenuOpen(false)}
              className="py-1 font-label text-label-lg text-deep-forest"
            >
              Why Wámi
            </a>
            <a
              href="#languages"
              onClick={() => setMenuOpen(false)}
              className="py-1 font-label text-label-lg text-deep-forest"
            >
              Languages
            </a>
            <Link href="/rider/deliveries" className="py-1 font-label text-label-lg text-deep-forest">
              Rider portal
            </Link>
            <Link href="/sign-in" className="py-1 font-label text-label-lg text-deep-forest">
              Sign in
            </Link>
          </nav>
        ) : null}
      </header>

      <AdireStripe />

      {/* Deep Forest Hero Section matching LandingPage.html */}
      <section className="relative overflow-hidden bg-deep-forest text-on-deep-forest">
        <div
          aria-hidden="true"
          className="adire-hero-pattern absolute inset-y-0 right-0 hidden w-1/2 opacity-90 lg:block"
        />

        <div className="relative mx-auto grid max-w-7xl grid-cols-1 items-center gap-8 px-4 py-10 lg:grid-cols-12 lg:px-8 lg:py-16">
          {/* Left Copy */}
          <div className="flex flex-col gap-4 lg:col-span-6">
            <span className="inline-flex self-start rounded-full bg-nigerian-gold px-4 py-1 font-label text-label-md text-on-nigerian-gold">
              Built for Nigerian deliveries
            </span>

            <div className="flex flex-col items-start gap-1">
              <h1 className="font-display text-display-lg-mobile leading-tight text-on-deep-forest lg:text-display-lg">
                Every location has a way.
              </h1>
              <div className="inline-block origin-left -rotate-2 rounded-md bg-nigerian-gold px-4 py-1 font-display text-display-lg-mobile leading-tight text-deep-forest lg:text-display-lg">
                Wámi finds it.
              </div>
            </div>

            <p className="max-w-xl font-body text-body-lg text-on-deep-forest/90 text-pretty">
              Wámi AI helps delivery businesses understand difficult addresses through natural
              language, local landmarks and intelligent location verification.
            </p>

            <div className="flex flex-col gap-2.5 pt-2 sm:flex-row">
              <Link
                href="/dashboard"
                className="inline-flex min-h-[44px] items-center justify-center rounded border-2 border-deep-forest bg-nigerian-gold px-6 py-2.5 font-label text-label-lg text-on-nigerian-gold wami-btn-shadow hover:bg-gold-tint"
              >
                Open Vendor Portal
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex min-h-[44px] items-center justify-center rounded border-2 border-deep-forest bg-surface px-6 py-2.5 font-label text-label-lg text-deep-forest wami-btn-shadow hover:bg-soft-sand"
              >
                See How It Works
              </a>
            </div>

            <p id="languages" className="pt-1 font-body text-body-sm text-on-deep-forest/80">
              Designed for English, Yorùbá, Nigerian Pidgin and Hausa. Each language is tested
              before we call it supported.
            </p>
          </div>

          {/* Right Interactive Concept Preview Card */}
          <div className="flex flex-col items-center lg:col-span-6">
            <div className="w-full max-w-sm rounded-xl border-2 border-nigerian-gold bg-warm-ivory p-4 text-charcoal wami-card-shadow">
              <div className="mb-3 flex items-center justify-between gap-2 rounded-md bg-emerald px-3.5 py-2 text-on-emerald">
                <div className="flex items-center gap-2">
                  <span className="inline-flex h-8 w-8 items-center justify-center rounded bg-surface text-deep-forest">
                    <Icon name="location_on" className="text-title-md" filled />
                  </span>
                  <div>
                    <div className="font-label text-label-sm uppercase tracking-wider text-on-emerald">
                      CLARIFICATION · WAMI-001
                    </div>
                    <div className="font-headline text-title-md text-on-emerald">Wámi AI</div>
                  </div>
                </div>
                <Icon name="graphic_eq" className="text-nigerian-gold" />
              </div>

              <div className="flex flex-col gap-2 text-body-sm">
                <div className="max-w-[88%] rounded-md bg-muted-sage p-2.5 text-on-muted-sage">
                  Good afternoon! I&apos;m Wámi. I&apos;m helping your rider find you. Where are you?
                </div>
                <div className="ml-auto max-w-[88%] rounded-md border-2 border-deep-forest bg-surface p-2.5 text-on-surface">
                  I dey Tanke, near the big filling station, opposite pharmacy.
                </div>
                <div className="max-w-[88%] rounded-md bg-muted-sage p-2.5 text-on-muted-sage">
                  Plenty filling stations dey Tanke. Wetin be the name of the one wey dey near you?
                </div>
              </div>

              <div className="mt-3">
                <div className="mb-1 font-label text-label-sm uppercase text-muted-text">
                  WÁMI UNDERSTOOD
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <span className="rounded-full bg-muted-sage px-2.5 py-0.5 font-label text-label-md text-deep-forest">
                    Area: Tanke
                  </span>
                  <span className="rounded-full bg-soft-sand px-2.5 py-0.5 font-label text-label-md text-deep-forest">
                    Landmark: filling station
                  </span>
                  <span className="rounded-full bg-soft-sand px-2.5 py-0.5 font-label text-label-md text-deep-forest">
                    Landmark: pharmacy
                  </span>
                </div>
              </div>

              <div className="mt-2.5">
                <MapPreview
                  mode="candidates"
                  candidates={[
                    { id: "a", label: "A" },
                    { id: "b", label: "B" },
                  ]}
                  heightClass="h-24"
                />
              </div>

              <div className="mt-2.5 flex flex-col gap-1.5">
                <span className="inline-flex self-start rounded-full bg-gold-soft px-2.5 py-0.5 font-label text-label-sm text-on-gold-soft">
                  ◆ 2 possible places · not verified
                </span>
                <div className="rounded-md border-2 border-dashed border-deep-forest bg-surface px-3 py-1.5 text-center font-label text-label-md text-deep-forest">
                  ○ Waiting for customer to confirm
                </div>
              </div>
            </div>
            <p className="mt-2 rounded bg-deep-forest/95 px-2.5 py-0.5 font-body text-body-sm text-on-deep-forest">
              Illustrative preview of the clarification experience
            </p>
          </div>
        </div>
      </section>

      <AdireStripe />

      {/* How It Works */}
      <section id="how-it-works" className="bg-soft-sand py-12">
        <div className="mx-auto max-w-7xl px-4 lg:px-8">
          <h2 className="font-headline text-headline-lg text-deep-forest">How it works</h2>
          <p className="mb-6 mt-1 font-body text-body-md text-muted-text text-balance">
            From a vague description to a destination the rider can trust.
          </p>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
            {HOW_IT_WORKS.map((step) => (
              <article
                key={step.num}
                className={`flex flex-col gap-2 rounded-lg border-2 border-deep-forest p-6 wami-card-shadow-sm ${step.bg}`}
              >
                <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-deep-forest font-label text-label-md text-on-deep-forest">
                  {step.num}
                </span>
                <h3 className="font-title text-title-md text-deep-forest">{step.title}</h3>
                <p className="font-body text-body-sm text-muted-text">{step.body}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Why Delivery Teams Use Wámi + Live Health Check */}
      <section id="why-wami" className="bg-warm-ivory py-12">
        <div className="mx-auto flex max-w-7xl flex-col gap-10 px-4 lg:px-8">
          <div>
            <h2 className="font-headline text-headline-lg text-deep-forest">
              Why delivery teams use Wámi
            </h2>
            <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-3">
              {WHY_WAMI.map((item) => (
                <article
                  key={item.title}
                  className={`flex flex-col gap-1.5 rounded-lg border-2 border-deep-forest p-6 wami-card-shadow-sm ${item.cardClass}`}
                >
                  <h3 className="font-title text-title-md">{item.title}</h3>
                  <p className={`font-body text-body-sm ${item.bodyClass}`}>{item.body}</p>
                </article>
              ))}
            </div>
          </div>

          <HealthCheck />

          {/* Bottom Gold CTA Banner */}
          <div className="flex flex-col items-center gap-2 rounded-xl border-2 border-deep-forest bg-nigerian-gold p-8 text-center wami-card-shadow">
            <h2 className="font-headline text-headline-lg text-deep-forest">
              Stop chasing addresses.
            </h2>
            <p className="font-body text-body-md text-deep-forest/90">
              Create your first delivery and let Wámi do the asking.
            </p>
            <Link
              href="/register"
              className="mt-2 inline-flex min-h-[44px] items-center justify-center rounded border-2 border-deep-forest bg-emerald px-6 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest"
            >
              Get Started
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto bg-warm-ivory">
        <AdireFooterBand />
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 py-5 font-body text-body-sm text-muted-text sm:flex-row lg:px-8">
          <span className="font-headline font-bold text-deep-forest">Wámi AI</span>
          <span>Every location has a way. Wámi finds it.</span>
          <span>© 2026 Wámi AI</span>
        </div>
      </footer>
    </div>
  );
}
