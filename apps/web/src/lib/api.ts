import { API_V1_PREFIX, type HealthResponse } from "@wami/api-contracts";

import { clearSession, getAccessToken, isAuthConfigured } from "@/lib/auth";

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

/** Attach the signed in session's access token, when there is one. */
async function authHeaders(extra: Record<string, string> = {}): Promise<Record<string, string>> {
  const token = await getAccessToken();
  return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}

/** List the vendor's deliveries. Identity comes from the bearer token, or the dev bypass. */
export async function fetchDeliveries(): Promise<
  { ok: true; items: DeliverySummary[] } | { ok: false; reason: string }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/deliveries?limit=50`, {
      headers: await authHeaders(),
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
      headers: await authHeaders(),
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
      headers: await authHeaders({ "Content-Type": "application/json" }),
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
      { method: "POST", headers: await authHeaders(), signal: AbortSignal.timeout(12000) },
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
  // A rejected token is cleared so the next page load sends the user to sign in instead of
  // retrying with a session the server already refused.
  if (response.status === 401 && isAuthConfigured()) {
    clearSession();
    return "Your session has expired. Sign in again.";
  }
  try {
    const body = (await response.json()) as ApiFailure;
    return body.message ?? `API responded with HTTP ${response.status}`;
  } catch {
    return `API responded with HTTP ${response.status}`;
  }
}

export type AuthMe = {
  id: string;
  full_name: string;
  email: string | null;
  role: string;
  preferred_language: string;
  is_active: boolean;
  identity_source: "access_token" | "development_bypass";
  vendor: {
    id: string;
    business_name: string;
    business_phone?: string | null;
    business_email?: string | null;
    business_address?: string | null;
    default_language: string;
    is_active?: boolean;
  } | null;
  rider: { id: string; availability_status: string } | null;
};

/** Who the API thinks the caller is. 403 means the account has no Wami profile yet. */
export async function fetchAuthMe(): Promise<
  { ok: true; me: AuthMe } | { ok: false; reason: string; status: number }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/auth/me`, {
      headers: await authHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) {
      return { ok: false, reason: await readError(response), status: response.status };
    }
    const body = await readJson<{ data: AuthMe }>(response);
    return { ok: true, me: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason, status: 0 };
  }
}

