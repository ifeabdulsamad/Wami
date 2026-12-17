# Wámi AI
# SYSTEM ARCHITECTURE DOCUMENT

**Version:** 1.0  
**Status:** Initial architecture specification  
**Product:** Wámi AI  
**Architecture style:** Modular backend with AI orchestration  
**Frontend:** Next.js and TypeScript  
**Backend:** Python and FastAPI  
**Database:** Supabase PostgreSQL  
**Authentication:** Supabase Auth

---

# 1. Architecture Overview

## 1.1 Purpose

This document defines the technical architecture of Wámi AI.

It describes the system components, their responsibilities, communication patterns, data flow, external integrations, security boundaries and deployment approach.

The architecture must support the current standalone application while allowing future businesses and external platforms to integrate with Wámi through APIs.

## 1.2 Architecture principles

The architecture must follow these principles:

1. Modular design: Each major capability should have a clearly defined responsibility.
2. Separation of concerns: Frontend, backend, AI orchestration and external integrations must remain separate.
3. Provider independence: Voice, speech, mapping and AI providers must be replaceable.
4. Verification integrity: Unconfirmed locations must never be treated as verified.
5. API first backend: Core capabilities should be accessible through well defined backend interfaces.
6. Security by design: Authentication, authorisation and data protection must be enforced.
7. Testability: Individual modules must be independently testable.
8. MVP simplicity: Avoid unnecessary microservices and autonomous agent complexity.

## 1.3 High level architecture

The system consists of six major layers:

1. Presentation layer
2. API and application layer
3. AI intelligence layer
4. Integration layer
5. Data layer
6. Infrastructure layer

---

# 2. High Level System Diagram

```mermaid
flowchart TB
    subgraph USERS["Users"]
        V["Vendor"]
        C["Customer"]
        R["Rider"]
        A["Administrator"]
    end

    subgraph FRONTEND["Presentation Layer"]
        WEB["Next.js Application"]
        CUSTOMER["Customer Verification Interface"]
    end

    subgraph BACKEND["Application Layer"]
        API["FastAPI Backend"]
        AUTH["Authentication and RBAC"]
        DELIVERY["Delivery Management"]
        ADDRESS["Address Management"]
        NOTIFY["Notification Service"]
    end

    subgraph AI["Wámi Intelligence Engine"]
        ORCH["AI Orchestrator"]
        LANG["Language Intelligence"]
        EXTRACT["Address Extraction"]
        VERIFY["Location Verification"]
        CONV["Conversation Manager"]
    end

    subgraph INTEGRATIONS["Integration Layer"]
        VOICE["Telephony Provider"]
        SPEECH["Speech Services"]
        LLM["LLM Provider"]
        MAPS["Mapping and Geocoding"]
    end

    subgraph DATA["Data Layer"]
        DB[("Supabase PostgreSQL")]
        STORAGE["Supabase Storage"]
        REALTIME["Supabase Realtime"]
    end

    V --> WEB
    R --> WEB
    A --> WEB
    C --> CUSTOMER

    WEB --> API
    CUSTOMER --> API

    API --> AUTH
    API --> DELIVERY
    API --> ADDRESS
    API --> ORCH
    API --> NOTIFY

    ORCH --> LANG
    ORCH --> EXTRACT
    ORCH --> VERIFY
    ORCH --> CONV

    LANG --> SPEECH
    LANG --> LLM
    EXTRACT --> LLM
    VERIFY --> MAPS
    CONV --> LLM

    API <--> DB
    API --> STORAGE
    API --> REALTIME

    VOICE <--> API
    NOTIFY --> REALTIME
```

The diagram represents logical responsibilities. It does not require every module to run as a separate deployed service.

For the MVP, most backend modules should live inside one FastAPI application.

---

# 3. Technology Stack

## 3.1 Frontend

**Technology:** Next.js, TypeScript and Tailwind CSS.

Responsibilities:

- User authentication interfaces.
- Vendor dashboard.
- Rider dashboard.
- Administrator dashboard.
- Customer verification interface.
- Delivery creation forms.
- Map visualisation.
- Realtime delivery updates.
- API communication.

Recommended supporting libraries:

- React Hook Form for form management.
- Zod for frontend validation.
- TanStack Query for server state.
- A suitable map library for location visualisation.

