/**
 * Supabase Auth session handling for the browser.
 *
 * GoTrue is called directly over fetch instead of pulling in @supabase/supabase-js: this app
 * needs four calls (sign up, sign in, refresh, sign out), and the installed package tree is
 * already large on a slow network. The session lives in localStorage and the access token is
 * attached to API requests as `Authorization: Bearer`. No service role key or server secret
 * ever reaches this file; only the public anon/publishable key is read.
 */

const STORAGE_KEY = "wami.auth.session.v1";
const REFRESH_MARGIN_MS = 60_000;

export type AuthUser = {
  id: string;
  email?: string;
  user_metadata?: { full_name?: string };
};

export type AuthSession = {
  access_token: string;
  refresh_token: string;
  /** Epoch milliseconds when the access token stops being valid. */
  expires_at: number;
  user: AuthUser;
};

type GoTrueSession = {
  access_token?: string;
  refresh_token?: string;
  expires_in?: number;
  user?: AuthUser;
  error?: string;
  error_description?: string;
  msg?: string;
  message?: string;
};

const SUPABASE_URL = (process.env.NEXT_PUBLIC_SUPABASE_URL ?? "").replace(/\/+$/, "");
const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "";

/** True when both public Supabase settings are present in the browser bundle. */
export function isAuthConfigured(): boolean {
  return Boolean(SUPABASE_URL && SUPABASE_ANON_KEY);
}

function storage(): Storage | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function getStoredSession(): AuthSession | null {
  const store = storage();
  if (!store) return null;
  const raw = store.getItem(STORAGE_KEY);
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as AuthSession;
    if (!parsed?.access_token || !parsed?.refresh_token || !parsed?.user?.id) return null;
    return parsed;
  } catch {
    return null;
  }
}

function saveSession(session: AuthSession): void {
  storage()?.setItem(STORAGE_KEY, JSON.stringify(session));
}

export function clearSession(): void {
  storage()?.removeItem(STORAGE_KEY);
}

function toSession(payload: GoTrueSession): AuthSession | null {
  if (!payload.access_token || !payload.refresh_token || !payload.user?.id) return null;
  const expiresIn = typeof payload.expires_in === "number" ? payload.expires_in : 3600;
  return {
    access_token: payload.access_token,
    refresh_token: payload.refresh_token,
    expires_at: Date.now() + expiresIn * 1000,
    user: payload.user,
  };
}

function describeError(payload: GoTrueSession, fallback: string): string {
  const raw = payload.error_description ?? payload.msg ?? payload.message ?? payload.error ?? "";
  const text = String(raw).toLowerCase();
  if (text.includes("invalid login credentials")) return "Email or password is incorrect.";
  if (text.includes("email not confirmed")) {
    return "Confirm your email address first, then sign in.";
  }
  if (text.includes("already registered") || text.includes("already exists")) {
    return "That email already has an account. Sign in instead.";
  }
  if (text.includes("password")) return raw || fallback;
  return raw ? String(raw) : fallback;
}

async function gotrue(
  path: string,
  init: { method: "POST"; body?: unknown; accessToken?: string },
): Promise<{ status: number; payload: GoTrueSession }> {
  const headers: Record<string, string> = {
    apikey: SUPABASE_ANON_KEY,
    "Content-Type": "application/json",
  };
  if (init.accessToken) headers.Authorization = `Bearer ${init.accessToken}`;

  const response = await fetch(`${SUPABASE_URL}${path}`, {
    method: init.method,
    headers,
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
    signal: AbortSignal.timeout(12000),
  });
  let payload: GoTrueSession = {};
  try {
    payload = (await response.json()) as GoTrueSession;
  } catch {
    payload = {};
  }
  return { status: response.status, payload };
}

export type SignInResult =
  | { ok: true; session: AuthSession }
  | { ok: false; reason: string };

export async function signInWithPassword(email: string, password: string): Promise<SignInResult> {
  if (!isAuthConfigured()) {
    return {
      ok: false,
      reason: "Sign in is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY.",
    };
  }
  try {
    const { status, payload } = await gotrue("/auth/v1/token?grant_type=password", {
      method: "POST",
      body: { email: email.trim(), password },
    });
    if (status !== 200) {
      return { ok: false, reason: describeError(payload, `Sign in failed (HTTP ${status}).`) };
    }
    const session = toSession(payload);
    if (!session) return { ok: false, reason: "Sign in succeeded but no session was returned." };
    saveSession(session);
    return { ok: true, session };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason: `Could not reach the sign in service: ${reason}` };
  }
}

export type SignUpResult =
  | { ok: true; session: AuthSession | null; needsEmailConfirmation: boolean }
  | { ok: false; reason: string };

export async function signUpWithPassword(
  email: string,
  password: string,
  fullName: string,
): Promise<SignUpResult> {
  if (!isAuthConfigured()) {
    return {
      ok: false,
      reason: "Sign up is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY.",
    };
  }
  try {
    const { status, payload } = await gotrue("/auth/v1/signup", {
      method: "POST",
      body: { email: email.trim(), password, data: { full_name: fullName.trim() } },
    });
    if (status < 200 || status >= 300) {
      return { ok: false, reason: describeError(payload, `Sign up failed (HTTP ${status}).`) };
    }
    const session = toSession(payload);
    if (session) saveSession(session);
    // With "Confirm email" on, Supabase returns the user only and no session.
    return { ok: true, session, needsEmailConfirmation: session === null };
  } catch (error) {
    const reason = error instanceof Error ? error.message : "Unknown network error";
    return { ok: false, reason: `Could not reach the sign up service: ${reason}` };
  }
}

async function refreshSession(current: AuthSession): Promise<AuthSession | null> {
  try {
    const { status, payload } = await gotrue("/auth/v1/token?grant_type=refresh_token", {
      method: "POST",
      body: { refresh_token: current.refresh_token },
    });
    if (status !== 200) {
      clearSession();
      return null;
    }
    // A refresh response may omit the user record; keep the one we already had.
    const next = toSession({ ...payload, user: payload.user ?? current.user });
    if (!next) {
      clearSession();
      return null;
    }
    saveSession(next);
    return next;
  } catch {
    // Network trouble is not proof that the session is dead. Keep it and let the caller retry.
    return null;
  }
}

/** Return a usable access token, refreshing it when it is about to expire. */
export async function getAccessToken(): Promise<string | null> {
  const session = getStoredSession();
  if (!session) return null;
  if (session.expires_at - REFRESH_MARGIN_MS > Date.now()) return session.access_token;
  const refreshed = await refreshSession(session);
  return refreshed?.access_token ?? null;
}

/** Sign out: revoke the session at GoTrue (best effort) and always clear the local copy. */
export async function signOut(): Promise<void> {
  const session = getStoredSession();
  clearSession();
  if (!session || !isAuthConfigured()) return;
  try {
    await gotrue("/auth/v1/logout", { method: "POST", accessToken: session.access_token });
  } catch {
    // The local session is gone either way. GoTrue expiry cleans up a revoke that failed.
  }
}