/** Register the signed in account as a vendor business. Needs a session, not a profile. */
export async function registerVendorBusiness(input: {
  business_name: string;
  business_phone?: string | null;
  business_address?: string | null;
  full_name?: string | null;
}): Promise<{ ok: true } | { ok: false; reason: string; status: number }> {
  try {
    const response = await fetch(`${API_BASE_URL}/vendors`, {
      method: "POST",
      headers: await authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(12000),
    });
    if (!response.ok) {
      return { ok: false, reason: await readError(response), status: response.status };
    }
    return { ok: true };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason, status: 0 };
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
export async function searchCandidates(token: string): Promise<
  | {
      ok: true;
      candidatesFound: number;
      message: string;
    }
  | { ok: false; reason: string }
> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/public/verify/${encodeURIComponent(token)}/search`,
      // Backend tries up to 3 Nominatim queries (8s each) + 1.1s sleeps (~26s worst case).
      { method: "POST", signal: AbortSignal.timeout(30000) },
    );

    if (!response.ok) {
      return { ok: false, reason: await readError(response) };
    }
    const body = await readJson<{
      message?: string;
      data?: { geocoder_candidates_found?: number; message?: string };
    }>(response);
    return {
      ok: true,
      candidatesFound: body.data?.geocoder_candidates_found ?? 0,
      message: body.data?.message ?? body.message ?? "Search complete.",
    };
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

export type Clues = {
  state: string | null;
  city: string | null;
  neighbourhood: string | null;
  street: string | null;
  landmarks: string[];
  directions: string[];
  searchable: boolean;
  has_place_anchor: boolean;
};

/** One recorded turn: the assistant's reply and what the orchestrator decided to do next. */
export type ConversationTurn = {
  conversation_id: string;
  customer_message_id: string;
  assistant_message_id: string;
  reply: string;
  next_action: string;
  conversation_state: string;
  conversation_status: string;
  language: string;
  clarifications_asked: number;
  clarification_limit: number;
  conversation_complete: boolean;
  clues: Clues | null;
  provider: string | null;
  model: string | null;
  fallback_used: boolean;
  duplicate: boolean;
};

export type TranscriptMessage = {
  id: string;
  sender: string;
  content: string;
  language: string | null;
  input_type: string;
  created_at: string;
};

export type Transcript = {
  conversation_id: string;
  current_state: string;
  status: string;
  language: string;
  conversation_complete: boolean;
  messages: TranscriptMessage[];
};

/** Send one customer message. The reply is the orchestrator's, never the model's raw text. */
export async function sendMessage(
  token: string,
  content: string,
  idempotencyKey?: string,
): Promise<{ ok: true; turn: ConversationTurn } | { ok: false; reason: string }> {
  try {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;
    const response = await fetch(
      `${API_BASE_URL}/public/verify/${encodeURIComponent(token)}/messages`,
      {
        method: "POST",
        headers,
        body: JSON.stringify({ content, input_type: "text" }),
        signal: AbortSignal.timeout(30000),
      },
    );

    if (!response.ok) {
      return { ok: false, reason: await readError(response) };
    }
    const body = await readJson<{ data: ConversationTurn }>(response);
    return { ok: true, turn: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** The conversation so far. `notStarted` is true when nobody has spoken yet. */
export async function fetchTranscript(token: string): Promise<
  | { ok: true; transcript: Transcript }
  | { ok: false; notStarted: true }
  | { ok: false; notStarted: false; reason: string }
> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/public/verify/${encodeURIComponent(token)}/messages`,
      { cache: "no-store", signal: AbortSignal.timeout(8000) },
    );

    if (response.status === 404) {
      return { ok: false, notStarted: true };
    }
    if (!response.ok) {
      return { ok: false, notStarted: false, reason: await readError(response) };
    }
    const body = await readJson<{ data: Transcript }>(response);
    return { ok: true, transcript: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, notStarted: false, reason };
  }
}

/* -------------------------------------------------------------------------- */
/* Rider (T-016)                                                              */
/* -------------------------------------------------------------------------- */

export type RiderProfile = {
  id: string;
  profile_id: string;
  full_name: string | null;
  phone_number: string | null;
  vehicle_type: string | null;
  vehicle_registration: string | null;
  availability_status: string;
  is_active: boolean;
  created_at: string;
};

/** What the customer confirmed. Null unless the address was actually confirmed. */
export type ConfirmedDestination = {
  formatted_address: string | null;
  neighbourhood: string | null;
  latitude: number | null;
  longitude: number | null;
  precision_type: string;
  landmarks?: string[];
};

/**
 * One delivery assigned to the signed in rider.
 *
 * `confirmed_destination` and `original_description` are separate fields on purpose: the
 * screen draws the confirmed destination as the place to navigate to and the original
 * words as text that was never verified.
 */
export type RiderDelivery = {
  id: string;
  reference: string;
  status: string;
  order_reference: string | null;
  delivery_notes: string | null;
  assignment_id: string;
  assigned_at: string;
  assignment_notes: string | null;
  customer: { full_name?: string | null; phone_number?: string | null };
  confirmed_destination: ConfirmedDestination | null;
  original_description: string;
};