The frontend must not contain private API credentials or privileged database access.

## 3.2 Backend

**Technology:** Python FastAPI.

Responsibilities:

- REST API endpoints.
- Authentication verification.
- Role based authorisation.
- Delivery management.
- Customer verification sessions.
- AI orchestration.
- Address extraction.
- Location verification.
- Telephony webhooks.
- External service communication.
- Database operations.

The backend is the central authority for business rules and verification decisions.

## 3.3 Database

**Technology:** Supabase PostgreSQL.

Responsibilities:

- User profiles.
- Vendor records.
- Rider records.
- Customer records.
- Delivery records.
- Address information.
- Conversation sessions.
- Call records.
- Verification history.
- Notifications.
- Audit events.

Supabase Auth will manage authentication.

Supabase Realtime may be used for appropriate dashboard updates.

## 3.4 AI services

The AI layer will use interchangeable providers for:

- Large language model inference.
- Speech recognition.
- Text to speech.
- Language detection where required.

Provider selection must be based on actual API support, Nigerian language performance, latency, availability, pricing and documentation.

## 3.5 Mapping services

The mapping integration should support:

- Geocoding.
- Reverse geocoding.
- Candidate location search.
- Map display.
- Navigation handoff.

The application must not assume that a geocoding result represents the customer's actual destination.

---

# 4. Frontend Architecture

## 4.1 Application structure

The Next.js application should use a role aware dashboard architecture.

Main application areas:

- Authentication.
- Vendor dashboard.
- Rider dashboard.
- Admin dashboard.
- Customer verification.

## 4.2 Suggested frontend folder structure

```text
frontend/
├── public/
├── src/
│   ├── app/
│   │   ├── (auth)/
│   │   │   ├── login/
│   │   │   └── register/
│   │   │
│   │   ├── (vendor)/
│   │   │   ├── dashboard/
│   │   │   ├── deliveries/
│   │   │   ├── customers/
│   │   │   └── settings/
│   │   │
│   │   ├── (rider)/
│   │   │   ├── dashboard/
│   │   │   └── deliveries/
│   │   │
│   │   ├── (admin)/
│   │   │   ├── dashboard/
│   │   │   ├── users/
│   │   │   └── monitoring/
│   │   │
│   │   ├── verify/
│   │   │   └── [token]/
│   │   │
│   │   ├── layout.tsx
│   │   └── page.tsx
│   │
│   ├── components/
│   │   ├── ui/
│   │   ├── dashboard/
│   │   ├── delivery/
│   │   ├── address/
│   │   └── maps/
│   │
│   ├── features/
│   │   ├── authentication/
│   │   ├── vendors/
│   │   ├── riders/
│   │   ├── deliveries/
│   │   ├── verification/
│   │   └── conversations/
│   │
│   ├── lib/
│   │   ├── api/
│   │   ├── supabase/
│   │   ├── validation/
│   │   └── utils/
│   │
│   ├── hooks/
│   ├── types/
│   └── styles/
│
├── tests/
├── package.json
└── tsconfig.json
```

## 4.3 Frontend communication

The frontend communicates with FastAPI for business operations.

It may use Supabase client functionality for supported authentication and realtime workflows.

However, all sensitive business operations must be authorised and validated by the backend.

The frontend must never decide independently whether an address is verified.

---

# 5. Backend Architecture

## 5.1 Backend design

The backend will use a modular monolithic architecture.

This means that Wámi AI initially runs as one deployable FastAPI application containing separate, clearly organised modules.

This approach provides:

- Simpler development.
- Easier debugging.
- Lower deployment complexity.
- Clear module boundaries.
- Future extraction into independent services when justified.

## 5.2 Suggested backend folder structure

