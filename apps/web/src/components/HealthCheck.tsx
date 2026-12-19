"use client";

import { useCallback, useEffect, useState } from "react";
import type { HealthResponse } from "@wami/api-contracts";
import { API_BASE_URL, fetchHealth } from "@/lib/api";

type State =
  | { kind: "loading" }
  | { kind: "ok"; payload: HealthResponse }
  | { kind: "unreachable"; reason: string };

export function HealthCheck() {
  const [state, setState] = useState<State>({ kind: "loading" });

  const check = useCallback(async () => {
    setState({ kind: "loading" });
    const result = await fetchHealth();
    if (result.ok) {
      setState({ kind: "ok", payload: result.payload });
    } else {
      setState({ kind: "unreachable", reason: result.reason });
    }
  }, []);

  useEffect(() => {
    void check();
  }, [check]);

  const isHealthy = state.kind === "ok" && state.payload.success === true;

  return (
    <section
      aria-labelledby="health-heading"
      className={[
        "rounded-lg border-2 bg-surface p-6",
        isHealthy
          ? "border-emerald shadow-card-confirmed"
          : "border-dashed border-deep-forest shadow-card",
      ].join(" ")}
    >
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="font-label text-label-sm uppercase tracking-wide text-muted-text">
            Backend status
          </p>
          <h2 id="health-heading" className="mt-1 font-headline text-headline-sm text-deep-forest">
            {state.kind === "loading" && "Checking API..."}
            {state.kind === "ok" && state.payload.success && "API reachable"}
            {state.kind === "ok" && !state.payload.success && "API reported a problem"}
            {state.kind === "unreachable" && "API unreachable"}
          </h2>
        </div>
        <span
          className={[
            "rounded-full px-3 py-1 font-label text-label-md uppercase",
            isHealthy ? "bg-emerald text-on-emerald" : "bg-gold-soft text-on-gold-soft",
          ].join(" ")}
        >
          {state.kind === "loading" ? "Waiting" : isHealthy ? "Healthy" : "Not verified"}
        </span>
      </div>

      {state.kind === "ok" && state.payload.success && (
        <dl className="mt-4 grid grid-cols-2 gap-3 font-mono text-mono-sm text-muted-text">
          <div>
            <dt className="uppercase">Service</dt>
            <dd>{state.payload.data.service}</dd>
          </div>
          <div>
            <dt className="uppercase">Version</dt>
            <dd>{state.payload.data.version}</dd>
          </div>
          <div>
            <dt className="uppercase">Environment</dt>
            <dd>{state.payload.data.environment}</dd>
          </div>
          <div>
            <dt className="uppercase">Database</dt>
            <dd>{state.payload.data.dependencies.database}</dd>
          </div>
        </dl>
      )}

      {state.kind === "unreachable" && (
        <p className="mt-3 font-body text-body-md text-muted-text">
          {state.reason}. Start the backend with <code>npm run api:dev</code> and the API is
          expected at <code>{API_BASE_URL}</code>.
        </p>
      )}

      <button
        type="button"
        onClick={() => void check()}
        className="mt-5 min-h-[44px] rounded border-2 border-deep-forest bg-deep-forest px-4 font-label text-label-lg text-on-deep-forest transition-colors duration-state-change hover:bg-emerald"
      >
        Check again
      </button>
    </section>
  );
}
