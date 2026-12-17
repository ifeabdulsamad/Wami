# WÁMI AI
# DATABASE SCHEMA AND DATA ARCHITECTURE

**Document ID:** WAMI-DB-004  
**Version:** 1.0  
**Status:** Initial technical specification

---

# 1. Purpose

This document defines the database architecture for Wámi AI.

The database must support:

1. User authentication and profiles.
2. Vendor accounts.
3. Rider accounts.
4. Delivery management.
5. Customer information.
6. Address intelligence.
7. Location verification.
8. AI conversations.
9. AI messages and tool execution.
10. Voice call records.
11. Notifications.
12. System activity and audit history.

The database must preserve the difference between an address extracted by AI, a location returned by a mapping provider and a destination explicitly confirmed by the customer.

# 2. Database Architecture Principles

The database will use PostgreSQL through Supabase.

The following principles are mandatory:

- Relational data modelling.
- UUID primary keys.
- Foreign key constraints.
- Appropriate database indexes.
- Row Level Security.
- Timestamp tracking.
- Soft deletion where necessary.
- Data validation.
- Secure handling of customer information.
- Migration based schema management.

FastAPI will control sensitive business operations.

Supabase will provide authentication, PostgreSQL and Realtime functionality.

# 3. Entity Relationship Overview

```text
AUTH USERS
    |
    v
PROFILES
    |
    +---------- VENDORS
    |
    +---------- RIDERS

VENDORS
    |
    v
DELIVERIES
    |
    +---------- CUSTOMERS
    |
    +---------- ADDRESSES
    |                |
    |                +---- ADDRESS LANDMARKS
    |                |
    |                +---- LOCATION CANDIDATES
    |                |
    |                +---- VERIFICATION SESSIONS
    |
    +---------- RIDER ASSIGNMENTS
    |
    +---------- CONVERSATIONS
    |                |
    |                +---- MESSAGES
    |                |
    |                +---- AI EVENTS
    |
    +---------- VOICE CALLS
    |
    +---------- NOTIFICATIONS
```

# 4. Database Tables

## 4.1 profiles

Purpose: Store application identity information associated with Supabase Auth users.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key and auth.users reference |
| full_name | TEXT | User's name |
| email | TEXT | Email address |
| phone_number | TEXT | Phone number |
| role | TEXT | vendor, rider, admin |
| preferred_language | TEXT | en, yo, pcm, ha |
| avatar_url | TEXT | Profile image |
| is_active | BOOLEAN | Account status |
| created_at | TIMESTAMPTZ | Creation time |
| updated_at | TIMESTAMPTZ | Last update |

Constraints:

- id references auth.users(id).
- Role must belong to the approved role list.
- Preferred language must belong to the supported language list.

## 4.2 vendors

Purpose: Store business information.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| profile_id | UUID | Owner profile |
| business_name | TEXT | Business name |
| business_phone | TEXT | Business phone |
| business_email | TEXT | Business email |
| business_address | TEXT | Business address |
| is_active | BOOLEAN | Business status |
| created_at | TIMESTAMPTZ | Creation time |
| updated_at | TIMESTAMPTZ | Last update |

A vendor profile belongs to an authenticated vendor account.

## 4.3 riders

Purpose: Store delivery rider information.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| profile_id | UUID | Associated user |
| vehicle_type | TEXT | Motorcycle, bicycle, car |
| vehicle_registration | TEXT | Vehicle registration |
| availability_status | TEXT | Available, busy, offline |
| is_active | BOOLEAN | Account status |
| created_at | TIMESTAMPTZ | Creation time |
| updated_at | TIMESTAMPTZ | Last update |

## 4.4 customers

Purpose: Store customer information associated with deliveries.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| full_name | TEXT | Customer name |
| phone_number | TEXT | Customer phone |
| preferred_language | TEXT | Preferred language |
| created_at | TIMESTAMPTZ | Creation time |
| updated_at | TIMESTAMPTZ | Last update |

Customer records must be protected because they contain personally identifiable information.

For the MVP, customer records should be scoped to the vendor's delivery operations rather than treated as globally accessible contacts.

## 4.5 deliveries

Purpose: Manage delivery records.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| reference | TEXT | Unique delivery reference |
| vendor_id | UUID | Vendor |
| customer_id | UUID | Customer |
| address_id | UUID | Destination address |
| rider_id | UUID | Assigned rider |
| status | TEXT | Delivery status |
| delivery_notes | TEXT | Additional instructions |
| created_at | TIMESTAMPTZ | Creation time |
| updated_at | TIMESTAMPTZ | Last update |
| completed_at | TIMESTAMPTZ | Completion time |

Initial delivery statuses:

- pending
- awaiting_address
- address_confirmed
- assigned
- picked_up
- in_transit
- delivered
- cancelled
- failed