```text
backend/
├── app/
│   ├── main.py
│   │
│   ├── api/
│   │   ├── v1/
│   │   │   ├── auth.py
│   │   │   ├── deliveries.py
│   │   │   ├── customers.py
│   │   │   ├── addresses.py
│   │   │   ├── verification.py
│   │   │   ├── calls.py
│   │   │   ├── riders.py
│   │   │   ├── notifications.py
│   │   │   └── webhooks.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── permissions.py
│   │   └── exceptions.py
│   │
│   ├── modules/
│   │   ├── users/
│   │   ├── vendors/
│   │   ├── riders/
│   │   ├── deliveries/
│   │   ├── customers/
│   │   ├── addresses/
│   │   ├── verification/
│   │   ├── conversations/
│   │   └── notifications/
│   │
│   ├── intelligence/
│   │   ├── orchestrator.py
│   │   ├── language/
│   │   ├── address/
│   │   ├── conversation/
│   │   ├── verification/
│   │   ├── tools/
│   │   └── schemas/
│   │
│   ├── integrations/
│   │   ├── llm/
│   │   ├── speech/
│   │   ├── telephony/
│   │   └── maps/
│   │
│   ├── database/
│   │   ├── client.py
│   │   └── repositories/
│   │
│   ├── workers/
│   ├── schemas/
│   └── tests/
│
├── alembic/
├── requirements.txt
├── .env.example
└── Dockerfile
```

The folder structure is a proposed starting point. It may be adjusted during implementation as long as module responsibilities remain clear.

---

# 6. Wámi Intelligence Engine

## 6.1 Overview

The Wámi Intelligence Engine is the central AI capability.

It transforms customer conversations into structured, customer confirmed delivery location information.

It should be implemented as a coordinated orchestration system with specialised modules and tools.

It should not begin as several independent autonomous agents communicating without control.

## 6.2 Intelligence architecture

```mermaid
flowchart TD
    INPUT["Customer speech or text"]
    LANGUAGE["Language Intelligence"]
    ORCHESTRATOR["Conversation Orchestrator"]
    EXTRACT["Address Extraction"]
    CHECK{"Enough information?"}
    QUESTION["Generate clarification question"]
    SEARCH["Search candidate locations"]
    GPS["Request GPS sharing"]
    CONFIRM["Customer confirms location"]
    SAVE["Save verified address"]
    RIDER["Notify vendor and rider"]

    INPUT --> LANGUAGE
    LANGUAGE --> ORCHESTRATOR
    ORCHESTRATOR --> EXTRACT
    EXTRACT --> CHECK

    CHECK -->|No| QUESTION
    QUESTION --> INPUT

    CHECK -->|Yes| SEARCH
    SEARCH --> GPS
    GPS --> CONFIRM
    CONFIRM --> SAVE
    SAVE --> RIDER
```

This diagram describes a typical flow. Candidate search, GPS sharing and confirmation may occur in different orders depending on the conversation.

## 6.3 Language Intelligence Module

Responsibilities:

- Identify or confirm the customer's language.
- Process text and speech.
- Maintain language preferences.
- Generate responses in the selected language.
- Handle language switching.

Supported initial languages:

- English.
- Yoruba.
- Nigerian Pidgin.
- Hausa.

## 6.4 Address Extraction Module

Responsibilities:

- Extract neighbourhood names.
- Extract street names.
- Identify landmarks.
- Identify junctions.
- Identify relative directions.
- Extract building descriptions.
- Preserve the original customer description.

The output must follow a structured schema.

Example:

```json
{
  "language": "yoruba",
  "neighbourhood": null,
  "street": null,
  "landmarks": [
    {
      "name": "Blue pharmacy",
      "type": "business",
      "source": "customer"
    },
    {
      "name": "Old market",
      "type": "market",
      "source": "customer"
    }
  ],
  "directions": [
    "Behind the old market"
  ],
  "missing_information": [
    "Specific entrance or nearby street"
  ]
}
```

Unknown fields must remain null or empty as appropriate. The AI must not invent missing values.

## 6.5 Conversation Orchestrator

Responsibilities:

- Maintain conversation state.
- Decide which information is missing.
- Determine whether a clarification question is necessary.
- Invoke appropriate intelligence tools.
- Manage retries.
- Handle corrections.
- Determine when human assistance is required.

The orchestrator must maintain a bounded conversation flow to avoid endless questioning.

## 6.6 Location Verification Module

Responsibilities:

- Submit candidate searches to the mapping provider.
- Receive possible locations.
- Compare candidate results with supplied information.
- Request GPS sharing when necessary.
- Obtain customer confirmation.
- Record verification evidence.
- Prevent unconfirmed coordinates from being treated as verified.

