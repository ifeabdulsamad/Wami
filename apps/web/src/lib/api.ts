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

export type DeliverySummary = {
  id: string;
  reference: string;
  status: string;
  order_reference: string | null;
  delivery_notes: string | null;
  created_at: string;
  customer: { id: string; full_name: string; preferred_language: string };
  address: {
    id: string;
    original_description: string;
    verification_status: string;
    latitude: number | null;
    longitude: number | null;
  };
};

export type CreateDeliveryInput = {
  customer: { full_name: string; phone_number?: string | null; preferred_language?: string };
  address: { original_description: string };
  order_reference?: string | null;
  delivery_notes?: string | null;
};

async function readJson<T>(response: Response): Promise<T> {
  return (await response.json()) as T;
}

/** List the vendors's deliveries. Vendor identity is resolved by the API in dev mode. */
export async function fetchDeliveries(): Promise<
  { ok: true; items: DeliverySummary[] } | { ok: false; reason: string }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/deliveries?limit=50`, {
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: { items: DeliverySummary[] } }>(response);
    return { ok: true, items: body.data.items };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

export async function fetchDelivery(
  deliveryId: string,
): Promise<{ ok: true; delivery: DeliverySummary } | { ok: false; reason: string }> {
  try {
    const response = await fetch(`${API_BASE_URL}/deliveries/${encodeURIComponent(deliveryId)}`, {
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: DeliverySummary }>(response);
    return { ok: true, delivery: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

export async function createDelivery(
  input: CreateDeliveryInput,
): Promise<{ ok: true; delivery: DeliverySummary } | { ok: false; reason: string }> {
  try {
    const response = await fetch(`${API_BASE_URL}/deliveries`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(12000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: DeliverySummary }>(response);
    return { ok: true, delivery: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Issue a customer link. The raw token only exists in the returned URL. */
export async function startVerificationSession(
  deliveryId: string,
): Promise<{ ok: true; verifyUrl: string; expiresAt: string } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/deliveries/${encodeURIComponent(deliveryId)}/verification-sessions`,
      { method: "POST", signal: AbortSignal.timeout(12000) },
    );
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: { verify_url: string; expires_at: string } }>(response);
    return { ok: true, verifyUrl: body.data.verify_url, expiresAt: body.data.expires_at };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

export type Candidate = {
  id: string;
  provider: string;
  formatted_address: string | null;
  area_name: string | null;
  latitude: number | null;
  longitude: number | null;
  source_type: string;
  match_score: number | null;
  selected_by_customer: boolean;
};

export type PublicSession = {
  reference: string;
  vendor_name: string;
  customer_first_name: string;
  session_status: string;
  language: string;
  expires_at: string;
  original_description: string;
  verification_status: string;
  confirmed: boolean;
  confirmed_latitude: number | null;
  confirmed_longitude: number | null;
  candidates: Candidate[];
};

type ApiFailure = { error?: { code?: string; details?: unknown }; message?: string };

async function readError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as ApiFailure;
    return body.message ?? `API responded with HTTP ${response.status}`;
  } catch {
    return `API responded with HTTP ${response.status}`;
  }
}

/** Load one customer verification session by its scoped token. */
export async function fetchVerificationSession(
  token: string,
): Promise<{ ok: true; session: PublicSession } | { ok: false; reason: string }> {
  try {
    const response = await fetch(`${API_BASE_URL}/public/verify/${encodeURIComponent(token)}`, {
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });

    if (!response.ok) {
      return { ok: false, reason: await readError(response) };
    }

    const body = (await response.json()) as { data: PublicSession };
    return { ok: true, session: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Search the map from the customer's own description. Candidates still need confirming. */
export async function searchCandidates(
  token: string,
): Promise<{ ok: true } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/public/verify/${encodeURIComponent(token)}/search`,
      { method: "POST", signal: AbortSignal.timeout(12000) },
    );

    if (!response.ok) {
      return { ok: false, reason: await readError(response) };
    }
    return { ok: true };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Send the customer's own GPS position. It becomes a candidate, not a confirmation. */
export async function submitGps(
  token: string,
  position: { latitude: number; longitude: number; accuracy?: number },
): Promise<{ ok: true } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/public/verify/${encodeURIComponent(token)}/gps`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          latitude: position.latitude,
          longitude: position.longitude,
          accuracy_meters: position.accuracy ?? null,
        }),
        signal: AbortSignal.timeout(8000),
      },
    );

    if (!response.ok) {
      return { ok: false, reason: await readError(response) };
    }
    return { ok: true };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Confirm one candidate. This is the only call that marks a destination confirmed. */
export async function confirmCandidate(
  token: string,
  candidateId: string,
): Promise<{ ok: true } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/public/verify/${encodeURIComponent(token)}/confirm`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ candidate_id: candidateId, confirmation: true }),
        signal: AbortSignal.timeout(8000),
      },
    );

    if (!response.ok) {
      return { ok: false, reason: await readError(response) };
    }
    return { ok: true };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}