Status transitions must be enforced by backend business logic.

## 4.6 addresses

Purpose: Store structured address information.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| customer_id | UUID | Customer |
| original_description | TEXT | Original customer description |
| country | TEXT | Country |
| state | TEXT | State |
| city | TEXT | City |
| neighbourhood | TEXT | Neighbourhood |
| street | TEXT | Street |
| house_number | TEXT | House number |
| latitude | DOUBLE PRECISION | Confirmed latitude |
| longitude | DOUBLE PRECISION | Confirmed longitude |
| verification_status | TEXT | Verification status |
| source | TEXT | Location source |
| created_at | TIMESTAMPTZ | Creation time |
| updated_at | TIMESTAMPTZ | Last update |

Important:

Latitude and longitude must remain NULL until supported by legitimate location evidence.

The original customer description must never be overwritten by AI extraction.

## 4.7 address_landmarks

Purpose: Store landmarks identified during address extraction.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| address_id | UUID | Associated address |
| landmark_name | TEXT | Landmark |
| landmark_type | TEXT | Business, junction, school, etc. |
| relationship | TEXT | Behind, opposite, beside, near |
| source | TEXT | Customer or AI |
| confidence | NUMERIC | Extraction confidence |
| created_at | TIMESTAMPTZ | Creation time |

A single address may have multiple landmarks.

## 4.8 location_candidates

Purpose: Store geographic candidates returned by mapping services.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| address_id | UUID | Associated address |
| provider | TEXT | Mapping provider |
| provider_place_id | TEXT | External place identifier |
| formatted_address | TEXT | Candidate address |
| latitude | DOUBLE PRECISION | Candidate latitude |
| longitude | DOUBLE PRECISION | Candidate longitude |
| match_score | NUMERIC | Internal match score |
| selected_by_customer | BOOLEAN | Customer selection |
| created_at | TIMESTAMPTZ | Creation time |

Mapping candidates must never automatically become verified addresses.

## 4.9 verification_sessions

Purpose: Manage the address verification workflow.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| delivery_id | UUID | Associated delivery |
| address_id | UUID | Address being verified |
| session_status | TEXT | Current state |
| verification_method | TEXT | Call, web, GPS |
| customer_confirmed | BOOLEAN | Explicit confirmation |
| confirmed_at | TIMESTAMPTZ | Confirmation timestamp |
| expires_at | TIMESTAMPTZ | Session expiration |
| created_at | TIMESTAMPTZ | Creation time |
| updated_at | TIMESTAMPTZ | Last update |

Verification statuses:

- pending
- collecting_information
- awaiting_gps
- awaiting_confirmation
- confirmed
- rejected
- expired
- escalated
- failed

A verified address must have a corresponding successful verification record.

## 4.10 conversations

Purpose: Store AI conversation sessions.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| delivery_id | UUID | Related delivery |
| customer_id | UUID | Customer |
| verification_session_id | UUID | Verification session |
| channel | TEXT | Voice, web, SMS |
| language | TEXT | Conversation language |
| current_state | TEXT | Conversation state |
| status | TEXT | Active, completed, failed |
| started_at | TIMESTAMPTZ | Start time |
| ended_at | TIMESTAMPTZ | End time |
| created_at | TIMESTAMPTZ | Creation time |

## 4.11 messages

Purpose: Store individual conversation messages.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| conversation_id | UUID | Conversation |
| sender | TEXT | Customer, assistant, system |
| content | TEXT | Message content |
| language | TEXT | Message language |
| input_type | TEXT | Text or speech transcription |
| created_at | TIMESTAMPTZ | Creation time |

Voice recordings should not automatically be stored indefinitely. If recording is required, obtain appropriate consent and define retention rules.

## 4.12 ai_events

Purpose: Maintain an auditable history of AI operations.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| conversation_id | UUID | Conversation |
| event_type | TEXT | Extraction, tool call, decision |
| provider | TEXT | Awaari |
| model | TEXT | Actual model identifier |
| input_summary | JSONB | Sanitised input |
| output_data | JSONB | Structured output |
| latency_ms | INTEGER | Processing time |
| token_usage | JSONB | Usage metadata |
| success | BOOLEAN | Operation status |
| created_at | TIMESTAMPTZ | Creation time |

Do not store API keys, unnecessary personal information or unrestricted internal reasoning.

## 4.13 voice_calls

Purpose: Track phone communication sessions.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| conversation_id | UUID | Associated conversation |
| provider | TEXT | Telephony provider |
| provider_call_id | TEXT | External call identifier |
| phone_number | TEXT | Customer number |
| call_status | TEXT | Call status |
| duration_seconds | INTEGER | Duration |
| started_at | TIMESTAMPTZ | Start time |
| ended_at | TIMESTAMPTZ | End time |
| created_at | TIMESTAMPTZ | Creation time |

