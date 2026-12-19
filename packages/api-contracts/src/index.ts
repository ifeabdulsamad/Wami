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

/**
 * Section 4 enum types that mirror the migration. Kept here so the frontend never
 * invents a value that the database would reject.
 */
export const USER_ROLES = ["vendor", "rider", "admin"] as const;
export type UserRole = (typeof USER_ROLES)[number];

export const CONVERSATION_CHANNELS = ["voice", "web", "sms"] as const;
export type ConversationChannel = (typeof CONVERSATION_CHANNELS)[number];

export const CONVERSATION_STATUSES = ["active", "completed", "failed"] as const;
export type ConversationStatus = (typeof CONVERSATION_STATUSES)[number];

export const MESSAGE_SENDERS = ["customer", "assistant", "system"] as const;
export type MessageSender = (typeof MESSAGE_SENDERS)[number];

export const MESSAGE_INPUT_TYPES = ["text", "speech_transcription", "dtmf"] as const;
export type MessageInputType = (typeof MESSAGE_INPUT_TYPES)[number];

export const VERIFICATION_METHODS = ["voice", "web", "voice_and_web", "gps"] as const;
export type VerificationMethod = (typeof VERIFICATION_METHODS)[number];

export const ADDRESS_SOURCES = [
  "customer_text",
  "google_place_id",
  "customer_gps",
  "geocoder",
] as const;
export type AddressSource = (typeof ADDRESS_SOURCES)[number];

export const PRECISION_TYPES = ["rooftop", "street", "neighbourhood", "gps", "unknown"] as const;
export type PrecisionType = (typeof PRECISION_TYPES)[number];

export const LANDMARK_SOURCES = ["customer", "ai"] as const;
export type LandmarkSource = (typeof LANDMARK_SOURCES)[number];

export const CANDIDATE_SOURCE_TYPES = ["geocoder", "customer_gps"] as const;
export type CandidateSourceType = (typeof CANDIDATE_SOURCE_TYPES)[number];

export const RIDER_AVAILABILITY = ["available", "busy", "offline"] as const;
export type RiderAvailability = (typeof RIDER_AVAILABILITY)[number];

export const ASSIGNMENT_STATUSES = ["active", "reassigned", "unassigned"] as const;
export type AssignmentStatus = (typeof ASSIGNMENT_STATUSES)[number];

/** Proposed vocabulary for the voice phase, not yet approved (ADR-008 D-11). */
export const CALL_STATUSES = [
  "initiated",
  "ringing",
  "answered",
  "completed",
  "failed",
  "no_answer",
  "busy",
  "incomplete",
] as const;
export type CallStatus = (typeof CALL_STATUSES)[number];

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
