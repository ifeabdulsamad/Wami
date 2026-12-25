"use client";

import { useCallback, useEffect, useState } from "react";

import { ConversationPanel } from "@/components/ConversationPanel";
import { CustomerShell } from "@/components/shells/CustomerShell";
import { Icon, MapPreview } from "@/components/ui/BrandPrimitives";
import {
  confirmCandidate,
  fetchVerificationSession,
  searchCandidates,
  submitGps,
  type Candidate,
  type PublicSession,
} from "@/lib/api";

type LoadState =
  | { kind: "loading" }
  | { kind: "error"; reason: string }
  | { kind: "ready"; session: PublicSession };

const LANGUAGE_OPTIONS = [
  { code: "en", label: "English" },
  { code: "yo", label: "Yorùbá" },
  { code: "pcm", label: "Nigerian Pidgin" },
  { code: "ha", label: "Hausa" },
] as const;

const PIN_LETTERS = ["A", "B", "C", "D", "E", "F"];

function candidateTitle(candidate: Candidate): string {
  if (candidate.formatted_address) return candidate.formatted_address;
  if (candidate.area_name) return candidate.area_name;
  if (candidate.latitude !== null && candidate.longitude !== null) {
    return `${candidate.latitude.toFixed(5)}, ${candidate.longitude.toFixed(5)}`;
  }
  return "Unnamed location";
}

function candidateMeta(candidate: Candidate): string {
  const parts: string[] = [];
  if (candidate.area_name) parts.push(`Area: ${candidate.area_name}`);
  parts.push(
    candidate.source_type === "customer_gps"
      ? "Your own GPS position"
      : `Source: ${candidate.provider}`,
  );
  return parts.join(" · ");
}

/**
 * 4-step Customer Verification flow matching the approved Stitch designs:
 * Step 1: customer_verification_introduction/code.html
 * Step 2: customer_conversation_a5e3db.png
 * Step 3: location_confirmation_d708ef.png
 * Step 4: verification_success/code.html
 */