## 4.14 notifications

Purpose: Store application notifications.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| profile_id | UUID | Recipient |
| delivery_id | UUID | Related delivery |
| title | TEXT | Notification title |
| message | TEXT | Notification content |
| notification_type | TEXT | Notification category |
| is_read | BOOLEAN | Read status |
| created_at | TIMESTAMPTZ | Creation time |

## 4.15 audit_logs

Purpose: Maintain an audit trail for sensitive operations.

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| actor_id | UUID | User or system actor |
| action | TEXT | Action performed |
| entity_type | TEXT | Affected entity |
| entity_id | UUID | Affected record |
| metadata | JSONB | Sanitised metadata |
| created_at | TIMESTAMPTZ | Event time |

Audit records should be append only for application users.

# 5. Database Relationships

| Parent | Child | Relationship |
|---|---|---|
| profiles | vendors | One to one |
| profiles | riders | One to one |
| vendors | deliveries | One to many |
| customers | deliveries | One to many |
| deliveries | addresses | Many to one |
| addresses | address_landmarks | One to many |
| addresses | location_candidates | One to many |
| deliveries | verification_sessions | One to many |
| deliveries | conversations | One to many |
| conversations | messages | One to many |
| conversations | ai_events | One to many |
| conversations | voice_calls | One to many |
| profiles | notifications | One to many |

# 6. Security and Row Level Security

RLS must be enabled on all tables exposed through Supabase's Data API.

Access policies must enforce:

**Vendors**
- Access only their own vendor profile.
- Access only deliveries belonging to their business.
- Access customer information associated with their deliveries.

**Riders**
- Access their own rider profile.
- Access only assigned deliveries.
- Access only the destination information necessary for those deliveries.

**Customers**
- No unrestricted direct database access.
- Use secure, scoped verification sessions.

**Administrators**
- Access according to explicitly assigned administrative permissions.

**Backend**
- Use trusted server credentials only when required.
- Validate the authenticated actor.
- Enforce tenant ownership.
- Never assume that possession of a UUID grants permission.

The Supabase service role key must never be exposed in the browser.

# 7. Database Indexes

Recommended indexes:

- profiles.role
- vendors.profile_id
- riders.profile_id
- deliveries.vendor_id
- deliveries.customer_id
- deliveries.rider_id
- deliveries.status
- deliveries.reference
- addresses.customer_id
- verification_sessions.delivery_id
- verification_sessions.session_status
- conversations.delivery_id
- messages.conversation_id
- ai_events.conversation_id
- voice_calls.provider_call_id
- notifications.profile_id

Use a unique constraint for delivery references.

Use appropriate composite indexes for common vendor and rider dashboard queries.

# 8. Database Migration Structure

All schema changes must be tracked through SQL migrations.

Suggested structure:

supabase/
    migrations/
        001_create_profiles.sql
        002_create_vendors.sql
        003_create_riders.sql
        004_create_customers.sql
        005_create_addresses.sql
        006_create_deliveries.sql
        007_create_landmarks.sql
        008_create_location_candidates.sql
        009_create_verification_sessions.sql
        010_create_conversations.sql
        011_create_messages.sql
        012_create_ai_events.sql
        013_create_voice_calls.sql
        014_create_notifications.sql
        015_create_audit_logs.sql
        016_create_indexes.sql
        017_enable_rls.sql
        018_create_policies.sql

The actual migration sequence should respect foreign key dependencies.

# 9. Data Retention and Privacy

Wámi handles sensitive customer information.

The system must establish retention rules for:

- Customer phone numbers.
- Customer location coordinates.
- Conversation transcripts.
- Voice recordings.
- AI operation logs.
- Verification history.

Collect only information needed for delivery operations.

Restrict access to sensitive records.

Provide appropriate deletion and retention workflows subject to legitimate business and legal requirements.

# 10. Database Acceptance Criteria

The database is ready for MVP implementation when:

1. All primary tables are created.
2. Foreign key relationships are valid.
3. Delivery references are unique.
4. User roles are enforced.
5. RLS policies are tested.
6. Vendor and rider access boundaries work.
7. Customer records are protected.
8. Address records preserve original descriptions.
9. Location candidates are separate from verified locations.
10. Verification history is maintained.
11. Conversation messages are stored correctly.
12. AI events can be audited.
13. Voice calls can be associated with conversations.
14. Database migrations are reproducible.
15. Sensitive data retention rules are documented.

---

# FINAL DATABASE PRINCIPLE

The Wámi AI database must preserve the difference between what a customer said, what the AI understood, what a mapping provider found and what the customer actually confirmed.

These four things must never be treated as interchangeable.

**Wámi AI: Every location deserves to be understood correctly.**