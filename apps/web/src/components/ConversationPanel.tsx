"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { Icon } from "@/components/ui/BrandPrimitives";
import {
  fetchTranscript,
  searchCandidates,
  sendMessage,
  type Clues,
  type Transcript,
  type TranscriptMessage,
} from "@/lib/api";

/**
 * Step 2 conversation UI matching Docs/Design/customer_conversation_a5e3db.png.
 * Preserves one Idempotency-Key per unsent message and never confirms a location.
 */
export function ConversationPanel({
  token,
  originalDescription,
  disabled = false,
  onCandidatesChanged,
  onSearchFromDescription,
  onShareGps,
  onReviewCandidates,
  candidatesCount = 0,
}: {
  token: string;
  originalDescription: string;
  disabled?: boolean;
  onCandidatesChanged?: () => Promise<void> | void;
  onSearchFromDescription?: () => Promise<void> | void;
  onShareGps?: () => void;
  onReviewCandidates?: () => void;
  candidatesCount?: number;
}) {
  const [transcript, setTranscript] = useState<Transcript | null>(null);
  const [messages, setMessages] = useState<TranscriptMessage[]>([]);
  const [clues, setClues] = useState<Clues | null>(null);
  const [complete, setComplete] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const pendingKey = useRef<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const load = useCallback(async () => {
    const result = await fetchTranscript(token);
    if (result.ok) {
      setTranscript(result.transcript);
      setMessages(result.transcript.messages);
      setComplete(result.transcript.conversation_complete);
    } else if (result.notStarted) {
      setMessages([]);
    } else {
      setError(result.reason);
    }
  }, [token]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: "end" });
  }, [messages.length, busy]);

  const send = useCallback(async () => {
    const content = draft.trim();
    if (!content || busy) return;

    setBusy(true);
    setError(null);
    setNotice(null);

    if (!pendingKey.current) {
      pendingKey.current =
        typeof crypto !== "undefined" && "randomUUID" in crypto
          ? crypto.randomUUID()
          : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
    }

    const result = await sendMessage(token, content, pendingKey.current);
    if (!result.ok) {
      setBusy(false);
      setError(result.reason);
      return;
    }

    pendingKey.current = null;
    setDraft("");

    const { turn } = result;
    if (turn.clues) setClues(turn.clues);
    setComplete(turn.conversation_complete);
    await load();

    if (turn.next_action === "search_location") {
      setNotice("Looking for that place on the map...");
      const searched = await searchCandidates(token);
      if (searched.ok) {
        await onCandidatesChanged?.();
        setNotice(searched.message);
        if (searched.candidatesFound > 0) {
          onReviewCandidates?.();
        }
      } else {
        setNotice(searched.reason);
      }
    }
    setBusy(false);
  }, [busy, draft, load, onCandidatesChanged, onReviewCandidates, token]);

  const notedItems: string[] = [];
  if (clues) {
    if (clues.neighbourhood) notedItems.push(clues.neighbourhood);
    if (clues.street) notedItems.push(clues.street);
    for (const landmark of clues.landmarks) {
      if (!notedItems.includes(landmark)) notedItems.push(landmark);
    }
    if (clues.city && !notedItems.includes(clues.city)) notedItems.push(clues.city);
  }

  const locked = disabled || complete;

  return (
    <div className="flex flex-1 flex-col gap-4">
      {/* Transcript Bubbles */}
      <div className="flex flex-col gap-3" aria-live="polite">
        {/* Initial Wámi greeting bubble */}
        <div className="flex justify-start">
          <div className="max-w-[88%] rounded-2xl rounded-tl-sm bg-muted-sage px-4 py-3 font-body text-body-md text-on-muted-sage">
            Hello! We&apos;re helping confirm your delivery location so your rider can find you
            easily. We started from: &ldquo;{originalDescription}&rdquo;. Can you share a nearby
            landmark, street, or area name?
          </div>
        </div>

        {messages.map((message) => {
          const isCustomer = message.sender === "customer";
          return (
            <div
              key={message.id}
              className={`flex ${isCustomer ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[88%] rounded-2xl px-4 py-3 font-body text-body-md ${
                  isCustomer
                    ? "rounded-tr-sm border-2 border-deep-forest bg-surface text-on-surface"
                    : "rounded-tl-sm bg-muted-sage text-on-muted-sage"
                }`}
              >
                {message.content}
              </div>
            </div>
          );
        })}

        {busy ? (
          <div className="flex justify-start">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-soft-sand px-3.5 py-1.5 font-body text-body-sm text-muted-text">
              <Icon name="progress_activity" className="animate-spin text-label-md" />
              <span>Wámi is thinking...</span>
            </span>
          </div>
        ) : null}

        <div ref={bottomRef} />
      </div>

      {/* Dashed "NOTED SO FAR" box */}
      {notedItems.length > 0 ? (
        <section className="rounded-lg border-2 border-dashed border-deep-forest bg-surface p-3.5">
          <p className="font-label text-label-sm uppercase tracking-wider text-muted-text">
            Noted so far (not verified)
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {notedItems.map((item) => (
              <span
                key={item}
                className="rounded-full bg-soft-sand px-3 py-1 font-label text-label-md text-on-soft-sand"
              >
                {item}
              </span>
            ))}
          </div>
        </section>
      ) : null}

      {notice ? (
        <p
          role="status"
          className="rounded-md border border-outline-variant bg-soft-sand px-3.5 py-2 font-body text-body-sm text-on-soft-sand"
        >
          {notice}
        </p>
      ) : null}

      {error ? (
        <p
          role="alert"
          className="rounded-md border-2 border-deep-forest bg-terracotta-soft px-3.5 py-2 font-body text-body-sm text-on-terracotta-soft"
        >
          {error} Your reply was not lost — press Send again to retry.
        </p>
      ) : null}

      {/* Quick helper chips */}
      <div className="flex flex-wrap gap-2 pt-1">
        {onSearchFromDescription ? (
          <button
            type="button"
            disabled={busy || locked}
            onClick={() => void onSearchFromDescription()}
            className="inline-flex items-center gap-1 rounded-full border-2 border-deep-forest bg-surface px-3.5 py-1.5 font-label text-label-md text-deep-forest hover:bg-soft-sand disabled:opacity-50"
          >
            <Icon name="search" className="text-label-lg" />
            <span>Search map</span>
          </button>
        ) : null}
        {onShareGps ? (
          <button
            type="button"
            disabled={busy}
            onClick={onShareGps}
            className="inline-flex items-center gap-1 rounded-full border-2 border-deep-forest bg-surface px-3.5 py-1.5 font-label text-label-md text-deep-forest hover:bg-soft-sand disabled:opacity-50"
          >
            <Icon name="my_location" className="text-label-lg" />
            <span>I can share my GPS</span>
          </button>
        ) : null}
        {onReviewCandidates && candidatesCount > 0 ? (
          <button
            type="button"
            onClick={onReviewCandidates}
            className="inline-flex items-center gap-1 rounded-full border-2 border-emerald bg-muted-sage px-3.5 py-1.5 font-label text-label-md text-on-muted-sage"
          >
            <Icon name="location_on" className="text-label-lg" filled />
            <span>Review {candidatesCount} suggestion{candidatesCount === 1 ? "" : "s"}</span>
          </button>
        ) : null}
      </div>

      {/* Composer */}
      {complete ? (
        <p className="rounded-md border border-outline-variant bg-soft-sand p-3 font-body text-body-sm text-muted-text" role="status">
          This conversation is closed. You can review candidates or share GPS below.
        </p>
      ) : (
        <form
          onSubmit={(event) => {
            event.preventDefault();
            void send();
          }}
          className="mt-auto flex items-center gap-2 border-t border-outline-variant pt-3"
        >
          <label htmlFor="conversation-message" className="sr-only">
            Type your answer
          </label>
          <input
            id="conversation-message"
            type="text"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            maxLength={1000}
            disabled={locked || busy}
            placeholder="Type your answer"
            className="min-w-0 flex-1 rounded-md border-2 border-deep-forest bg-surface px-4 py-2.5 font-body text-body-md text-on-surface placeholder:text-muted-text focus:outline-none focus:ring-2 focus:ring-emerald disabled:opacity-60"
          />
          <button
            type="submit"
            disabled={locked || busy || draft.trim().length === 0}
            className="inline-flex shrink-0 items-center justify-center rounded-md border-2 border-deep-forest bg-nigerian-gold px-5 py-2.5 font-label text-label-lg text-on-nigerian-gold wami-btn-shadow hover:bg-gold-tint disabled:opacity-50"
          >
            Send
          </button>
        </form>
      )}

      {transcript ? (
        <p className="sr-only">Conversation state: {transcript.current_state}</p>
      ) : null}
    </div>
  );
}