/** The rider's own row. 403 means the account has no rider profile yet. */
export async function fetchMyRider(): Promise<
  { ok: true; rider: RiderProfile } | { ok: false; reason: string; status: number }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/riders/me`, {
      headers: await authHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) {
      return { ok: false, reason: await readError(response), status: response.status };
    }
    const body = await readJson<{ data: RiderProfile }>(response);
    return { ok: true, rider: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason, status: 0 };
  }
}

/** Turn the signed in account into a rider. The profile role is set by the API. */
export async function registerRider(input: {
  full_name?: string | null;
  phone_number?: string | null;
  vehicle_type?: string | null;
  vehicle_registration?: string | null;
}): Promise<{ ok: true; rider: RiderProfile } | { ok: false; reason: string; status: number }> {
  try {
    const response = await fetch(`${API_BASE_URL}/riders`, {
      method: "POST",
      headers: await authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(12000),
    });
    if (!response.ok) {
      return { ok: false, reason: await readError(response), status: response.status };
    }
    const body = await readJson<{ data: RiderProfile }>(response);
    return { ok: true, rider: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason, status: 0 };
  }
}

/** available or offline. The server refuses offline while a delivery is held. */
export async function setRiderAvailability(
  availability: "available" | "offline",
): Promise<{ ok: true; rider: RiderProfile } | { ok: false; reason: string }> {
  try {
    const response = await fetch(`${API_BASE_URL}/riders/me`, {
      method: "PATCH",
      headers: await authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ availability_status: availability }),
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: RiderProfile }>(response);
    return { ok: true, rider: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Deliveries assigned to the signed in rider (active only, or including completed history). */
export async function fetchRiderDeliveries(
  includeCompleted = false,
): Promise<{ ok: true; items: RiderDelivery[] } | { ok: false; reason: string }> {
  try {
    const query = includeCompleted ? "limit=50&include_completed=true" : "limit=50";
    const response = await fetch(`${API_BASE_URL}/riders/me/deliveries?${query}`, {
      headers: await authHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: { items: RiderDelivery[] } }>(response);
    return { ok: true, items: body.data.items };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** One of the rider's deliveries. Anything else is a 404, not a 403. */
export async function fetchRiderDelivery(
  deliveryId: string,
): Promise<{ ok: true; delivery: RiderDelivery } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/riders/me/deliveries/${encodeURIComponent(deliveryId)}`,
      {
        headers: await authHeaders(),
        cache: "no-store",
        signal: AbortSignal.timeout(8000),
      },
    );
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: RiderDelivery }>(response);
    return { ok: true, delivery: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

const RIDER_STATUS_LABELS: Record<string, string> = {
  picked_up: "Picked up",
  in_transit: "In transit",
  arrived: "Arrived",
  delivered: "Delivered",
  delivery_failed: "Delivery failed",
};

/** Human label for a rider status target. */
export function riderStatusLabel(status: string): string {
  return RIDER_STATUS_LABELS[status] ?? status;
}

/** Report one execution status. The server refuses any step the chain does not allow. */
export async function reportRiderStatus(
  deliveryId: string,
  status: string,
): Promise<{ ok: true; delivery: RiderDelivery } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/riders/me/deliveries/${encodeURIComponent(deliveryId)}/status`,
      {
        method: "POST",
        headers: await authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ status }),
        signal: AbortSignal.timeout(12000),
      },
    );
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: RiderDelivery }>(response);
    return { ok: true, delivery: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Tell the vendor why this delivery cannot be completed. Does not end the job. */
export async function reportRiderIssue(
  deliveryId: string,
  note: string,
): Promise<{ ok: true; reportedAt: string } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/riders/me/deliveries/${encodeURIComponent(deliveryId)}/report-issue`,
      {
        method: "POST",
        headers: await authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ note }),
        signal: AbortSignal.timeout(12000),
      },
    );
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: { reported_at: string } }>(response);
    return { ok: true, reportedAt: body.data.reported_at };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/* -------------------------------------------------------------------------- */
/* Vendor rider assignment (T-015 backend endpoints)                          */
/* -------------------------------------------------------------------------- */

export type RiderAssignment = {
  id: string;
  delivery_id: string;
  rider_id: string;
  rider_name: string | null;
  status: string;
  notes: string | null;
  assigned_at: string;
  ended_at: string | null;
};