export function VerifyFlow({ token }: { token: string }) {
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [chosenLanguage, setChosenLanguage] = useState<string>("en");
  const [selected, setSelected] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    const result = await fetchVerificationSession(token);
    if (result.ok) {
      setState({ kind: "ready", session: result.session });
      setChosenLanguage((prev) => prev || result.session.language || "en");
      if (result.session.candidates.length > 0 && !result.session.confirmed) {
        setStep((prev) => (prev === 1 ? 3 : prev));
      }
    } else {
      setState({ kind: "error", reason: result.reason });
    }
  }, [token]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSearch = useCallback(async () => {
    setBusy(true);
    setNotice(null);
    const result = await searchCandidates(token);
    setBusy(false);
    if (result.ok) {
      await load();
      setNotice(result.message);
      if (result.candidatesFound > 0) setStep(3);
    } else {
      setNotice(result.reason);
    }
  }, [load, token]);

  const handleShareGps = useCallback(() => {
    if (!("geolocation" in navigator)) {
      setNotice("This browser cannot share a location. Nothing was sent.");
      return;
    }
    setBusy(true);
    setNotice(null);
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const result = await submitGps(token, {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy,
        });
        setBusy(false);
        if (result.ok) {
          setNotice("Position saved as a candidate. Review and confirm it below.");
          await load();
          setStep(3);
        } else {
          setNotice(result.reason);
        }
      },
      (error) => {
        setBusy(false);
        setNotice(`Location was not shared: ${error.message}. Nothing was sent.`);
      },
      { enableHighAccuracy: true, timeout: 10000 },
    );
  }, [load, token]);

  const handleConfirm = useCallback(async () => {
    if (!selected) return;
    setBusy(true);
    setNotice(null);
    const result = await confirmCandidate(token, selected);
    setBusy(false);
    if (result.ok) {
      await load();
    } else {
      setNotice(result.reason);
    }
  }, [load, selected, token]);

  if (state.kind === "loading") {
    return (
      <CustomerShell step={1}>
        <div className="flex flex-col gap-3 pt-4">
          <div className="h-8 w-36 animate-pulse rounded-full bg-soft-sand" />
          <div className="h-16 animate-pulse rounded-lg bg-soft-sand" />
          <div className="h-40 animate-pulse rounded-lg bg-soft-sand" />
        </div>
      </CustomerShell>
    );
  }

  if (state.kind === "error") {
    return (
      <CustomerShell step={1}>
        <section
          role="alert"
          className="flex flex-col gap-3 rounded-lg border-2 border-deep-forest bg-surface p-6 wami-card-shadow"
        >
          <span className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-terracotta-soft text-on-terracotta-soft">
            <Icon name="link_off" className="text-headline-sm" />
          </span>
          <h1 className="font-headline text-headline-md text-deep-forest">Link not usable</h1>
          <p className="font-body text-body-md text-muted-text">{state.reason}</p>
        </section>
      </CustomerShell>
    );
  }

  const { session } = state;

  /* ---------------------------------------------------------------------- */
  /* STEP 4: Verification Success (verification_success/code.html)          */
  /* ---------------------------------------------------------------------- */
  if (session.confirmed) {
    const selectedCandidate =
      session.candidates.find((c) => c.selected_by_customer) ?? null;

    return (
      <CustomerShell step={4} reference={session.reference}>
        <section className="flex flex-col items-start gap-2.5">
          <div className="flex items-center gap-3">
            <div className="inline-flex h-12 w-12 shrink-0 items-center justify-center rounded-full border-2 border-emerald bg-muted-sage text-on-muted-sage">
              <Icon name="where_to_vote" className="text-headline-md" filled />
            </div>
            <span
              role="status"
              className="inline-flex items-center gap-1.5 rounded-full bg-muted-sage px-3.5 py-1.5 font-label text-label-md text-on-muted-sage"
            >
              <Icon name="check" className="text-label-lg" />
              <span>Confirmed by customer</span>
            </span>
          </div>

          <h1 className="font-display text-display-lg-mobile text-deep-forest text-balance">
            Your delivery location is confirmed
          </h1>
          <p className="font-body text-body-md text-muted-text">
            We&apos;ve shared your verified destination with the delivery team for{" "}
            <strong className="tabular-nums text-deep-forest">{session.reference}</strong>.
          </p>
        </section>

        <article className="flex flex-col gap-4 rounded-lg border-2 border-emerald bg-surface p-4 wami-card-shadow-emerald">
          <header className="flex items-center justify-between gap-2">
            <span className="font-label text-label-sm uppercase tracking-wider text-emerald">
              Confirmed destination
            </span>
            <span className="font-mono text-mono-sm tabular-nums text-muted-text">
              {session.reference}
            </span>
          </header>

          <MapPreview
            mode="confirmed"
            latitude={session.confirmed_latitude}
            longitude={session.confirmed_longitude}
            heightClass="h-40"
          />

          <div className="flex flex-col gap-1">
            <h2 className="font-headline text-headline-sm text-deep-forest">
              {selectedCandidate ? candidateTitle(selectedCandidate) : "Confirmed pin"}
            </h2>
            {selectedCandidate?.area_name ? (
              <p className="font-body text-body-sm text-muted-text">
                Area: {selectedCandidate.area_name}
              </p>
            ) : null}
          </div>
        </article>

        <section className="flex flex-col gap-3 rounded-lg border-2 border-deep-forest bg-muted-sage p-4 wami-card-shadow-sm">
          <h2 className="font-headline text-headline-sm text-deep-forest">What happens next</h2>
          <ol className="flex flex-col gap-3">
            {[
              "Your rider receives the confirmed pin and landmark notes.",
              "They navigate straight to your area with fewer direction calls.",
              "You'll only hear from the rider when your order is nearby.",
            ].map((text, index) => (
              <li key={text} className="flex items-start gap-2.5">
                <span className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-deep-forest font-label text-label-md tabular-nums text-on-deep-forest">
                  {index + 1}
                </span>
                <p className="font-body text-body-md text-on-muted-sage">{text}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="rounded-lg border-2 border-deep-forest bg-surface p-4">
          <p className="font-title text-title-md text-deep-forest">Notice a mistake?</p>
          <p className="mt-1 font-body text-body-sm text-muted-text">
            If this pin looks wrong, contact {session.vendor_name || "your vendor"} before
            dispatch.
          </p>
        </section>
      </CustomerShell>
    );
  }

  /* ---------------------------------------------------------------------- */
  /* STEP 1: Customer Verification Intro                                    */
  /* ---------------------------------------------------------------------- */
  if (step === 1) {
    return (
      <CustomerShell step={1} reference={session.reference}>
        <section className="flex flex-col gap-3">
          <span className="inline-flex self-start rounded-full bg-muted-sage px-3.5 py-1 font-label text-label-md text-on-muted-sage">
            Hello{session.customer_first_name ? `, ${session.customer_first_name}` : ""}!
          </span>

          <h1 className="font-display text-display-lg-mobile text-deep-forest text-balance">
            Let&apos;s confirm where your delivery should go
          </h1>

          <p className="font-body text-body-md text-muted-text text-pretty">
            We&apos;re helping {session.vendor_name || "your vendor"} and your rider find your
            exact spot easily. Explain where you are in your own words — no formal street address
            needed.
          </p>

          <div className="flex items-center justify-between gap-2 rounded-md border-2 border-deep-forest bg-surface px-3.5 py-2.5">
            <span className="inline-flex items-center gap-2 font-label text-label-md tabular-nums text-deep-forest">
              <Icon name="local_shipping" className="text-title-md" />
              <span>Delivery {session.reference}</span>
            </span>
            <span className="rounded-full bg-gold-soft px-2.5 py-0.5 font-label text-label-sm text-on-gold-soft">
              Awaiting confirmation
            </span>
          </div>
        </section>

        {/* Language Grid */}
        <section className="flex flex-col gap-2.5">
          <div className="flex items-center gap-1.5">
            <Icon name="translate" className="text-title-md text-deep-forest" />
            <h2 className="font-title text-title-md text-deep-forest">
              Choose your preferred language
            </h2>
          </div>

          <div className="grid grid-cols-2 gap-2.5" role="group" aria-label="Preferred language">
            {LANGUAGE_OPTIONS.map((lang) => {
              const active = chosenLanguage === lang.code;
              return (
                <button
                  key={lang.code}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setChosenLanguage(lang.code)}
                  className={`flex items-center justify-between gap-1 rounded-md border-2 border-deep-forest px-3.5 py-2.5 text-left transition-colors ${
                    active
                      ? "bg-nigerian-gold text-on-nigerian-gold wami-btn-shadow"
                      : "bg-surface text-deep-forest hover:bg-soft-sand"
                  }`}
                >
                  <span className="font-label text-label-lg">{lang.label}</span>
                  {active ? <Icon name="check_circle" className="text-title-md" /> : null}
                </button>
              );
            })}
          </div>
        </section>

        {/* How this works */}
        <section className="flex flex-col gap-3 rounded-lg border-2 border-deep-forest bg-muted-sage p-4 wami-card-shadow-sm">
          <h2 className="font-headline text-headline-sm text-deep-forest">How this works</h2>
          <ol className="flex flex-col gap-3">
            {[
              "Describe where you are using nearby shops, junctions, or landmarks you know.",
              "Review suggested pins on a map and confirm the spot that matches.",
              "Your rider receives the confirmed destination — fewer direction calls.",
            ].map((text, index) => (
              <li key={text} className="flex items-start gap-2.5">
                <span className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-deep-forest font-label text-label-md tabular-nums text-on-deep-forest">
                  {index + 1}
                </span>
                <p className="font-body text-body-md text-on-muted-sage">{text}</p>
              </li>
            ))}
          </ol>
        </section>

        {/* Privacy notice */}
        <div className="flex items-start gap-2.5 rounded-md bg-soft-sand p-3.5 text-on-soft-sand">
          <Icon name="lock" className="mt-0.5 shrink-0 text-title-md text-deep-forest" />
          <p className="font-body text-body-sm">
            Your location details are used only to deliver{" "}
            <strong className="tabular-nums">{session.reference}</strong>. Nothing is marked
            confirmed until you approve it.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setStep(2)}
          className="inline-flex w-full items-center justify-center gap-2 rounded border-2 border-deep-forest bg-emerald px-5 py-3 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest"
        >
          <span>Start Verification</span>
          <Icon name="arrow_forward" className="text-title-md" />
        </button>
      </CustomerShell>
    );
  }

  /* ---------------------------------------------------------------------- */
  /* STEP 2: Customer Conversation (customer_conversation_a5e3db.png)       */
  /* ---------------------------------------------------------------------- */
  if (step === 2) {
    return (
      <CustomerShell
        step={2}
        variant="forest"
        stepLabel="Describe your location"
        reference={session.reference}
        language={chosenLanguage}
      >
        <ConversationPanel
          token={token}
          originalDescription={session.original_description}
          candidatesCount={session.candidates.length}
          onCandidatesChanged={load}
          onSearchFromDescription={handleSearch}
          onShareGps={handleShareGps}
          onReviewCandidates={() => setStep(3)}
        />
        {notice ? (
          <p role="status" className="font-body text-body-sm text-muted-text">
            {notice}
          </p>
        ) : null}
      </CustomerShell>
    );
  }

  /* ---------------------------------------------------------------------- */
  /* STEP 3: Location Confirmation (location_confirmation_d708ef.png)       */
  /* ---------------------------------------------------------------------- */
  const mappedPins = session.candidates.map((c, index) => ({
    id: c.id,
    label: PIN_LETTERS[index] ?? String(index + 1),
  }));

  return (
    <CustomerShell step={3} reference={session.reference}>
      <h1 className="font-display text-display-lg-mobile text-deep-forest text-balance">
        Is this the correct place for your delivery?
      </h1>

      <MapPreview
        mode="candidates"
        candidates={mappedPins}
        selectedId={selected}
        heightClass="h-44"
      />

      {session.candidates.length === 0 ? (
        <section className="rounded-lg border-2 border-dashed border-deep-forest bg-surface p-4">
          <p className="font-body text-body-md text-muted-text">
            No suggested locations yet. Ask Wámi to search from your description, chat to add a
            landmark, or share your current GPS position.
          </p>
        </section>
      ) : (
        <div className="flex flex-col gap-3">
          {session.candidates.map((candidate, index) => {
            const letter = PIN_LETTERS[index] ?? String(index + 1);
            const isSelected = selected === candidate.id;
            return (
              <article
                key={candidate.id}
                className={`flex flex-col gap-3 rounded-lg border-2 p-4 wami-card-shadow-sm transition-colors ${
                  isSelected
                    ? "border-emerald bg-muted-sage"
                    : "border-deep-forest bg-surface"
                }`}
              >
                <div className="flex items-start gap-3">
                  <span
                    className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full border-2 border-deep-forest font-label text-label-md text-white ${
                      isSelected ? "bg-deep-forest" : "bg-terracotta"
                    }`}
                  >
                    {letter}
                  </span>
                  <div className="min-w-0 flex-1">
                    <h2 className="font-headline text-headline-sm text-deep-forest">
                      {candidateTitle(candidate)}
                    </h2>
                    <p className="mt-0.5 font-body text-body-sm text-muted-text">
                      {candidateMeta(candidate)}
                    </p>
                    <span className="mt-2 inline-flex items-center gap-1 rounded-full bg-gold-soft px-2.5 py-0.5 font-label text-label-sm text-on-gold-soft">
                      <Icon name="diamond" className="text-label-sm" />
                      <span>Suggested, not verified</span>
                    </span>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => setSelected(candidate.id)}
                  className={`w-full rounded border-2 border-deep-forest px-4 py-2 font-label text-label-md transition-colors ${
                    isSelected
                      ? "bg-deep-forest text-on-deep-forest"
                      : "bg-surface text-deep-forest hover:bg-soft-sand"
                  }`}
                >
                  {isSelected ? "Selected" : "Select this location"}
                </button>
              </article>
            );
          })}
        </div>
      )}

      {/* Verbatim "YOU SAID" card */}
      <section className="flex flex-col gap-2 rounded-lg border-2 border-dashed border-deep-forest bg-warm-ivory p-4">
        <p className="font-label text-label-sm uppercase tracking-wider text-muted-text">
          You said
        </p>
        <p className="font-body text-body-md text-on-surface">
          &ldquo;{session.original_description}&rdquo;
        </p>
        <div className="flex flex-wrap gap-3 pt-1 font-label text-label-md text-emerald">
          <button type="button" onClick={() => setStep(2)} className="underline">
            Add another landmark
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => void handleSearch()}
            className="underline disabled:opacity-50"
          >
            Search again
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={handleShareGps}
            className="underline disabled:opacity-50"
          >
            Share my GPS
          </button>
        </div>
      </section>

      {notice ? (
        <p role="status" className="font-body text-body-sm text-muted-text">
          {notice}
        </p>
      ) : null}

      <button
        type="button"
        disabled={busy || !selected}
        onClick={() => void handleConfirm()}
        className="w-full rounded border-2 border-deep-forest bg-emerald px-5 py-3 font-label text-label-lg text-on-emerald wami-btn-shadow hover:bg-deep-forest disabled:cursor-not-allowed disabled:bg-soft-sand disabled:text-muted-text disabled:shadow-none"
      >
        {busy ? "Confirming..." : "Yes, Confirm This Location"}
      </button>
    </CustomerShell>
  );
}
