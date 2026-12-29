"use client";

import { useState } from "react";
import Link from "next/link";

import { HealthCheck } from "@/components/HealthCheck";
import {
  AdireFooterBand,
  BrandMark,
  Icon,
} from "@/components/ui/BrandPrimitives";

const HOW_IT_WORKS = [
  {
    num: "1",
    title: "Create the delivery",
    body: "Add the customer's name and phone number. No perfect street address needed.",
    bg: "bg-gold-soft",
    bodyClass: "text-deep-forest/80",
  },
  {
    num: "2",
    title: "Customer explains",
    body: "By web link, in their own language, using landmarks they know.",
    bg: "bg-surface",
    bodyClass: "text-muted-text",
  },
  {
    num: "3",
    title: "Wámi asks what's missing",
    body: "Short follow-up questions and a shared GPS pin when one is needed.",
    bg: "bg-muted-sage",
    bodyClass: "text-deep-forest/80",
  },
  {
    num: "4",
    title: "Customer confirms",
    body: "The rider receives the confirmed pin, landmarks and instructions.",
    bg: "bg-terracotta-soft",
    bodyClass: "text-deep-forest/80",
  },
] as const;

const WHY_WAMI = [
  {
    title: "Natural for customers",
    body: "People describe where they are the way they would to a neighbour. No forms, no formal addresses.",
    cardClass: "bg-emerald text-on-emerald",
    titleClass: "",
    bodyClass: "text-on-emerald",
  },
  {
    title: "Honest about certainty",
    body: "Nothing is marked verified until the customer confirms it. AI guesses are always labelled as guesses.",
    cardClass: "bg-nigerian-gold text-deep-forest",
    titleClass: "",
    bodyClass: "text-deep-forest",
  },
  {
    title: "Clear for riders",
    body: "Pin, landmarks and plain instructions in one place, so fewer repeat calls to the customer.",
    cardClass: "bg-terracotta-soft text-deep-forest",
    titleClass: "text-deep-forest",
    bodyClass: "text-deep-forest/85",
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

      {/* Top Adire-inspired Square Color Stripe */}
      <div className="adire-square-stripe w-full" aria-hidden="true" />

      {/* Deep Forest Hero Section matching LandingPage.html */}
      <section className="relative overflow-hidden bg-deep-forest text-on-deep-forest">
        <div
          aria-hidden="true"
          className="adire-hero-pattern absolute inset-x-0 bottom-0 h-1/2 opacity-45 lg:inset-y-0 lg:left-auto lg:right-0 lg:h-auto lg:w-[56%] lg:opacity-100"
        />

        <div className="relative mx-auto grid max-w-7xl grid-cols-1 items-center gap-6 px-4 py-8 lg:grid-cols-12 lg:gap-8 lg:px-8 lg:py-16">
          {/* Left Copy */}
          <div className="flex flex-col gap-4 lg:col-span-6">
            <span className="inline-flex self-start rounded-full bg-nigerian-gold px-4 py-1 font-label text-label-md font-bold text-deep-forest">
              Built for Nigerian deliveries
            </span>

            <div className="flex flex-col items-start gap-1">
              <h1 className="font-archivo hero-display-title text-warm-ivory">
                Every location has a way.
              </h1>
              <div className="inline-block origin-left -rotate-2 rounded-xl bg-nigerian-gold px-4 py-1 font-archivo hero-display-title text-deep-forest">
                Wámi finds it.
              </div>
            </div>

            <p className="max-w-xl font-body text-body-lg text-muted-sage text-pretty">
              Wámi AI helps delivery businesses understand difficult addresses through natural
              language, local landmarks and intelligent location verification.
            </p>

            <div className="flex flex-col gap-2.5 pt-1 sm:flex-row">
              <Link
                href="/dashboard"
                className="inline-flex min-h-[52px] items-center justify-center rounded-lg border border-deep-forest bg-nigerian-gold px-6 py-2.5 font-label text-label-lg font-bold text-deep-forest wami-btn-shadow-dark hover:bg-gold-tint"
              >
                Open Vendor Portal
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex min-h-[52px] items-center justify-center rounded-lg border border-deep-forest bg-surface px-6 py-2.5 font-label text-label-lg font-bold text-deep-forest wami-btn-shadow-gold-lg hover:bg-soft-sand"
              >
                See How It Works
              </a>
            </div>

            <p id="languages" className="pt-1 font-body text-body-sm text-muted-sage">
              Designed for English, Yorùbá, Nigerian Pidgin and Hausa. Each language is tested
              before we call it supported.
            </p>
          </div>

          {/* Right Interactive Concept Preview Card */}
          <div className="flex flex-col items-center lg:col-span-6">
            <div className="w-full max-w-xs overflow-hidden rounded-3xl border-4 border-deep-forest bg-warm-ivory text-charcoal wami-card-shadow-gold">
              <div className="flex items-center justify-between gap-2 bg-emerald px-4 py-2.5 text-on-emerald">
                <div className="flex items-center gap-2">
                  <span className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-surface text-deep-forest">
                    <Icon name="location_on" className="text-title-md" filled />
                  </span>
                  <div>
                    <div className="font-label text-label-sm uppercase tracking-wider text-on-emerald">
                      CLARIFICATION · WAMI-001
                    </div>
                    <div className="font-headline text-title-md font-extrabold text-on-emerald">
                      Wámi AI
                    </div>
                  </div>
                </div>
                <Icon name="graphic_eq" className="text-nigerian-gold" />
              </div>

              <div className="flex flex-col gap-3 p-3">
                <div className="flex flex-col gap-1.5 text-body-sm">
                  <div className="max-w-[88%] rounded-2xl rounded-bl-sm bg-muted-sage px-3 py-2 text-deep-forest">
                    Good afternoon! I&apos;m Wámi. I&apos;m helping your rider find you. Where are you?
                  </div>
                  <div className="ml-auto max-w-[88%] rounded-2xl rounded-br-sm border-2 border-deep-forest bg-surface px-3 py-2 text-on-surface">
                    I dey Tanke, near the big filling station, opposite pharmacy.
                  </div>
                  <div className="max-w-[88%] rounded-2xl rounded-bl-sm bg-muted-sage px-3 py-2 text-deep-forest">
                    Plenty filling stations dey Tanke. Wetin be the name of the one wey dey near you?
                  </div>
                </div>

                <div>
                  <div className="mb-1 font-label text-label-sm uppercase text-muted-text">
                    WÁMI UNDERSTOOD
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    <span className="rounded-full bg-muted-sage px-2.5 py-0.5 font-label text-label-sm text-deep-forest">
                      Area: Tanke
                    </span>
                    <span className="rounded-full bg-soft-sand px-2.5 py-0.5 font-label text-label-sm text-deep-forest">
                      Landmark: filling station
                    </span>
                    <span className="rounded-full bg-soft-sand px-2.5 py-0.5 font-label text-label-sm text-deep-forest">
                      Landmark: pharmacy
                    </span>
                  </div>
                </div>

                <div
                  className="relative h-24 overflow-hidden rounded-xl border-2 border-deep-forest bg-soft-sand"
                  aria-hidden="true"
                >
                  <svg viewBox="0 0 360 110" className="h-full w-full">
                    <rect width="360" height="110" fill="#EEE8DA" />
                    <rect x="250" y="58" width="90" height="44" rx="8" fill="#DCE9DF" />
                    <path d="M0 80 360 52" stroke="#FFFFFF" strokeWidth="9" fill="none" />
                    <path d="M120 0 150 110" stroke="#FFFFFF" strokeWidth="9" fill="none" />
                    <path d="M250 0 232 110" stroke="#FFFFFF" strokeWidth="6" fill="none" />
                    <path d="M0 24 360 16" stroke="#FFFFFF" strokeWidth="5" fill="none" />
                    <g transform="translate(148 56)">
                      <path
                        d="M0-14a10 10 0 0 1 10 10c0 8-10 17-10 17S-10 4-10-4a10 10 0 0 1 10-10z"
                        fill="#C87553"
                        stroke="#123C32"
                        strokeWidth="2"
                      />
                      <text
                        x="0"
                        y="-1"
                        textAnchor="middle"
                        fontSize="11"
                        fontWeight="800"
                        fill="#FFFFFF"
                      >
                        A
                      </text>
                    </g>
                    <g transform="translate(262 44)">
                      <path
                        d="M0-14a10 10 0 0 1 10 10c0 8-10 17-10 17S-10 4-10-4a10 10 0 0 1 10-10z"
                        fill="#C87553"
                        stroke="#123C32"
                        strokeWidth="2"
                      />
                      <text
                        x="0"
                        y="-1"
                        textAnchor="middle"
                        fontSize="11"
                        fontWeight="800"
                        fill="#FFFFFF"
                      >
                        B
                      </text>
                    </g>
                  </svg>
                </div>

                <div className="flex flex-col gap-1.5">
                  <span className="inline-flex self-start rounded-full bg-gold-soft px-2.5 py-0.5 font-label text-label-sm text-on-gold-soft">
                    ◆ 2 possible places · not verified
                  </span>
                  <div className="rounded-xl border-2 border-dashed border-deep-forest bg-surface px-3 py-2 text-center font-label text-label-md text-deep-forest">
                    ○ Waiting for customer to confirm
                  </div>
                </div>
              </div>
            </div>
            <p className="mt-2 rounded bg-deep-forest/95 px-2.5 py-0.5 font-body text-body-sm text-on-deep-forest">
              Illustrative preview of the clarification experience
            </p>
          </div>
        </div>
      </section>

      {/* Bottom Hero Adire Square Stripe */}
      <div className="adire-square-stripe w-full" aria-hidden="true" />

      {/* How It Works */}
      <section id="how-it-works" className="bg-soft-sand py-12">
        <div className="mx-auto max-w-7xl px-4 lg:px-8">
          <h2 className="font-archivo section-display-title text-deep-forest">
            How it works
          </h2>
          <p className="mb-6 mt-1 font-body text-body-md text-muted-text text-balance">
            From a vague description to a destination the rider can trust.
          </p>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
            {HOW_IT_WORKS.map((step) => (
              <article
                key={step.num}
                className={`flex flex-col gap-2 rounded-2xl border-2 border-deep-forest p-6 wami-card-shadow-landing ${step.bg}`}
              >
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-deep-forest font-archivo text-title-md text-on-deep-forest">
                  {step.num}
                </span>
                <h3 className="font-archivo text-title-md text-deep-forest">
                  {step.title}
                </h3>
                <p className={`font-body text-body-sm ${step.bodyClass}`}>{step.body}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Why Delivery Teams Use Wámi + Live Health Check */}
      <section id="why-wami" className="bg-warm-ivory py-10 lg:py-12">
        <div className="mx-auto flex max-w-7xl flex-col gap-8 px-4 lg:gap-10 lg:px-8">
          <div>
            <h2 className="font-archivo section-display-title text-deep-forest">
              Why delivery teams use Wámi
            </h2>
            <div className="mt-5 grid grid-cols-1 gap-3 md:grid-cols-3 lg:mt-6 lg:gap-4">
              {WHY_WAMI.map((item) => (
                <article
                  key={item.title}
                  className={`flex flex-col gap-1.5 rounded-2xl border-2 border-deep-forest p-4 wami-card-shadow-landing lg:p-6 ${item.cardClass}`}
                >
                  <h3 className={`font-archivo text-title-md ${item.titleClass}`}>{item.title}</h3>
                  <p className={`font-body text-body-sm ${item.bodyClass}`}>{item.body}</p>
                </article>
              ))}
            </div>
          </div>

          <HealthCheck />

          {/* Bottom Gold CTA Banner */}
          <div className="flex flex-col items-center gap-2 rounded-2xl border-2 border-deep-forest bg-nigerian-gold p-6 text-center wami-card-shadow-lg lg:p-8">
            <h2 className="font-archivo section-display-title text-deep-forest">
              Stop chasing addresses.
            </h2>
            <p className="font-body text-body-md font-semibold text-deep-forest">
              Create your first delivery and let Wámi do the asking.
            </p>
            <Link
              href="/register"
              className="mt-2 inline-flex min-h-[52px] w-full items-center justify-center rounded-lg border border-deep-forest bg-emerald px-6 py-2.5 font-label text-label-lg font-bold text-on-emerald wami-btn-shadow-lg hover:bg-deep-forest sm:w-auto"
            >
              Get Started
            </Link>
          </div>
        </div>
      </section>

      {/* 4-Column Footer */}
      <footer className="mt-auto border-t-2 border-deep-forest bg-soft-sand">
        <AdireFooterBand />

        <div className="mx-auto grid max-w-7xl grid-cols-2 gap-6 px-4 py-8 lg:grid-cols-4 lg:gap-8 lg:px-8 lg:py-10">
          {/* Brand Column */}
          <div className="col-span-2 flex flex-col gap-1.5 pb-1 lg:col-span-1 lg:pb-0">
            <Link href="/" className="inline-flex items-center">
              <BrandMark size="sm" />
            </Link>
            <p className="mt-1.5 font-body text-body-sm text-muted-text">
              Every location has a way. Wámi finds it.
            </p>
            <p className="mt-1 font-label text-label-sm text-deep-forest">
              English · Yorùbá · Nigerian Pidgin · Hausa
            </p>
          </div>

          {/* Navigation */}
          <div className="flex flex-col gap-1.5">
            <h3 className="mb-1 font-headline text-title-md font-bold text-deep-forest">
              Navigation
            </h3>
            <Link href="/" className="font-body text-body-sm text-muted-text hover:text-deep-forest">
              Home
            </Link>
            <a
              href="#how-it-works"
              className="font-body text-body-sm text-muted-text hover:text-deep-forest"
            >
              How it works
            </a>
            <a
              href="#why-wami"
              className="font-body text-body-sm text-muted-text hover:text-deep-forest"
            >
              Why Wámi
            </a>
            <a
              href="#languages"
              className="font-body text-body-sm text-muted-text hover:text-deep-forest"
            >
              Supported Languages
            </a>
          </div>

          {/* Platform */}
          <div className="flex flex-col gap-1.5">
            <h3 className="mb-1 font-headline text-title-md font-bold text-deep-forest">
              Platform
            </h3>
            <Link
              href="/sign-in"
              className="font-body text-body-sm text-muted-text hover:text-deep-forest"
            >
              Vendor Sign In
            </Link>
            <Link
              href="/register"
              className="font-body text-body-sm text-muted-text hover:text-deep-forest"
            >
              Create Vendor Account
            </Link>
            <Link
              href="/dashboard"
              className="font-body text-body-sm text-muted-text hover:text-deep-forest"
            >
              Vendor Dashboard
            </Link>
            <Link
              href="/rider/deliveries"
              className="font-body text-body-sm text-muted-text hover:text-deep-forest"
            >
              Rider View
            </Link>
          </div>

          {/* Legal & Trust */}
          <div className="col-span-2 flex flex-col gap-1.5 lg:col-span-1">
            <h3 className="mb-1 font-headline text-title-md font-bold text-deep-forest">
              Legal &amp; Trust
            </h3>
            <div className="grid grid-cols-2 gap-1.5 lg:grid-cols-1">
              <a
                href="#why-wami"
                className="font-body text-body-sm text-muted-text hover:text-deep-forest"
              >
                Privacy Policy
              </a>
              <a
                href="#why-wami"
                className="font-body text-body-sm text-muted-text hover:text-deep-forest"
              >
                Terms of Service
              </a>
              <a
                href="#how-it-works"
                className="font-body text-body-sm text-muted-text hover:text-deep-forest"
              >
                Location &amp; Voice Consent
              </a>
              <a
                href="#health-heading"
                className="font-body text-body-sm text-muted-text hover:text-deep-forest"
              >
                System Status
              </a>
            </div>
          </div>
        </div>

        <div className="border-t border-outline-variant">
          <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 py-4 font-body text-body-sm text-muted-text sm:flex-row lg:px-8">
            <span>© 2026 Wámi AI. All rights reserved.</span>
            <span>Built for Nigerian deliveries.</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