/** List riders a vendor can assign. */
export async function fetchRiders(): Promise<
  { ok: true; items: RiderProfile[] } | { ok: false; reason: string }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/riders?limit=50`, {
      headers: await authHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: { items: RiderProfile[] } }>(response);
    return { ok: true, items: body.data.items };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Assignment history for one delivery, newest first. */
export async function fetchDeliveryAssignments(
  deliveryId: string,
): Promise<{ ok: true; items: RiderAssignment[] } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/deliveries/${encodeURIComponent(deliveryId)}/rider-assignments`,
      {
        headers: await authHeaders(),
        cache: "no-store",
        signal: AbortSignal.timeout(8000),
      },
    );
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: { items: RiderAssignment[] } }>(response);
    return { ok: true, items: body.data.items };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Assign or reassign a rider to a delivery (supports ADR-008 D-5 override_reason). */
export async function assignRiderToDelivery(
  deliveryId: string,
  input: { rider_id: string; notes?: string | null; override_reason?: string | null },
): Promise<{ ok: true; assignment: RiderAssignment } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/deliveries/${encodeURIComponent(deliveryId)}/assign-rider`,
      {
        method: "POST",
        headers: await authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(input),
        signal: AbortSignal.timeout(12000),
      },
    );
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: RiderAssignment }>(response);
    return { ok: true, assignment: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Update the authenticated user's profile fields (never role). */
export async function updateMyProfile(input: {
  full_name?: string | null;
  phone_number?: string | null;
  preferred_language?: string | null;
}): Promise<{ ok: true } | { ok: false; reason: string }> {
  try {
    const response = await fetch(`${API_BASE_URL}/profiles/me`, {
      method: "PATCH",
      headers: await authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    return { ok: true };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Update the authenticated vendor's business profile. */
export async function updateMyVendor(input: {
  business_name?: string;
  business_phone?: string | null;
  business_email?: string | null;
  business_address?: string | null;
  default_language?: string;
}): Promise<{ ok: true; vendor: AuthMe["vendor"] } | { ok: false; reason: string }> {
  try {
    const response = await fetch(`${API_BASE_URL}/vendors/me`, {
      method: "PATCH",
      headers: await authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: NonNullable<AuthMe["vendor"]> }>(response);
    return { ok: true, vendor: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Update order_reference or delivery_notes on an active delivery. */
export async function updateDelivery(
  deliveryId: string,
  input: { order_reference?: string | null; delivery_notes?: string | null },
): Promise<{ ok: true; delivery: DeliverySummary } | { ok: false; reason: string }> {
  try {
    const response = await fetch(`${API_BASE_URL}/deliveries/${encodeURIComponent(deliveryId)}`, {
      method: "PATCH",
      headers: await authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(input),
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: DeliverySummary }>(response);
    return { ok: true, delivery: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Cancel an eligible delivery (awaiting_address, address_confirmed, or assigned). */
export async function cancelDelivery(
  deliveryId: string,
  reason?: string | null,
): Promise<{ ok: true; delivery: DeliverySummary } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/deliveries/${encodeURIComponent(deliveryId)}/cancel`,
      {
        method: "POST",
        headers: await authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(reason ? { reason } : {}),
        signal: AbortSignal.timeout(10000),
      },
    );
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: DeliverySummary }>(response);
    return { ok: true, delivery: body.data };
  } catch (error) {
    const err = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason: err };
  }
}

export type VerificationHistoryItem = {
  id: string;
  delivery_id: string;
  delivery_reference: string;
  customer_name: string;
  original_description: string;
  verification_status: string;
  session_status: string;
  verification_method: string;
  token_prefix: string;
  customer_confirmed: boolean;
  confirmed_by_channel: string | null;
  confirmed_at: string | null;
  expires_at: string;
  revoked_at: string | null;
  created_at: string;
};

