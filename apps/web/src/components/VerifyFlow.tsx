"use client";

import { useCallback, useEffect, useState } from "react";

import {
  confirmCandidate,
  fetchVerificationSession,
  searchCandidates,
  submitGps,
  type Candidate,
  type PublicSession,
} from "@/lib/api";
import { ConversationPanel } from "@/components/ConversationPanel";

type LoadState =
  | { kind: "loading" }
  | { kind: "error"; reason: string }
  | { kind: "ready"; session: PublicSession };

function candidateLabel(candidate: Candidate): string {
  if (candidate.formatted_address) return candidate.formatted_address;
  if (candidate.area_name) return candidate.area_name;
  if (candidate.latitude !== null && candidate.longitude !== null) {
    return `${candidate.latitude.toFixed(5)}, ${candidate.longitude.toFixed(5)}`;
  }
  return "Unnamed location";
}

function sourceLabel(candidate: Candidate): string {
  return candidate.source_type === "customer_gps"
    ? "Your own GPS position"
    : `Map result from ${candidate.provider}`;
}

export function VerifyFlow({ token }: { token: string }) {
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const [selected, setSelected] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    const result = await fetchVerificationSession(token);
    if (result.ok) {
      setState({ kind: "ready", session: result.session });
    } else {
      setState({ kind: "error", reason: result.reason });
    }
  }, [token]);

  useEffect(() => {
    void load();
  }, [load]);

  const findFromDescription = useCallback(async () => {
    setBusy(true);
    setMessage(null);
    const result = await searchCandidates(token);
    setBusy(false);
    if (result.ok) {
      await load();
      setMessage("Suggestions loaded. Check each one before you confirm.");
    } else {
      setMessage(result.reason);
    }
  }, [load, token]);

  const shareLocation = useCallback(() => {
    if (!("geolocation" in navigator)) {
      setMessage("This browser cannot share a location. Nothing was sent.");
      return;
    }
    setBusy(true);
    setMessage(null);
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const result = await submitGps(token, {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy,
        });
        setBusy(false);
        if (result.ok) {
          setMessage("Location received. Check that it points at the right place, then confirm.");
          await load();
        } else {
          setMessage(result.reason);
        }
      },
      (error) => {
        setBusy(false);
        setMessage(`Location was not shared: ${error.message}. Nothing was sent.`);
      },
      { enableHighAccuracy: true, timeout: 10000 },
    );
  }, [load, token]);

  const confirm = useCallback(async () => {
    if (!selected) return;
    setBusy(true);
    setMessage(null);
    const result = await confirmCandidate(token, selected);
    setBusy(false);
    if (result.ok) {
      await load();
      setMessage("Confirmed. The rider will use this destination.");
    } else {
      setMessage(result.reason);
    }
  }, [load, selected, token]);

  if (state.kind === "loading") {
    return <p className="font-body text-body-md text-muted-text">Loading this delivery...</p>;
  }

  if (state.kind === "error") {
    return (
      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6">
        <h2 className="font-headline text-headline-sm text-deep-forest">Link not usable</h2>
        <p className="mt-2 font-body text-body-md text-muted-text">{state.reason}</p>
      </section>
    );
  }

  const { session } = state;

  return (
    <div className="space-y-6">
      <section className="rounded-lg border-2 border-outline-variant bg-surface p-6 shadow-card-soft">
        <p className="font-label text-label-md uppercase tracking-[0.2em] text-muted-text">
          {session.reference}
        </p>
        <h1 className="mt-1 font-headline text-headline-md text-deep-forest">
          {session.vendor_name || "Your vendor"} needs the exact destination
        </h1>
        <p className="mt-3 font-body text-body-md text-muted-text">
          {session.customer_first_name ? `${session.customer_first_name}, this` : "This"} is the
          description we are working from. It is kept exactly as it was given.
        </p>
        <blockquote className="mt-3 border-l-4 border-nigerian-gold pl-4 font-body text-body-lg text-deep-forest">
          {session.original_description}
        </blockquote>
      </section>

      {session.confirmed ? (
        <section className="rounded-lg border-2 border-deep-forest bg-warm-ivory p-6">
          <h2 className="font-headline text-headline-sm text-deep-forest">Destination confirmed</h2>
          <p className="mt-2 font-body text-body-md text-muted-text">
            You confirmed {session.confirmed_latitude?.toFixed(5)},{" "}
            {session.confirmed_longitude?.toFixed(5)}. This is the destination the rider will use.
          </p>
        </section>
      ) : (
        <>
          <ConversationPanel
            token={token}
            onCandidatesChanged={load}
          />

          <section className="rounded-lg border-2 border-outline-variant bg-surface p-6">
            <h2 className="font-headline text-headline-sm text-deep-forest">
              Is this the right place?
            </h2>
            <p className="mt-2 font-body text-body-md text-muted-text">
              Nothing here is confirmed until you say so. A suggestion from a map or from this
              page is not a confirmation.
            </p>

            {session.candidates.length === 0 ? (
              <p className="mt-4 font-body text-body-md text-muted-text">
                No locations yet. Ask for suggestions from your description, or share your
                position. Either way it appears here for you to approve.
              </p>
            ) : (
              <ul className="mt-4 space-y-3">
                {session.candidates.map((candidate) => (
                  <li key={candidate.id}>
                    <label className="flex cursor-pointer items-start gap-3 rounded-lg border-2 border-outline-variant p-4">
                      <input
                        type="radio"
                        name="candidate"
                        value={candidate.id}
                        checked={selected === candidate.id}
                        onChange={() => setSelected(candidate.id)}
                        className="mt-1"
                      />
                      <span>
                        <span className="block font-body text-body-lg text-deep-forest">
                          {candidateLabel(candidate)}
                        </span>
                        <span className="block font-body text-body-sm text-muted-text">
                          {sourceLabel(candidate)}
                        </span>
                      </span>
                    </label>
                  </li>
                ))}
              </ul>
            )}

            <div className="mt-5 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={findFromDescription}
                disabled={busy}
                className="rounded-lg bg-nigerian-gold px-4 py-2 font-label text-label-md text-on-nigerian-gold disabled:opacity-50"
              >
                Find a location from my description
              </button>
              <button
                type="button"
                onClick={shareLocation}
                disabled={busy}
                className="rounded-lg border-2 border-deep-forest px-4 py-2 font-label text-label-md text-deep-forest disabled:opacity-50"
              >
                Share my current location
              </button>
              <button
                type="button"
                onClick={confirm}
                disabled={busy || !selected}
                className="rounded-lg bg-deep-forest px-4 py-2 font-label text-label-md text-warm-ivory disabled:opacity-50"
              >
                Confirm this destination
              </button>
            </div>

            {message ? (
              <p className="mt-4 font-body text-body-sm text-muted-text" role="status">
                {message}
              </p>
            ) : null}
          </section>
        </>
      )}
    </div>
  );
}
