"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { VendorGuard } from "@/components/VendorGuard";
import { VendorShell } from "@/components/shells/VendorShell";
import { Icon, LANGUAGE_LABELS } from "@/components/ui/BrandPrimitives";
import { createDelivery } from "@/lib/api";

const WIZARD_STEPS = [
  { num: 1, label: "Customer details" },
  { num: 2, label: "Delivery information" },
  { num: 3, label: "How we ask" },
  { num: 4, label: "Review and create" },
] as const;

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "yo", label: "Yorùbá" },
  { code: "pcm", label: "Nigerian Pidgin" },
  { code: "ha", label: "Hausa" },
] as const;

function CreateDeliveryContent() {
  const router = useRouter();
  const [step, setStep] = useState<1 | 2 | 3 | 4>(1);
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [language, setLanguage] = useState<string>("en");
  const [description, setDescription] = useState("");
  const [orderReference, setOrderReference] = useState("");
  const [deliveryNotes, setDeliveryNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canContinueStep1 = fullName.trim().length > 0;
  const canContinueStep2 = description.trim().length > 0;

  async function handleCreate() {
    if (!fullName.trim() || !description.trim()) {
      setError("Customer name and destination description are required.");
      return;
    }
    setSubmitting(true);
    setError(null);
    const result = await createDelivery({
      customer: {
        full_name: fullName.trim(),
        phone_number: phone.trim() || null,
        preferred_language: language,
      },
      address: { original_description: description.trim() },
      order_reference: orderReference.trim() || null,
      delivery_notes: deliveryNotes.trim() || null,
    });
    setSubmitting(false);

    if (!result.ok) {
      setError(result.reason);
      return;
    }
    router.push(`/deliveries/${result.delivery.id}`);
  }

  return (
    <VendorShell
      topLeftSlot={
        <Link
          href="/deliveries"
          className="inline-flex items-center gap-1.5 font-label text-label-lg text-deep-forest hover:text-emerald"
        >
          <Icon name="arrow_back" className="text-title-md" />
          <span>Back to Deliveries</span>
        </Link>
      }
    >
      <section className="flex flex-col gap-1">
        <h1 className="font-display text-display-lg-mobile text-deep-forest lg:text-display-lg">
          Create Delivery
        </h1>
        <p className="font-body text-body-md text-muted-text">
          You don&apos;t need a perfect street address. Wámi will ask the customer where they are.
        </p>
      </section>

      {/* 4-Step Wizard Tabs matching create_delivery_36413f.png */}
      <ol
        aria-label="Create delivery steps"
        className="grid grid-cols-2 gap-3 lg:grid-cols-4"
      >
        {WIZARD_STEPS.map((item) => {
          const active = item.num === step;
          const completed = item.num < step;
          return (
            <li key={item.num}>
              <button
                type="button"
                onClick={() => {
                  if (item.num === 1) setStep(1);
                  if (item.num === 2 && canContinueStep1) setStep(2);
                  if (item.num >= 3 && canContinueStep1 && canContinueStep2) {
                    setStep(item.num as 3 | 4);
                  }
                }}
                className={`flex w-full items-center gap-2.5 rounded-md border-2 border-deep-forest px-3.5 py-2.5 text-left transition-colors ${
                  active
                    ? "bg-nigerian-gold text-on-nigerian-gold wami-btn-shadow"
                    : completed
                      ? "bg-muted-sage text-on-muted-sage"
                      : "bg-surface text-muted-text"
                }`}
              >
                <span
                  className={`inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full font-label text-label-md tabular-nums ${
                    active || completed
                      ? "bg-deep-forest text-on-deep-forest"
                      : "bg-soft-sand text-on-soft-sand"
                  }`}
                >
                  {completed ? <Icon name="check" className="text-label-md" /> : item.num}
                </span>
                <span className="font-label text-label-md">{item.label}</span>
              </button>
            </li>
          );
        })}
      </ol>

      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-12">
        {/* Form Card */}
        <section className="flex flex-col gap-5 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow lg:col-span-8">
          {error ? (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-md border-2 border-deep-forest bg-terracotta-soft p-3.5 text-on-terracotta-soft"
            >
              <Icon name="error" className="shrink-0 text-title-md" />
              <p className="font-body text-body-sm">{error}</p>
            </div>
          ) : null}

          {step === 1 ? (
            <>
              <h2 className="font-headline text-headline-md text-deep-forest">
                Step 1: Customer details
              </h2>

              <div className="flex flex-col gap-4">
                <div className="flex flex-col gap-1.5">
                  <label htmlFor="cust-name" className="font-label text-label-md text-deep-forest">
                    Customer name
                  </label>
                  <input
                    id="cust-name"
                    value={fullName}
                    onChange={(event) => setFullName(event.target.value)}
                    placeholder="e.g. Tolu Adeyemi"
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                  />
                </div>

                <div className="flex flex-col gap-1.5">
                  <label htmlFor="cust-phone" className="font-label text-label-md text-deep-forest">
                    Customer phone number (optional)
                  </label>
                  <input
                    id="cust-phone"
                    type="tel"
                    value={phone}
                    onChange={(event) => setPhone(event.target.value)}
                    placeholder="0803 000 0000"
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md tabular-nums text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                  />
                  <span className="font-body text-body-sm text-muted-text">
                    Shared with the assigned rider so they can call on arrival.
                  </span>
                </div>

                <div className="flex flex-col gap-1.5">
                  <label htmlFor="cust-lang" className="font-label text-label-md text-deep-forest">
                    Preferred customer language
                  </label>
                  <select
                    id="cust-lang"
                    value={language}
                    onChange={(event) => setLanguage(event.target.value)}
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface focus:outline-none focus:ring-2 focus:ring-emerald"
                  >
                    {LANGUAGES.map((item) => (
                      <option key={item.code} value={item.code}>
                        {item.label}
                      </option>
                    ))}
                  </select>
                  <span className="font-body text-body-sm text-muted-text">
                    The customer can switch languages during the verification flow.
                  </span>
                </div>
              </div>

              <div className="flex flex-wrap gap-3 pt-2">
                <button
                  type="button"
                  disabled={!canContinueStep1}
                  onClick={() => setStep(2)}
                  className="rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest disabled:opacity-50"
                >
                  Continue
                </button>
                <Link
                  href="/deliveries"
                  className="rounded border-2 border-deep-forest bg-surface px-5 py-2.5 font-label text-label-lg text-deep-forest wami-btn-shadow-gold hover:bg-soft-sand"
                >
                  Cancel
                </Link>
              </div>
            </>
          ) : null}

          {step === 2 ? (
            <>
              <h2 className="font-headline text-headline-md text-deep-forest">
                Step 2: Delivery information
              </h2>

              <div className="flex flex-col gap-4">
                <div className="flex flex-col gap-1.5">
                  <label htmlFor="cust-desc" className="font-label text-label-md text-deep-forest">
                    Where is it? Exactly as the customer said it
                  </label>
                  <textarea
                    id="cust-desc"
                    rows={3}
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    placeholder="e.g. my house dey behind the filling station for Tanke, yellow gate"
                    className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                  />
                  <span className="font-body text-body-sm text-muted-text">
                    Stored verbatim forever. Wámi never overwrites the customer&apos;s original
                    words.
                  </span>
                </div>

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div className="flex flex-col gap-1.5">
                    <label
                      htmlFor="order-ref"
                      className="font-label text-label-md text-deep-forest"
                    >
                      Order reference (optional)
                    </label>
                    <input
                      id="order-ref"
                      value={orderReference}
                      onChange={(event) => setOrderReference(event.target.value)}
                      placeholder="ORD-8821"
                      className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                    />
                  </div>

                  <div className="flex flex-col gap-1.5">
                    <label
                      htmlFor="delivery-notes"
                      className="font-label text-label-md text-deep-forest"
                    >
                      Delivery notes (optional)
                    </label>
                    <input
                      id="delivery-notes"
                      value={deliveryNotes}
                      onChange={(event) => setDeliveryNotes(event.target.value)}
                      placeholder="Fragile parcel, call at gate"
                      className="w-full rounded-md border-2 border-deep-forest bg-warm-ivory px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald"
                    />
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap gap-3 pt-2">
                <button
                  type="button"
                  disabled={!canContinueStep2}
                  onClick={() => setStep(3)}
                  className="rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest disabled:opacity-50"
                >
                  Continue
                </button>
                <button
                  type="button"
                  onClick={() => setStep(1)}
                  className="rounded border-2 border-deep-forest bg-surface px-5 py-2.5 font-label text-label-lg text-deep-forest wami-btn-shadow-gold hover:bg-soft-sand"
                >
                  Back
                </button>
              </div>
            </>
          ) : null}

          {step === 3 ? (
            <>
              <h2 className="font-headline text-headline-md text-deep-forest">
                Step 3: How we ask the customer
              </h2>

              <div className="flex flex-col gap-3">
                <div className="rounded-lg border-2 border-emerald bg-muted-sage p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-2 font-title text-title-md text-deep-forest">
                      <Icon name="link" className="text-title-md text-emerald" />
                      <span>Web Verification Link (Active)</span>
                    </span>
                    <span className="rounded-full bg-emerald px-2.5 py-0.5 font-label text-label-sm text-on-emerald">
                      Selected
                    </span>
                  </div>
                  <p className="mt-2 font-body text-body-sm text-on-muted-sage">
                    After creating the delivery, generate a private one-time link to send over
                    WhatsApp or SMS. The customer chats with Wámi, shares GPS or picks a map
                    candidate, and explicitly confirms.
                  </p>
                </div>

                <div className="rounded-lg border-2 border-dashed border-outline-variant bg-warm-ivory p-4 opacity-75">
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-2 font-title text-title-md text-muted-text">
                      <Icon name="call" className="text-title-md" />
                      <span>Outbound AI Phone Call</span>
                    </span>
                    <span className="rounded-full bg-soft-sand px-2.5 py-0.5 font-label text-label-sm text-muted-text">
                      Planned
                    </span>
                  </div>
                  <p className="mt-1 font-body text-body-sm text-muted-text">
                    Voice calling is deferred until a telephony provider is approved (ADR-008 D-7).
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setStep(4)}
                  className="rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest"
                >
                  Review &amp; Continue
                </button>
                <button
                  type="button"
                  onClick={() => setStep(2)}
                  className="rounded border-2 border-deep-forest bg-surface px-5 py-2.5 font-label text-label-lg text-deep-forest wami-btn-shadow-gold hover:bg-soft-sand"
                >
                  Back
                </button>
              </div>
            </>
          ) : null}

          {step === 4 ? (
            <>
              <h2 className="font-headline text-headline-md text-deep-forest">
                Step 4: Review and create delivery
              </h2>

              <dl className="grid grid-cols-1 gap-4 rounded-md border-2 border-outline-variant bg-warm-ivory p-4 sm:grid-cols-2">
                <div>
                  <dt className="font-label text-label-sm uppercase text-muted-text">Customer</dt>
                  <dd className="font-title text-title-md text-deep-forest">{fullName}</dd>
                </div>
                <div>
                  <dt className="font-label text-label-sm uppercase text-muted-text">Phone</dt>
                  <dd className="font-body text-body-md tabular-nums text-on-surface">
                    {phone || "Not provided"}
                  </dd>
                </div>
                <div>
                  <dt className="font-label text-label-sm uppercase text-muted-text">Language</dt>
                  <dd className="font-body text-body-md text-on-surface">
                    {LANGUAGE_LABELS[language] ?? language}
                  </dd>
                </div>
                <div>
                  <dt className="font-label text-label-sm uppercase text-muted-text">
                    Order reference
                  </dt>
                  <dd className="font-mono text-mono-sm text-on-surface">
                    {orderReference || "None"}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="font-label text-label-sm uppercase text-muted-text">
                    Original description (unverified)
                  </dt>
                  <dd className="mt-1 rounded border-2 border-dashed border-deep-forest bg-surface p-3 font-body text-body-md text-on-surface">
                    {description}
                  </dd>
                </div>
              </dl>

              <div className="flex flex-wrap gap-3 pt-2">
                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => void handleCreate()}
                  className="inline-flex items-center gap-2 rounded border-2 border-deep-forest bg-emerald px-5 py-2.5 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest disabled:opacity-60"
                >
                  {submitting ? (
                    <Icon name="progress_activity" className="animate-spin text-title-md" />
                  ) : (
                    <Icon name="check" className="text-title-md" />
                  )}
                  <span>{submitting ? "Creating..." : "Create Delivery"}</span>
                </button>
                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => setStep(3)}
                  className="rounded border-2 border-deep-forest bg-surface px-5 py-2.5 font-label text-label-lg text-deep-forest wami-btn-shadow-gold hover:bg-soft-sand"
                >
                  Back
                </button>
              </div>
            </>
          ) : null}
        </section>

        {/* Right Info Card ("What happens next") */}
        <aside className="flex flex-col gap-4 rounded-lg border-2 border-deep-forest bg-muted-sage p-5 wami-card-shadow lg:col-span-4">
          <h2 className="font-headline text-headline-sm text-deep-forest">What happens next</h2>
          <ol className="flex flex-col gap-3.5">
            <li className="flex items-start gap-2.5">
              <span className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-deep-forest font-label text-label-md text-on-deep-forest">
                1
              </span>
              <p className="font-body text-body-md text-on-muted-sage">
                You get a private verification link to share with the customer.
              </p>
            </li>
            <li className="flex items-start gap-2.5">
              <span className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-deep-forest font-label text-label-md text-on-deep-forest">
                2
              </span>
              <p className="font-body text-body-md text-on-muted-sage">
                The customer describes where they are using landmarks they know, or shares GPS.
              </p>
            </li>
            <li className="flex items-start gap-2.5">
              <span className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-deep-forest font-label text-label-md text-on-deep-forest">
                3
              </span>
              <p className="font-body text-body-md text-on-muted-sage">
                You see the status here. The rider gets a confirmed pin only after the customer
                confirms it.
              </p>
            </li>
          </ol>
        </aside>
      </div>
    </VendorShell>
  );
}

export default function NewDeliveryPage() {
  return (
    <VendorGuard>
      <CreateDeliveryContent />
    </VendorGuard>
  );
}
