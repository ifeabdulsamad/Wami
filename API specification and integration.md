# WÁMI AI
# API SPECIFICATION AND INTEGRATION CONTRACTS

**Document ID:** WAMI-API-005  
**Version:** 1.0  
**Status:** Initial technical specification

---

# 1. Purpose

This document defines the API contracts that connect the different components of Wámi AI.

The API layer is responsible for receiving requests, validating information, executing business logic and returning consistent responses.

The system must support:

1. User authentication and profiles.
2. Vendor management.
3. Delivery creation and management.
4. Customer address collection.
5. AI-powered address interpretation.
6. Multilingual conversations.
7. Location search.
8. Address verification.
9. Voice call initiation and management.
10. Rider coordination.
11. Notifications.
12. Administrative operations.

# 2. API Architecture

The application will use a REST API architecture.

The Next.js frontend communicates with FastAPI.

FastAPI handles business logic, authentication verification, AI orchestration and database operations.

Supabase provides PostgreSQL, authentication and optional realtime functionality.

External integrations are accessed through backend adapters.

```text
             NEXT.JS FRONTEND
                    |
                    v
               FASTAPI API
                    |
          +---------+----------+
          |         |          |
          v         v          v
       AUTH      BUSINESS    AI ORCHESTRATOR
       LAYER      LOGIC          |
          |         |            |
          |         |      LLM PROVIDER
          |         |            |
          |         |      SPEECH SERVICES
          |         |
          +---------+------------+
                    |
                    v
              DATA ACCESS
                    |
                    v
             SUPABASE POSTGRES
                    |
          +---------+----------+
          |         |          |
          v         v          v
       DATABASE  REALTIME   STORAGE
```

# 3. API Conventions

## 3.1 Base URL

Development:

`http://localhost:8000/api/v1`

Production:

`https://api.your-domain.com/api/v1`

The production domain will be configured during deployment.

## 3.2 Request format

All normal API requests should use JSON.

Content type:

`application/json`

## 3.3 Authentication

Authenticated requests must include:

`Authorization: Bearer <access_token>`

The backend must validate the Supabase access token and identify the authenticated user.

Supabase Auth will handle identity authentication.

FastAPI will enforce application-level authorization.

## 3.4 Standard response format

Successful response:

```json
{
  "success": true,
  "message": "Operation completed successfully",
  "data": {},
  "meta": null
}
```

Error response:

```json
{
  "success": false,
  "message": "The requested resource was not found",
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "details": null
  }
}
```

All endpoints should follow the same response convention unless an external protocol requires a different format.

# 4. API Endpoint Structure

The initial endpoint groups are:

| Module | Prefix |
|---|---|
| Authentication | /auth |
| Profiles | /profiles |
| Vendors | /vendors |
| Customers | /customers |
| Deliveries | /deliveries |
| Addresses | /addresses |
| AI conversations | /conversations |
| Location | /locations |
| Verification | /verification |
| Voice | /voice |
| Riders | /riders |
| Notifications | /notifications |
| Administration | /admin |

# 5. Authentication API

Authentication will primarily use Supabase Auth.

FastAPI will validate the user's access token before protected operations.

## Endpoints

### GET /auth/me

Returns the authenticated user's profile.

Response:

```json
{
  "success": true,
  "data": {
    "id": "uuid",
    "full_name": "John Doe",
    "email": "john@example.com",
    "role": "vendor",
    "preferred_language": "en"
  }
}
```

### PATCH /profiles/me

Updates the current user's profile.

Request:

```json
{
  "full_name": "John Doe",
  "preferred_language": "pcm"
}
```

Allowed language codes:

- en: English
- yo: Yoruba
- pcm: Nigerian Pidgin
- ha: Hausa

Users must not be able to change their own role through this endpoint.

# 6. Vendor API

## POST /vendors

Creates a vendor profile.

Request:

```json
{
  "business_name": "LUIPHYX Stores",
  "business_phone": "+2348000000000",
  "business_address": "Ilorin, Kwara State"
}
```

## GET /vendors/me

Returns the authenticated vendor's business profile.

## PATCH /vendors/me

Updates vendor information.

## GET /vendors/me/deliveries

Returns deliveries belonging to the authenticated vendor.

Supported query parameters:

- status
- search
- page
- limit
- created_after
- created_before

# 7. Customer API

## POST /customers

Creates a customer record.

Request:

```json
{
  "full_name": "Customer Name",
  "phone_number": "+2348000000000",
  "preferred_language": "yo"
}
```

## GET /customers/{customer_id}

Returns customer information after ownership verification.

## PATCH /customers/{customer_id}

Updates customer information.

Customer access must always be scoped to the authenticated vendor's permitted records.

# 8. Delivery API

## POST /deliveries

Creates a delivery.

Request:

```json
{
  "customer": {
    "full_name": "Customer Name",
    "phone_number": "+2348000000000",
    "preferred_language": "pcm"
  },
  "destination": {
    "original_description": "My house dey behind the old market for Tanke"
  },
  "delivery_notes": "Please call when you arrive"
}
```

Response:

```json
{
  "success": true,
  "message": "Delivery created",
  "data": {
    "id": "delivery-uuid",
    "reference": "WAMI-2026-00001",
    "status": "awaiting_address",
    "address_verification_required": true
  }
}
```

## GET /deliveries/{delivery_id}

Returns delivery information.

## PATCH /deliveries/{delivery_id}

Updates permitted delivery information.

## POST /deliveries/{delivery_id}/cancel

Cancels an eligible delivery.

## GET /deliveries

Returns deliveries visible to the authenticated user.

Pagination is required.

# 9. Address Intelligence API

This is one of the most important parts of Wámi AI.

## POST /addresses/extract

Submits a location description for AI interpretation.

Request:

```json
{
  "conversation_id": "conversation-uuid",
  "message": "My house dey behind the filling station for Tanke",
  "language": "pcm"
}
```

Response:

```json
{
  "success": true,
  "data": {
    "extraction_id": "uuid",
    "language": "pcm",
    "structured_address": {
      "state": "Kwara",
      "city": "Ilorin",
      "neighbourhood": "Tanke",
      "street": null,
      "landmarks": [
        {
          "name": "Filling station",
          "relationship": "behind"
        }
      ]
    },
    "missing_information": [
      "Specific filling station",
      "Exact destination"
    ],
    "requires_clarification": true
  }
}
```

The extraction result is an interpretation, not a verified address.

## POST /addresses/{address_id}/update

Updates extracted address information.

## GET /addresses/{address_id}

Returns address details.

## GET /addresses/{address_id}/landmarks

Returns extracted landmarks.

# 10. AI Conversation API

The conversation API manages the interaction between customers and Wámi AI.

## POST /conversations

Creates a conversation.

Request:

```json
{
  "delivery_id": "delivery-uuid",
  "channel": "voice",
  "language": "pcm"
}
```

Response:

```json
{
  "success": true,
  "data": {
    "conversation_id": "conversation-uuid",
    "status": "active",
    "current_state": "initialized"
  }
}
```

## POST /conversations/{conversation_id}/messages

Sends a customer message to Wámi AI.

Request:

```json
{
  "content": "My house dey close to the pharmacy",
  "input_type": "text"
}
```

Response:

```json
{
  "success": true,
  "data": {
    "message_id": "uuid",
    "assistant_response": "Which side of the pharmacy is your house?",
    "language": "pcm",
    "current_state": "needs_clarification",
    "conversation_complete": false
  }
}
```

## GET /conversations/{conversation_id}

Returns conversation information.

## GET /conversations/{conversation_id}/messages

Returns conversation messages.

## POST /conversations/{conversation_id}/end

Ends an active conversation.

The backend must verify that the authenticated user has permission to access the conversation.

# 11. Location API

This API connects address intelligence to geographic search.

## POST /locations/search

Searches for possible geographic matches.

Request:

```json
{
  "address_id": "address-uuid",
  "neighbourhood": "Tanke",
  "city": "Ilorin",
  "landmarks": [
    "Filling station"
  ]
}
```

Response:

```json
{
  "success": true,
  "data": {
    "candidates": [
      {
        "candidate_id": "uuid",
        "formatted_address": "Example location, Tanke, Ilorin",
        "latitude": 8.0,
        "longitude": 4.5,
        "provider": "configured_mapping_provider"
      }
    ],
    "requires_customer_confirmation": true
  }
}
```

Coordinates above are illustrative and must not be treated as an actual location result.

## GET /locations/candidates/{candidate_id}

Returns candidate information.

## POST /locations/gps

Receives customer-provided GPS coordinates.

Request:

```json
{
  "verification_session_id": "uuid",
  "latitude": 8.0,
  "longitude": 4.5,
  "accuracy_meters": 15
}
```

The backend must validate coordinate ranges and associate the GPS submission with the correct verification session.

GPS permission must be explicitly requested from the customer.

# 12. Verification API

## POST /verification/sessions

Creates a verification session.

Request:

```json
{
  "delivery_id": "delivery-uuid",
  "address_id": "address-uuid",
  "method": "voice"
}
```

## GET /verification/sessions/{session_id}

Returns verification status.

## POST /verification/sessions/{session_id}/confirm

Records customer confirmation.

Request:

```json
{
  "candidate_id": "candidate-uuid",
  "confirmation": true
}
```

The backend must validate:

1. The session is active.
2. The candidate belongs to the correct address.
3. The customer is authorised to confirm.
4. The confirmation is explicit.
5. The session has not expired.

## POST /verification/sessions/{session_id}/reject

Records rejection of a proposed destination.

## POST /verification/sessions/{session_id}/escalate

Escalates an unresolved verification session.

Only the backend can transition a location into the verified state after the required checks succeed.

# 13. Voice API

Voice calls will use a configurable telephony provider.

The application must not assume that the LLM provider also provides telephony.

## POST /voice/calls

Initiates an outbound call.

Request:

```json
{
  "delivery_id": "delivery-uuid",
  "customer_id": "customer-uuid",
  "conversation_id": "conversation-uuid",
  "language": "pcm"
}
```

Response:

```json
{
  "success": true,
  "data": {
    "call_id": "uuid",
    "status": "initiating"
  }
}
```

## GET /voice/calls/{call_id}

Returns call information.

## POST /voice/webhooks/{provider}

Receives call events from the telephony provider.

Possible events:

- call initiated
- call ringing
- call answered
- call completed
- call failed

Webhook requests must be authenticated or cryptographically verified according to the provider's official requirements.

Duplicate webhook events must not produce duplicate business operations.

# 14. Rider API

## GET /riders/me

Returns rider information.

## GET /riders/me/deliveries

Returns deliveries assigned to the authenticated rider.

## PATCH /riders/me/availability

Updates availability.

Request:

```json
{
  "availability_status": "available"
}
```

## GET /riders/deliveries/{delivery_id}

Returns an assigned delivery.

## POST /riders/deliveries/{delivery_id}/status

Updates delivery progress.

Request:

```json
{
  "status": "picked_up"
}
```

The backend must validate assignment ownership and allowed status transitions.

# 15. Notification API

## GET /notifications

Returns user notifications.

## PATCH /notifications/{notification_id}/read

Marks a notification as read.

## POST /notifications

Internal notification creation endpoint.

This endpoint must not be publicly accessible without authentication and authorisation.

# 16. Webhook Architecture

External services may need to notify Wámi about events.

Examples include:

- Telephony events.
- Payment events, if payments are introduced.
- Mapping service callbacks, if supported.
- Other asynchronous integrations.

Webhook requirements:

1. Verify signatures or provider authentication.
2. Validate event payloads.
3. Implement idempotency.
4. Store event processing results.
5. Reject invalid requests.
6. Prevent duplicate operations.
7. Log failures without exposing secrets.

# 17. Error Handling

The API must use consistent HTTP status codes.

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 202 | Request accepted for processing |
| 400 | Invalid request |
| 401 | Authentication required |
| 403 | Permission denied |
| 404 | Resource not found |
| 409 | Resource conflict |
| 422 | Validation failed |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 502 | External provider failure |
| 503 | Service unavailable |
| 504 | External service timeout |

Recommended error codes:

- INVALID_INPUT
- AUTHENTICATION_REQUIRED
- ACCESS_DENIED
- RESOURCE_NOT_FOUND
- ADDRESS_EXTRACTION_FAILED
- LOCATION_SEARCH_FAILED
- VERIFICATION_REQUIRED
- VERIFICATION_EXPIRED
- AI_PROVIDER_UNAVAILABLE
- VOICE_PROVIDER_UNAVAILABLE
- RATE_LIMIT_EXCEEDED
- INTERNAL_ERROR

# 18. Security Requirements

All protected endpoints must enforce authentication and authorisation.

Additional requirements:

- Validate request bodies using Pydantic.
- Enforce ownership checks.
- Apply request rate limits.
- Validate uploaded media.
- Verify webhooks.
- Avoid logging sensitive customer information.
- Keep service credentials server side.
- Apply CORS restrictions.
- Use HTTPS in production.
- Validate all external provider responses.
- Use idempotency keys for operations that must not execute twice.

# 19. Integration Contracts

Each external service must be accessed through an adapter.

Suggested structure:

integrations/
    llm/
        base.py
        providers/
    speech/
        base.py
        providers/
    telephony/
        base.py
        providers/
    maps/
        base.py
        providers/
    notifications/
        base.py
        providers/

The business logic must depend on internal interfaces rather than vendor-specific SDKs.

For example, the address intelligence service must not know which LLM provider generated the extraction.

Likewise, the voice conversation manager must not depend directly on a particular telephony provider.

# 20. API Testing

Every endpoint must have:

- Request validation tests.
- Response validation tests.
- Authentication tests.
- Authorisation tests.
- Failure tests.
- Integration tests where applicable.

Important end-to-end test:

1. Vendor creates delivery.
2. Customer record is created.
3. Verification session is opened.
4. Customer receives a call.
5. Customer describes their location.
6. Wámi extracts address information.
7. Wámi requests clarification.
8. Customer provides additional details.
9. Location candidates are retrieved.
10. Customer confirms a destination.
11. Address is marked verified.
12. Rider receives the confirmed destination.

The complete workflow must be tested without relying on a real customer or real delivery.

# 21. API Acceptance Criteria

The API architecture is ready when:

1. All endpoint groups have defined contracts.
2. Authentication works.
3. Ownership checks are enforced.
4. Request and response schemas are validated.
5. AI requests use the provider abstraction.
6. Address extraction works.
7. Conversation management works.
8. Mapping search is integrated through an adapter.
9. Verification rules are enforced.
10. Voice calls can be initiated through a configured provider.
11. Webhooks are secured.
12. Duplicate operations are prevented.
13. Errors are handled consistently.
14. Automated API tests pass.

---

# FINAL API PRINCIPLE

The API is the controlled boundary between Wámi AI's user experience, intelligence, database and external integrations.

No AI-generated response should directly bypass backend validation to modify important business records.

**Wámi AI: Intelligent conversations. Reliable operations. Confirmed destinations.**