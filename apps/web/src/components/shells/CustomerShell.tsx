import React from "react";
import { AdireStripe, BrandMark, LANGUAGE_LABELS } from "@/components/ui/BrandPrimitives";

/**
 * Centered mobile-first shell for the 4-step customer verification flow
 * (Intro -> Conversation -> Location Confirmation -> Success).
 */
export function CustomerShell({
  step,
  reference,
  stepLabel,
  language,
  variant = "light",
  children,
}: {
  step: 1 | 2 | 3 | 4;
  reference?: string;
  stepLabel?: string;
  language?: string;
  variant?: "light" | "forest";
  children: React.ReactNode;
}) {
  const progressWidth =
    step === 1 ? "w-1/4" : step === 2 ? "w-1/2" : step === 3 ? "w-3/4" : "w-full";

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-md flex-col bg-warm-ivory text-on-background">
      <AdireStripe />

      {variant === "forest" ? (
        <header className="flex items-center justify-between gap-2 bg-deep-forest px-4 py-3 text-on-deep-forest">
          <BrandMark
            inverted
            size="sm"
            subtitle={reference ? `Delivery ${reference}` : undefined}
          />
          {language ? (
            <span className="inline-flex shrink-0 items-center rounded border-2 border-nigerian-gold px-3 py-1 font-label text-label-md text-on-deep-forest">
              {LANGUAGE_LABELS[language] ?? language}
            </span>
          ) : null}
        </header>
      ) : (
        <header className="flex items-center justify-between gap-2 px-4 pb-2 pt-4">
          <BrandMark size="sm" />
          <span className="font-body text-body-sm tabular-nums text-muted-text">
            {reference ? `${reference} · ` : ""}Step {step} of 4
          </span>
        </header>
      )}

      <div className={variant === "forest" ? "border-b border-outline-variant bg-surface px-4 py-2.5" : "px-4 pb-4"}>
        {variant === "forest" ? (
          <div className="mb-1.5 flex items-center justify-between gap-2">
            <span className="font-label text-label-md text-deep-forest">
              {stepLabel ?? "Describe your location"}
            </span>
            <span className="font-body text-body-sm tabular-nums text-muted-text">
              Step {step} of 4
            </span>
          </div>
        ) : null}
        <div className="h-1.5 w-full overflow-hidden rounded-full bg-soft-sand">
          <div className={`h-full rounded-full bg-emerald transition-all ${progressWidth}`} />
        </div>
      </div>

      <main className="flex flex-1 flex-col gap-5 px-4 pb-10 pt-4">{children}</main>
    </div>
  );
}
