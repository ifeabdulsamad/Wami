import React from "react";

/** Subtle Adire-inspired 12-segment accent stripe used across every Stitch screen. */
export function AdireStripe({ rounded = false }: { rounded?: boolean }) {
  return (
    <div
      aria-hidden="true"
      className={`grid h-2 w-full grid-cols-12 overflow-hidden ${rounded ? "rounded-full" : ""}`}
    >
      <div className="bg-nigerian-gold" />
      <div className="bg-terracotta" />
      <div className="bg-deep-forest" />
      <div className="bg-emerald" />
      <div className="bg-nigerian-gold" />
      <div className="bg-terracotta" />
      <div className="bg-deep-forest" />
      <div className="bg-emerald" />
      <div className="bg-nigerian-gold" />
      <div className="bg-terracotta" />
      <div className="bg-deep-forest" />
      <div className="bg-emerald" />
    </div>
  );
}

/** Subtle diamond-row footer ornament from the Stitch auth and registration screens. */
export function AdireFooterBand() {
  const diamonds = Array.from({ length: 40 }, (_, i) => {
    const x = i * 30;
    return `M${x} 10 L${x + 15} 2 L${x + 30} 10 L${x + 15} 18 Z`;
  }).join(" ");

  return (
    <div className="w-full overflow-hidden opacity-75" aria-hidden="true">
      <svg
        viewBox="0 0 1200 20"
        className="h-4 w-full"
        preserveAspectRatio="none"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <path d={diamonds} stroke="#D9A441" strokeWidth="1.5" />
      </svg>
    </div>
  );
}

/** Geometric diamond motif rendered at the bottom of the Deep Forest vendor rail. */
export function AdireSidebarMotif() {
  return (
    <div className="overflow-hidden px-4 pb-6 pt-4" aria-hidden="true">
      <svg
        viewBox="0 0 200 72"
        className="h-auto w-full opacity-85"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <g stroke="#168568" strokeWidth="1.5">
          <polygon points="24,8 44,28 24,48 4,28" />
          <polygon points="74,8 94,28 74,48 54,28" />
          <polygon points="124,8 144,28 124,48 104,28" />
          <polygon points="174,8 194,28 174,48 154,28" />
        </g>
        <g stroke="#D9A441" strokeWidth="1.5">
          <polygon points="24,18 34,28 24,38 14,28" />
          <polygon points="74,18 84,28 74,38 64,28" />
          <polygon points="124,18 134,28 124,38 114,28" />
          <polygon points="174,18 184,28 174,38 164,28" />
        </g>
        <g fill="#C87553">
          <circle cx="49" cy="28" r="2.5" />
          <circle cx="99" cy="28" r="2.5" />
          <circle cx="149" cy="28" r="2.5" />
          <circle cx="49" cy="58" r="2.5" />
          <circle cx="99" cy="58" r="2.5" />
          <circle cx="149" cy="58" r="2.5" />
        </g>
      </svg>
    </div>
  );
}

/** Wámi AI location-pin brand mark. */
export function BrandMark({
  inverted = false,
  label = "Wámi AI",
  subtitle,
  size = "md",
}: {
  inverted?: boolean;
  label?: string;
  subtitle?: string;
  size?: "sm" | "md";
}) {
  const boxClass = size === "sm" ? "h-8 w-8" : "h-9 w-9";
  const tileClass = inverted
    ? "bg-surface text-deep-forest"
    : "bg-deep-forest text-on-deep-forest";
  const textClass = inverted ? "text-on-deep-forest" : "text-deep-forest";
  const subClass = inverted ? "text-muted-sage" : "text-muted-text";

  return (
    <span className="inline-flex items-center gap-2">
      <span className={`inline-flex ${boxClass} shrink-0 items-center justify-center rounded ${tileClass}`}>
        <span
          className="material-symbols-outlined text-headline-sm"
          style={{ fontVariationSettings: "'FILL' 1" }}
          aria-hidden="true"
        >
          location_on
        </span>
      </span>
      <span className="flex flex-col leading-tight">
        <span className={`font-headline text-headline-sm ${textClass}`}>{label}</span>
        {subtitle ? <span className={`font-body text-body-sm ${subClass}`}>{subtitle}</span> : null}
      </span>
    </span>
  );
}