/** Session-by-session verification attempt log for the signed-in vendor. */
export async function fetchVerificationHistory(): Promise<
  { ok: true; items: VerificationHistoryItem[] } | { ok: false; reason: string }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/verification/history?limit=50`, {
      headers: await authHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: { items: VerificationHistoryItem[] } }>(response);
    return { ok: true, items: body.data.items };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Escalate an unresolved verification session to needs_review. */
export async function escalateVerificationSession(
  sessionId: string,
): Promise<{ ok: true } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/verification/sessions/${encodeURIComponent(sessionId)}/escalate`,
      {
        method: "POST",
        headers: await authHeaders(),
        signal: AbortSignal.timeout(10000),
      },
    );
    if (!response.ok) return { ok: false, reason: await readError(response) };
    return { ok: true };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

export type NotificationItem = {
  id: string;
  delivery_id: string | null;
  title: string;
  message: string;
  notification_type: string | null;
  is_read: boolean;
  created_at: string;
};

/** Fetch the signed-in user's notifications and unread count. */
export async function fetchNotifications(): Promise<
  { ok: true; items: NotificationItem[]; unreadCount: number } | { ok: false; reason: string }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/notifications?limit=20`, {
      headers: await authHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(8000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{
      data: { items: NotificationItem[]; unread_count: number };
    }>(response);
    return { ok: true, items: body.data.items, unreadCount: body.data.unread_count };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

/** Mark one notification as read. */
export async function markNotificationRead(
  notificationId: string,
): Promise<{ ok: true } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/notifications/${encodeURIComponent(notificationId)}/read`,
      {
        method: "PATCH",
        headers: await authHeaders(),
        signal: AbortSignal.timeout(8000),
      },
    );
    if (!response.ok) return { ok: false, reason: await readError(response) };
    return { ok: true };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

export type AdminVendorItem = {
  id: string;
  profile_id: string;
  business_name: string;
  business_phone: string | null;
  business_email: string | null;
  default_language: string;
  is_active: boolean;
  owner_name: string | null;
  created_at: string;
};

export type AuditLogItem = {
  id: string;
  actor_id: string | null;
  actor_role: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
};

export type AdminOverview = {
  total_vendors: number;
  active_vendors: number;
  total_riders: number;
  available_riders: number;
  total_deliveries: number;
  confirmed_deliveries: number;
  recent_audit_logs: AuditLogItem[];
};

export async function fetchAdminOverview(): Promise<
  { ok: true; overview: AdminOverview } | { ok: false; reason: string }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/admin/overview`, {
      headers: await authHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: AdminOverview }>(response);
    return { ok: true, overview: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

export async function fetchAdminVendors(): Promise<
  { ok: true; items: AdminVendorItem[] } | { ok: false; reason: string }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/admin/vendors?limit=50`, {
      headers: await authHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: { items: AdminVendorItem[] } }>(response);
    return { ok: true, items: body.data.items };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

export async function setAdminVendorStatus(
  vendorId: string,
  isActive: boolean,
): Promise<{ ok: true; vendor: AdminVendorItem } | { ok: false; reason: string }> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/admin/vendors/${encodeURIComponent(vendorId)}/status`,
      {
        method: "PATCH",
        headers: await authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ is_active: isActive }),
        signal: AbortSignal.timeout(10000),
      },
    );
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: AdminVendorItem }>(response);
    return { ok: true, vendor: body.data };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

export async function fetchAdminRiders(): Promise<
  { ok: true; items: RiderProfile[] } | { ok: false; reason: string }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/admin/riders?limit=50`, {
      headers: await authHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: { items: RiderProfile[] } }>(response);
    return { ok: true, items: body.data.items };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}

export async function fetchAdminAuditLogs(): Promise<
  { ok: true; items: AuditLogItem[] } | { ok: false; reason: string }
> {
  try {
    const response = await fetch(`${API_BASE_URL}/admin/audit-logs?limit=50`, {
      headers: await authHeaders(),
      cache: "no-store",
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) return { ok: false, reason: await readError(response) };
    const body = await readJson<{ data: { items: AuditLogItem[] } }>(response);
    return { ok: true, items: body.data.items };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason };
  }
}