## 6.7 Delivery Coordination Module

Responsibilities:

- Update the delivery record.
- Attach confirmed address information.
- Notify the vendor.
- Notify the assigned rider.
- Generate clear delivery instructions.

---

# 7. Core System Workflows

## 7.1 Delivery creation

```mermaid
sequenceDiagram
    actor Vendor
    participant Web as Next.js
    participant API as FastAPI
    participant DB as Supabase

    Vendor->>Web: Create delivery
    Web->>API: Submit delivery details
    API->>API: Validate request and permissions
    API->>DB: Save delivery
    DB-->>API: Delivery created
    API-->>Web: Return delivery reference
    Web-->>Vendor: Display delivery
```

## 7.2 Customer verification workflow

```mermaid
sequenceDiagram
    actor Vendor
    participant API as FastAPI
    participant Voice as Voice Provider
    actor Customer
    participant AI as Wámi Intelligence
    participant Maps as Mapping Provider
    participant DB as Supabase

    Vendor->>API: Initiate verification
    API->>DB: Create verification session
    API->>Voice: Initiate outbound call
    Voice->>Customer: Start call
    Customer->>Voice: Describe location
    Voice->>API: Speech or text webhook
    API->>AI: Process customer input
    AI->>AI: Extract address information
    AI-->>API: Structured address data
    API->>Maps: Search candidate locations
    Maps-->>API: Candidate results
    API->>AI: Prepare clarification or confirmation
    AI-->>Customer: Ask question or request confirmation
    Customer->>API: Confirm or correct location
    API->>DB: Save confirmation and evidence
    API-->>Vendor: Update verification status
```

The actual telephony implementation may use asynchronous callbacks and multiple webhook requests. The diagram illustrates the logical workflow rather than a guaranteed single request sequence.

## 7.3 Rider notification workflow

```mermaid
sequenceDiagram
    participant API as FastAPI
    participant DB as Supabase
    participant RT as Supabase Realtime
    actor Rider

    API->>DB: Save confirmed address
    API->>DB: Update delivery assignment
    DB->>RT: Publish relevant update
    RT-->>Rider: Notify rider dashboard
    Rider->>API: Retrieve delivery information
    API-->>Rider: Return confirmed location and instructions
    Rider->>API: Update delivery status
    API->>DB: Save new status
```

---

# 8. API Architecture

## 8.1 API design principles

- Use REST for the initial application API.
- Version all public API routes.
- Use JSON request and response bodies.
- Validate all incoming data.
- Enforce authentication and permissions.
- Return consistent error structures.
- Use idempotency for operations that may be retried.
- Validate telephony webhook signatures.
- Keep provider specific payloads inside integration modules.

Base path:

`/api/v1`

## 8.2 Initial endpoint specification

### Authentication and users

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /users/me | Retrieve current user |
| PATCH | /users/me | Update profile |

Authentication itself is handled through Supabase Auth.

### Deliveries

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /deliveries | Create delivery |
| GET | /deliveries | List permitted deliveries |
| GET | /deliveries/{id} | Retrieve delivery |
| PATCH | /deliveries/{id} | Update delivery |
| PATCH | /deliveries/{id}/status | Update delivery status |
| POST | /deliveries/{id}/assign-rider | Assign rider |

### Verification

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /deliveries/{id}/verification | Start verification |
| GET | /verification/{id} | Retrieve verification session |
| POST | /verification/{id}/message | Submit customer message |
| POST | /verification/{id}/location | Submit shared location |
| POST | /verification/{id}/confirm | Confirm proposed location |

### Address intelligence

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /addresses/extract | Extract address information |
| POST | /addresses/search | Search candidate locations |
| POST | /addresses/verify | Evaluate location evidence |

### Voice

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /calls/initiate | Initiate outbound call |
| POST | /webhooks/voice/{provider} | Receive provider events |

### Notifications

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /notifications | Retrieve notifications |
| PATCH | /notifications/{id}/read | Mark notification as read |

These endpoints are the proposed initial contract. Exact request and response schemas will be specified in the API Specification document.

---

# 9. Database Architecture

## 9.1 Database responsibilities

Supabase PostgreSQL is the primary persistent data store.

It should store:

- User and organisation information.
- Customer records.
- Deliveries.
- Address descriptions.
- Location candidates.
- Confirmed coordinates.
- Conversations.
- Voice call events.
- Verification evidence.
- Delivery status history.
- Notifications.
- Audit records.

## 9.2 Initial entity relationships

```mermaid
erDiagram
    PROFILES ||--o| VENDORS : represents
    PROFILES ||--o| RIDERS : represents

    VENDORS ||--o{ DELIVERIES : creates
    RIDERS ||--o{ DELIVERIES : receives
    CUSTOMERS ||--o{ DELIVERIES : receives

    DELIVERIES ||--o{ ADDRESSES : has
    DELIVERIES ||--o{ VERIFICATION_SESSIONS : undergoes
    VERIFICATION_SESSIONS ||--o{ CONVERSATIONS : contains
    VERIFICATION_SESSIONS ||--o{ VOICE_CALLS : uses
    ADDRESSES ||--o{ LANDMARKS : references
    DELIVERIES ||--o{ DELIVERY_EVENTS : records
```

## 9.3 Important database rules

- Every delivery belongs to a vendor.
- A delivery may have one assigned rider.
- Customer information must be appropriately protected.
- Address candidates must be stored separately from confirmed addresses.
- Verification evidence must be traceable.
- Delivery status changes should be recorded.
- User access must be restricted by role and organisation.
- Sensitive data must not be exposed through public database queries.

The detailed SQL schema and Row Level Security policies will be defined in the Database Schema document.

---

# 10. External Integration Architecture

## 10.1 Integration principle

All external services must be accessed through internal provider interfaces.

The application must not depend directly on one vendor's request format throughout the codebase.

## 10.2 AI provider interface

Responsibilities:

- Send structured prompts.
- Request tool calls.
- Receive model responses.
- Handle provider errors.
- Apply timeouts and retry policies.

## 10.3 Speech provider interface

Responsibilities:

- Convert speech to text.
- Convert text to speech.
- Handle supported languages.
- Normalise provider responses.

## 10.4 Telephony provider interface

Responsibilities:

- Initiate calls.
- Track call status.
- Receive call events.
- Handle customer audio or speech callbacks.
- End calls.
- Normalise provider webhooks.

## 10.5 Mapping provider interface

Responsibilities:

- Search candidate locations.
- Geocode supplied descriptions.
- Reverse geocode shared coordinates.
- Return normalised candidate data.

## 10.6 Provider abstraction example

```python
from abc import ABC, abstractmethod
from typing import Any


class VoiceProvider(ABC):

    @abstractmethod
    async def initiate_call(
        self,
        phone_number: str,
        session_id: str
    ) -> dict[str, Any]:
        pass

    @abstractmethod
    async def get_call_status(
        self,
        call_id: str
    ) -> dict[str, Any]:
        pass

    @abstractmethod
    async def end_call(
        self,
        call_id: str
    ) -> bool:
        pass
```

Specific provider implementations should inherit from this interface.

The same architectural pattern should be used for speech, mapping and AI integrations.

---

# 11. Security Architecture

## 11.1 Authentication

Supabase Auth manages user authentication.

FastAPI must validate access tokens before allowing protected operations.

## 11.2 Role based access control

Initial roles:

- Vendor.
- Rider.
- Administrator.

Permissions must be enforced by the backend and supported by database Row Level Security.

A vendor must only access permitted business records.

A rider must only access deliveries assigned to them or otherwise explicitly authorised.

An administrator must have explicitly defined administrative permissions.

## 11.3 API security

- Validate all request data.
- Enforce access permissions.
- Rate limit sensitive endpoints.
- Protect against duplicate operations.
- Validate webhook signatures.
- Keep secrets in server side environment variables.
- Avoid exposing internal error traces.

## 11.4 Location security

- GPS sharing must require customer permission.
- Secure verification links must use unguessable tokens.
- Tokens must expire.
- Location access must be restricted.
- Location records must retain their verification state.
- Customer confirmation must be recorded.

## 11.5 Data protection

The platform should implement appropriate safeguards aligned with the Nigeria Data Protection Act 2023.

Voice recordings should not be retained by default. Any recording or transcript retention must have a defined purpose, lawful basis, disclosure and retention policy.