/** Small Material Symbols icon wrapper with consistent aria handling. */
export function Icon({
  name,
  className = "",
  filled = false,
}: {
  name: string;
  className?: string;
  filled?: boolean;
}) {
  return (
    <span
      className={`material-symbols-outlined ${className}`}
      style={filled ? { fontVariationSettings: "'FILL' 1" } : undefined}
      aria-hidden="true"
    >
      {name}
    </span>
  );
}

export const LANGUAGE_LABELS: Record<string, string> = {
  en: "English",
  yo: "Yorùbá",
  pcm: "Nigerian Pidgin",
  ha: "Hausa",
};

/** Styled vector map preview showing either a confirmed pin or suggested candidate pins. */
export function MapPreview({
  mode,
  candidates,
  selectedId,
  latitude,
  longitude,
  heightClass = "h-44",
}: {
  mode: "confirmed" | "candidates";
  candidates?: Array<{ id: string; label: string }>;
  selectedId?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  heightClass?: string;
}) {
  const pinPositions = [
    { x: 132, y: 86 },
    { x: 268, y: 66 },
    { x: 205, y: 126 },
  ];

  return (
    <div
      className={`relative overflow-hidden rounded-md border-2 border-deep-forest bg-soft-sand ${heightClass}`}
    >
      <svg
        viewBox="0 0 400 180"
        className="h-full w-full object-cover"
        xmlns="http://www.w3.org/2000/svg"
        role="img"
        aria-label={
          mode === "confirmed"
            ? "Stylised preview showing the customer-confirmed pin"
            : "Stylised preview showing unverified candidate pins"
        }
      >
        <rect width="400" height="180" fill="#EAE4D3" />
        <rect x="260" y="112" width="96" height="50" rx="8" fill="#DCE9DF" />
        <path d="M 110 0 L 145 180" stroke="#FFFFFF" strokeWidth="14" />
        <path d="M 270 0 L 250 180" stroke="#FFFFFF" strokeWidth="10" />
        <path d="M 0 108 L 400 84" stroke="#FFFFFF" strokeWidth="16" />
        <path d="M 0 40 L 400 32" stroke="#FFFFFF" strokeWidth="8" />

        {mode === "confirmed" ? (
          <g transform="translate(136, 78)">
            <circle cx="0" cy="-2" r="24" fill="#168568" opacity="0.2" />
            <path
              d="M0-22 C-11-22 -19-14 -19-3 C-19,10 0,26 0,26 C0,26 19,10 19,-3 C19-14 11-22 0-22 Z"
              fill="#123C32"
              stroke="#D9A441"
              strokeWidth="3"
            />
            <path
              d="M-6-3 L-2 1 L7-8"
              stroke="#FFFFFF"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              fill="none"
            />
          </g>
        ) : (
          (candidates ?? []).slice(0, 3).map((candidate, index) => {
            const pos = pinPositions[index % pinPositions.length];
            const isSelected = candidate.id === selectedId;
            return (
              <g key={candidate.id} transform={`translate(${pos.x}, ${pos.y})`}>
                {isSelected ? <circle cx="0" cy="-2" r="22" fill="#D9A441" opacity="0.28" /> : null}
                <path
                  d="M0-20 C-10-20 -17-12 -17-3 C-17,8 0,23 0,23 C0,23 17,8 17,-3 C17-12 10-20 0-20 Z"
                  fill={isSelected ? "#123C32" : "#C87553"}
                  stroke={isSelected ? "#D9A441" : "#123C32"}
                  strokeWidth={isSelected ? "2.5" : "1.8"}
                />
                <text
                  x="0"
                  y="1"
                  textAnchor="middle"
                  fill="#FFFFFF"
                  fontSize="11"
                  fontWeight="700"
                  fontFamily="Manrope, sans-serif"
                >
                  {candidate.label}
                </text>
              </g>
            );
          })
        )}
      </svg>

      {latitude !== null && latitude !== undefined && longitude !== null && longitude !== undefined ? (
        <div className="absolute bottom-2 left-2 rounded border border-deep-forest bg-surface px-2.5 py-1">
          <span className="font-mono text-mono-sm tabular-nums text-deep-forest">
            {latitude.toFixed(5)}°, {longitude.toFixed(5)}°
          </span>
        </div>
      ) : null}
    </div>
  );
}
