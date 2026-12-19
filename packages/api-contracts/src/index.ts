/**
 * Shared API contracts for Wami AI.
 *
 * Source of truth: Docs/SPECIFICATION_RECONCILIATION.md sections 3, 4 and 5.
 * These types mirror the FastAPI response models. Keep both sides in sync.
 */

export const API_V1_PREFIX = "/api/v1" as const;

/** Standard success envelope. */
export interface ApiSuccess<T> {
  success: true;
  message: string;
  data: T;
  meta: Record<string, unknown> | null;
}

/** Standard error envelope. */
export interface ApiFailure {
  success: false;
  message: string;
  error: {
    code: string;
    details?: unknown;
  };
}

export type ApiEnvelope<T> = ApiSuccess<T> | ApiFailure;

export function isApiSuccess<T>(payload: ApiEnvelope<T>): payload is ApiSuccess<T> {
  return payload.success === true;
}

/** Supported language codes. */
export const SUPPORTED_LANGUAGES = ["en", "yo", "pcm", "ha"] as const;
export type SupportedLanguage = (typeof SUPPORTED_LANGUAGES)[number];

/** Reconciled verification_status values. */
export const VERIFICATION_STATUSES = [
  "pending",
  "in_progress",
  "candidate_found",
  "awaiting_confirmation",
  "confirmed",
  "needs_review",
  "failed",
] as const;
export type VerificationStatus = (typeof VERIFICATION_STATUSES)[number];

/** Reconciled verification_sessions.session_status values. */
export const SESSION_STATUSES = [
  "pending",
  "collecting_information",
  "awaiting_gps",
  "awaiting_confirmation",
  "confirmed",
  "rejected",
  "expired",
  "escalated",
  "failed",
] as const;
export type SessionStatus = (typeof SESSION_STATUSES)[number];

/** Reconciled deliveries.status values. */
export const DELIVERY_STATUSES = [
  "awaiting_address",
  "address_confirmed",
  "assigned",
  "picked_up",
  "in_transit",
  "arrived",
  "delivered",
  "delivery_failed",
  "cancelled",
] as const;
export type DeliveryStatus = (typeof DELIVERY_STATUSES)[number];

/** conversations.current_state values. */
export const CONVERSATION_STATES = [
  "INITIALIZED",
  "GREETING",
  "LANGUAGE_SELECTION",
  "COLLECTING_ADDRESS",
  "EXTRACTING",
  "NEEDS_CLARIFICATION",
  "SEARCHING_LOCATION",
  "AWAITING_GPS",
  "AWAITING_CONFIRMATION",
  "VERIFIED",
  "ESCALATED",
  "COMPLETED",
  "FAILED",
] as const;
export type ConversationState = (typeof CONVERSATION_STATES)[number];

/** GET /api/v1/health payload data. */
export interface HealthData {
  status: "ok" | "degraded";
  service: string;
  version: string;
  environment: string;
  timestamp: string;
  dependencies: {
    database: "ready" | "not_configured" | "unavailable";
  };
}

export type HealthResponse = ApiEnvelope<HealthData>;
