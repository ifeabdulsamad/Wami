"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  fetchTranscript,
  searchCandidates,
  sendMessage,
  type Transcript,
  type TranscriptMessage,
} from "@/lib/api";

/**
 * The conversation half of the customer screen (T-010).
 *
 * The assistant asks, the customer answers, and the orchestrator decides. This component
 * never confirms anything: a reply is text, and the only way to confirm is the candidate
 * button below it. When the assistant decides it has enough to search (`search_location`)
 * the panel asks the API to look and then tells the parent to reload the candidates.
 */
export function ConversationPanel({
  token,
  disabled = false,
  onCandidatesChanged,
}: {
  token: string;
  disabled?: boolean;
  onCandidatesChanged?: () => Promise<void> | void;
}) {
  const [transcript, setTranscript] = useState<Transcript | null>(null);
  const [messages, setMessages] = useState<TranscriptMessage[]>([]);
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
  }, [messages.length]);

  const send = useCallback(async () => {
    const content = draft.trim();
    if (!content || busy) return;

    setBusy(true);
    setError(null);
    setNotice(null);
    // One key per unsent message: a retry after a failure reuses it, so a turn the server
    // already recorded is not recorded twice.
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
    setComplete(turn.conversation_complete);
    await load();

    if (turn.next_action === "search_location") {
      setNotice("Looking for that place on the map...");
      const searched = await searchCandidates(token);
      if (searched.ok) {
        await onCandidatesChanged?.();
        setNotice("Possible locations are below. None of them is confirmed until you choose.");
      } else {
        setNotice(searched.reason);
      }
    }
    setBusy(false);
  }, [busy, draft, load, onCandidatesChanged, token]);

  const locked = disabled || complete;

  return (
    <section className="rounded-lg border-2 border-outline-variant bg-surface p-6 shadow-card-soft">
      <h2 className="font-headline text-headline-sm text-deep-forest">
        Tell us where the place is
      </h2>
      <p className="mt-2 font-body text-body-md text-muted-text">
        Say it however you would say it to a person. The assistant will ask if something is
        missing, and it never confirms a place on your behalf.
      </p>

      {messages.length > 0 ? (
        <ul className="mt-5 space-y-3" aria-live="polite">
          {messages.map((message) => {
            const isCustomer = message.sender === "customer";
            return (
              <li
                key={message.id}
                className={`flex ${isCustomer ? "justify-end" : "justify-start"}`}
              >
                <div
                  className={`max-w-[85%] rounded-lg px-4 py-2 font-body text-body-md ${
                    isCustomer
                      ? "bg-deep-forest text-warm-ivory"
                      : "border border-outline-variant bg-warm-ivory text-deep-forest"
                  }`}
                >
                  <span className="block font-label text-label-sm uppercase tracking-[0.15em] opacity-70">
                    {isCustomer ? "You" : "Assistant"}
                  </span>
                  {message.content}
                </div>
              </li>
            );
          })}
        </ul>
      ) : (
        <p className="mt-4 font-body text-body-md text-muted-text">
          No messages yet. The description above is what the vendor gave us; anything you
          add here goes into the same conversation.
        </p>
      )}

      <div ref={bottomRef} />

      {complete ? (
        <p className="mt-5 font-body text-body-md text-muted-text" role="status">
          This conversation is closed. If you need a change, ask the vendor for a new link.
        </p>
      ) : (
        <>
          <label
            htmlFor="conversation-message"
            className="mt-5 block font-label text-label-md text-deep-forest"
          >
            Your reply
          </label>
          <textarea
            id="conversation-message"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
                event.preventDefault();
                void send();
              }
            }}
            rows={3}
            maxLength={1000}
            disabled={locked || busy}
            placeholder="For example: na the Total filling station for Tanke, Ilorin"
            className="mt-2 w-full rounded-lg border-2 border-outline-variant bg-warm-ivory p-3 font-body text-body-md text-deep-forest disabled:opacity-60"
          />
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => void send()}
              disabled={locked || busy || draft.trim().length === 0}
              className="rounded-lg bg-nigerian-gold px-4 py-2 font-label text-label-md text-on-nigerian-gold disabled:opacity-50"
            >
              {busy ? "Sending..." : "Send reply"}
            </button>
            {transcript ? (
              <span className="font-body text-body-sm text-muted-text">
                {transcript.current_state.replaceAll("_", " ").toLowerCase()}
              </span>
            ) : null}
          </div>
        </>
      )}

      {notice ? (
        <p className="mt-4 font-body text-body-sm text-muted-text" role="status">
          {notice}
        </p>
      ) : null}
      {error ? (
        <p className="mt-4 font-body text-body-sm text-terracotta" role="alert">
          {error} Your reply was not lost, press send again to retry.
        </p>
      ) : null}
    </section>
  );
}