---

# 12. Background Processing and Reliability

Some operations should not block the main API request.

Examples:

- Outbound call initiation.
- Call status processing.
- Long running speech processing.
- Notification delivery.
- Retry operations.
- Analytics aggregation.

The MVP may use a lightweight background task mechanism.

For more reliable production processing, introduce a durable queue and worker system.

Important requirements:

1. Webhook processing must be idempotent.
2. Failed tasks must be observable.
3. Retry policies must be bounded.
4. Duplicate notifications must be prevented where possible.
5. Database state must remain consistent after external service failures.

---

# 13. Deployment Architecture

## 13.1 Initial deployment

Frontend:
- Deploy Next.js to Vercel or an equivalent platform.

Backend:
- Deploy FastAPI to a suitable cloud application host.

Database:
- Use managed Supabase PostgreSQL.

External services:
- Configure the selected AI, speech, voice and mapping providers.

## 13.2 Environment separation

Maintain separate environments:

- Local development.
- Testing or staging.
- Production.

Each environment must have its own configuration and secrets.

## 13.3 Environment variables

Example backend configuration:

```env
APP_ENV=development
APP_SECRET_KEY=

SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
SUPABASE_JWT_SECRET=

LLM_API_KEY=
SPEECH_API_KEY=
VOICE_API_KEY=
MAPS_API_KEY=

FRONTEND_URL=
WEBHOOK_BASE_URL=
```

This is an example configuration. Actual variables depend on the selected providers.

Never commit real secrets to Git.

---

# 14. Observability and Monitoring

The system should provide structured logs and operational monitoring.

Track:

- API request failures.
- AI processing failures.
- Speech recognition failures.
- Call initiation failures.
- Webhook processing failures.
- Location search failures.
- Verification completion rates.
- Delivery status changes.

Logs should use delivery and session identifiers rather than unnecessarily exposing customer personal information.

The system should provide enough information to investigate failures without retaining unnecessary sensitive data.

---

# 15. Future API Integration Architecture

Wámi AI should eventually expose address intelligence to external platforms.

Potential consumers:

- E-commerce platforms.
- Restaurant management systems.
- Logistics platforms.
- Delivery management software.
- Online marketplaces.

External applications should be able to submit an address description and receive structured extraction results and verification session information.

A future integration flow:

```mermaid
flowchart TD
    EXTERNAL["External Business Platform"]
    API["Wámi Public API"]
    AUTH["API Authentication"]
    ENGINE["Wámi Intelligence Engine"]
    LOCATION["Location Verification"]
    RESULT["Structured Result"]
    EXTERNAL --> API
    API --> AUTH
    AUTH --> ENGINE
    ENGINE --> LOCATION
    LOCATION --> RESULT
    RESULT --> EXTERNAL
```

Future requirements:

- API key management.
- Organisation based access.
- Usage limits.
- Request logging.
- API documentation.
- Webhook subscriptions.
- Usage analytics.
- Billing integration.

These capabilities are not required for the first hackathon MVP.

---

# 16. Architecture Acceptance Criteria

The architecture is ready for implementation when:

1. Frontend and backend responsibilities are clearly separated.
2. Backend modules have defined responsibilities.
3. AI orchestration has defined inputs and outputs.
4. External providers are accessed through internal interfaces.
5. Authentication and role based permissions are defined.
6. Verification state is separate from delivery status.
7. Candidate locations are separate from confirmed locations.
8. Customer confirmation is represented in persistent data.
9. Telephony webhooks have a defined backend entry point.
10. Rider notifications have a defined delivery mechanism.
11. The architecture supports a working web fallback.
12. The backend can later expose capabilities through public APIs.

---

# 17. Final Architecture Decision

Wámi AI will initially use a modular monolithic architecture.

Next.js will provide the user interfaces.

FastAPI will provide the application backend and AI orchestration.

Supabase will provide persistent storage, authentication and appropriate realtime capabilities.

The intelligence engine will coordinate specialised language, address extraction, conversation and location verification modules.

External services will be accessed through provider abstractions.

The system will begin as a standalone platform while preserving the architectural flexibility needed for future integrations.

**The most important architectural objective is to make Wámi's address intelligence reliable, testable and reusable.**