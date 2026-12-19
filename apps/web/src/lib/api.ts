import { API_V1_PREFIX, type HealthResponse } from "@wami/api-contracts";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? `http://localhost:8000${API_V1_PREFIX}`;

/**
 * Fetch API health. Never throws: a network failure is returned as a typed
 * failure so the UI can show an honest "unreachable" state.
 */
export async function fetchHealth(): Promise<
  { ok: true; payload: HealthResponse } | { ok: false; reason: string }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      cache: "no-store",
      signal: AbortSignal.timeout(4000),
    });

    if (!response.ok) {
      return { ok: false, reason: `API responded with HTTP ${response.status}` };
    }

    const payload = (await response.json()) as HealthResponse;
    return { ok: true, payload };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}
