# Wámi AI --- Technical Architecture

**Document ID:** 09\
**Version:** 1.1\
**Status:** Architecture specification\
**Project:** Wámi AI\
**Repository strategy:** Monorepo\
**Primary stack:** Next.js, FastAPI, Supabase\
**Supported languages:** English, Yoruba, Nigerian Pidgin, Hausa

------------------------------------------------------------------------

## 1. Purpose

This document defines the technical architecture and boundaries of Wámi
AI. It establishes the major system components, their responsibilities,
the interactions between them, and the constraints that implementation
must preserve.

This is an architecture specification. It is not a coding tutorial,
implementation ticket, database schema, or complete API contract. Those
details belong in separate documents.

## 2. Product architecture principles

Wámi AI helps delivery businesses clarify and verify destinations
described in natural language, including informal directions and local
landmarks.

The architecture must preserve these principles:

1.  **AI interprets; it does not certify.** The AI may extract location
    clues, ask questions, and propose candidates. It must never
    independently mark a destination as customer-verified.
2.  **Customer confirmation is authoritative.** A location becomes
    confirmed only after an explicit confirmation action by the customer
    or an authorised process defined by product policy.
3.  **One conversation engine.** Web chat and voice calls use the same
    conversation and verification domain logic. The channel changes, not
    the underlying workflow.
4.  **Provider independence.** LLM, speech, telephony, and mapping
    providers are integrations behind replaceable interfaces.
5.  **Backend authority.** FastAPI owns business rules and validates
    every state-changing operation. The browser is not trusted to
    enforce business permissions.
6.  **Data isolation.** Vendor organisations, staff, riders, and
    customers may access only the resources permitted to their role and
    relationship.
7.  **Graceful degradation.** If speech, mapping, or AI services fail,
    the system must preserve the session and provide a safe retry or
    alternative path.

## 3. System context

Wámi AI has three primary user experiences:

-   **Vendor:** creates deliveries, requests location clarification, and
    monitors verification.
-   **Customer:** describes the destination, answers clarification
    questions, reviews candidates, and confirms the intended location.
-   **Rider:** views assigned deliveries and the customer-confirmed
    destination details.

A platform administrator may manage platform-level operations, subject
to separate access controls.

### Context flow

``` text
Vendor ───────┐
Customer ─────┼──> Next.js application ──HTTPS──> FastAPI
Rider ────────┘                                  │
                                                 ├── Supabase
                                                 ├── AI provider adapter
                                                 ├── Location provider adapter
                                                 └── Voice / speech adapters
```

External providers are not trusted sources of Wámi business permissions
or verification status.

## 4. Technology decisions

  -----------------------------------------------------------------------
  Layer                   Selected technology     Architectural
                                                  responsibility
  ----------------------- ----------------------- -----------------------
  Web application         Next.js + TypeScript    Responsive vendor,
                                                  customer, and rider
                                                  interfaces

  UI styling              Tailwind CSS            Consistent responsive
                                                  styling

  UI components           shadcn/ui plus Wámi     Accessible reusable
                          components              interface components

  Backend API             Python + FastAPI        Domain operations,
                                                  validation,
                                                  orchestration

  Data validation         Pydantic                Backend request and
                                                  domain output
                                                  validation

  Frontend validation     Zod where appropriate   Client-side form and
                                                  contract validation

  Database                Supabase PostgreSQL     Persistent application
                                                  data

  Authentication          Supabase Auth           User identity and
                                                  session lifecycle

  Data access control     PostgreSQL RLS plus     Tenant and resource
                          backend authorisation   isolation

  Realtime                Supabase Realtime where Authorised status and
                          appropriate             interface updates

  File storage            Supabase Storage where  Controlled storage of
                          required                permitted media

  Maps and geocoding      Provider adapter;       Candidate retrieval and
                          Mapbox is the initial   map presentation
                          candidate               

  LLM                     Provider-independent    Language understanding
                          adapter                 and response generation

  Speech                  STT/TTS provider        Audio transcription and
                          adapters                speech generation

  Telephony               Voice provider adapter  Outbound calls and call
                                                  events

  Frontend tests          Vitest and Playwright   Component and
                                                  end-to-end verification

  Backend tests           Pytest                  API, domain, and
                                                  integration tests

  Python tooling          uv                      Python dependencies and
                                                  environment

  JavaScript tooling      pnpm                    Frontend dependencies
                                                  and scripts

  Version control         Git                     Shared repository and
                                                  review history
  -----------------------------------------------------------------------

Provider selection for mapping, LLM, speech, and telephony remains
subject to practical tests, Nigerian coverage, cost, latency, language
quality, and availability. No provider-specific feature may become a
hidden assumption of the core domain.

## 5. Monorepo boundaries

The project uses one Git repository with independently managed frontend
and backend applications.

``` text
wami-ai/
├── apps/
│   ├── web/                 # Next.js application
│   └── api/                 # FastAPI application
├── packages/
│   └── api-contracts/       # Shared API contract artefacts and generated types
├── supabase/
│   ├── migrations/
│   ├── seed.sql
│   └── tests/
├── docs/                    # Product and technical specifications
├── design/                  # UI references, tokens, and screen specifications
├── tickets/                 # Implementation and review work items
├── agents/                  # Agent operating instructions and reusable skills
├── scripts/
├── state.md                 # Current project state and agent handoff ledger
├── README.md
└── .env.example
```

### Ownership boundaries

-   `apps/web` owns presentation, navigation, user interaction, and
    client-side state.
-   `apps/api` owns business rules, authorisation decisions, workflow
    transitions, provider orchestration, and server-side validation.
-   `supabase` owns versioned database migrations, database policies,
    and database test artefacts.
-   `packages/api-contracts` documents or generates shared API types. It
    must not become a place for duplicated business logic.
-   `docs` contains authoritative specifications. Implementation tickets
    must reference these documents rather than silently redefining
    requirements.
-   `state.md` records completed work, current work, blockers,
    decisions, and the next safe task.

The frontend and backend have separate dependency manifests and
toolchains. They share the repository, not a forced single package
manager.

## 6. Backend domain architecture

FastAPI is organised around business domains rather than a single
collection of oversized controllers.

The principal domains are:

### 6.1 Identity and organisation access

Responsible for user profiles, organisation membership, roles, and
access checks.

Initial roles include:

-   Platform administrator
-   Vendor owner
-   Vendor staff
-   Rider
-   Customer

The exact permissions for each role must be specified and tested. A role
name alone is not sufficient authorisation; access must also consider
organisation membership and resource relationships.

### 6.2 Delivery management

Responsible for delivery creation, customer association, delivery
status, rider assignment, and delivery history.

Delivery management must remain usable independently of AI provider
availability.

### 6.3 Conversation management

Responsible for conversation sessions, messages, channel context,
language preference, and conversation state.

The same domain conversation must be usable through web chat or a voice
channel. Channel-specific code must not fork or duplicate the core
conversation rules.

### 6.4 AI orchestration

Responsible for coordinating language identification, context assembly,
model requests, structured output validation, and permitted next
actions.

The LLM is an untrusted interpretation and generation component. Its
output must be validated against application schemas and business rules
before use.

### 6.5 Location intelligence

Responsible for converting extracted clues into provider queries,
retrieving geographic candidates, normalising provider results, and
returning candidate information to the application.

The location service must preserve the difference between a
provider-suggested candidate and a customer-confirmed destination.

### 6.6 Verification

Responsible for verification lifecycle, candidate decisions, explicit
confirmation, rejection, retries, and audit events.

Only this domain may perform the authoritative verification state
transition, subject to its confirmation rules.

### 6.7 Voice and telephony

Responsible for outbound call requests, provider callbacks, call
lifecycle, audio transport, and linking a call to the correct
conversation session.

Voice is a communication channel, not a separate AI product.

## 7. AI and language architecture

### 7.1 Provider abstraction

The application must communicate with an internal LLM interface rather
than calling a model vendor from domain code.

The interface must support the capabilities required by the product,
including conversational generation and structured extraction.
Provider-specific request formats, credentials, and response parsing
remain inside provider adapters.

The active provider and model are configuration, not hardcoded domain
assumptions.

### 7.2 Conversation processing

The conceptual processing sequence is:

1.  Receive a customer message or speech transcription.
2.  Identify or validate the selected language.
3.  Load authorised conversation context.
4.  Ask the model for a response or structured interpretation.
5.  Validate structured output.
6.  Apply domain rules to determine the permitted next action.
7.  Ask a clarification question or request location candidates.
8.  Present candidates for customer review.
9.  Record the customer's explicit decision.

The application must preserve the original customer message.
Normalisation or translation may create derived data but must not
overwrite the source message.

### 7.3 Supported languages

The initial language set is:

  Code    Language
  ------- -----------------
  `en`    English
  `yo`    Yoruba
  `pcm`   Nigerian Pidgin
  `ha`    Hausa

Language support must be evaluated separately for text understanding,
text generation, speech recognition, and speech synthesis. Text support
does not imply reliable voice support.

Yoruba tone marks and other language-specific characters must be
preserved in storage, processing, and display.

### 7.4 AI safety and authority constraints

The model must not:

-   Mark a location as verified.
-   Invent coordinates, landmarks, or neighbourhoods.
-   Change resource ownership or user permissions.
-   Assign a rider without an authorised application operation.
-   Execute arbitrary SQL or unrestricted tools.
-   Bypass verification rules.

The backend must validate every proposed action and retain authority
over state changes.

## 8. Location intelligence architecture

Location clarification is a central product capability. The system must
support informal descriptions that may not correspond to a formal street
address.

The conceptual flow is:

``` text
Customer description
        |
        v
Structured clue extraction
        |
        v
Clarification if context is insufficient
        |
        v
Location query construction
        |
        v
Geospatial provider search
        |
        v
Candidate normalisation and presentation
        |
        v
Customer selection or rejection
        |
        v
Explicit confirmation recorded
```

### Location data rules

-   Preserve the original description and extracted clues.
-   Do not infer precise coordinates from an ambiguous landmark
    description.
-   Do not treat the first geocoder result as correct by default.
-   Do not describe a neighbourhood centroid as a building-level
    destination.
-   Keep provider candidate identifiers and attribution where provider
    terms require them.
-   Record the precision or type of the confirmed location where
    available.
-   Permit the customer to reject all candidates and provide more
    information.
-   A candidate remains unverified until the required confirmation event
    is recorded.

Mapbox is the initial mapping/geocoding candidate, not a guaranteed
source of complete Nigerian landmark coverage. Its suitability must be
evaluated with real Kwara and other Nigerian examples.

## 9. Voice architecture

The voice system must connect a real phone call to the same conversation
and verification services used by web chat.

Conceptual flow:

``` text
Authorised call request
        |
        v
Telephony provider
        |
        v
Call event / audio stream
        |
        v
Speech recognition
        |
        v
Shared conversation engine
        |
        v
Response generation
        |
        v
Text-to-speech
        |
        v
Telephony provider
        |
        v
Customer
```

The architecture must support call status events, failure handling, and
association of the call with the correct customer and verification
session.

Voice-provider callbacks must be authenticated using the provider's
supported signature verification mechanism. Call initiation must be
authorised and protected against duplicate requests.

For the hackathon, the real-call demonstration should prioritise the
language and provider combination that has been tested successfully. The
interface must provide a safe fallback to text verification if voice is
unavailable or speech recognition is uncertain.

Audio recording and transcript retention must follow a defined consent,
access, and retention policy. Recording must not be assumed to be
necessary for every call.

## 10. Data, authentication, and authorisation architecture

Supabase provides the primary PostgreSQL database and authentication
infrastructure.

### Authentication boundary

Supabase Auth manages user identity. FastAPI must validate access tokens
and derive the authenticated identity from verified claims. The backend
must not trust a user ID, role, or organisation ID supplied only in a
request body.

### Authorisation boundary

Every protected operation must validate:

1.  The caller is authenticated where authentication is required.
2.  The caller has permission to perform the action.
3.  The requested resource belongs to an organisation or relationship
    the caller may access.
4.  The requested state transition is valid.

### Data isolation

-   Vendor users may access only organisations in which they hold the
    appropriate membership.
-   Riders may access only deliveries assigned to them, plus explicitly
    permitted information.
-   Customers may access only their own verification session and the
    minimum delivery context needed to complete it.
-   Platform administration must be separately protected and audited.

### Row Level Security

RLS must be enabled and tested for tables exposed through Supabase
client access. Backend use of privileged credentials must not be treated
as a substitute for application-level authorisation. The service role
key must never be exposed to the browser.

Realtime subscriptions and storage access must follow the same resource
isolation requirements.

Detailed tables, relationships, indexes, migrations, and RLS policies
belong in Document 10.

## 11. API architecture

Next.js communicates with FastAPI over HTTPS using versioned API routes.
The initial API namespace is `/api/v1`.

The frontend must not call LLM, telephony, or privileged database
services directly. Provider credentials and orchestration remain
server-side.

The API must provide:

-   Consistent request and response schemas.
-   Explicit authentication requirements.
-   Resource-level authorisation.
-   Appropriate HTTP status codes.
-   Stable machine-readable error codes.
-   Request validation.
-   Idempotency for operations that may be retried, especially call
    initiation and confirmation.
-   Versioning and documented compatibility expectations.

The endpoint inventory, exact request/response models, and error
catalogue belong in Document 11.

## 12. Realtime and background work

Realtime updates may be used for authorised delivery status,
verification progress, and other user-visible state changes. Realtime is
a delivery mechanism for updates, not the source of business truth.

Operations that require durable execution, retries, or recovery must use
a persistent job mechanism or provider-supported event lifecycle.
In-process background tasks must not be relied upon for critical work
that must survive a process restart.

Background processing must account for idempotency, retry limits,
failure visibility, and safe recovery.

## 13. Security and privacy constraints

The implementation must satisfy the following architecture constraints:

-   Use HTTPS for deployed application and provider communication.
-   Store secrets only in server-side environment configuration or an
    appropriate secret manager.
-   Never expose service-role, LLM, mapping-secret, or telephony
    credentials in browser bundles.
-   Validate and authorise every state-changing backend operation.
-   Verify telephony webhook signatures.
-   Apply rate limits to authentication, public verification,
    conversation, and call-initiation operations.
-   Use scoped, expiring customer verification links or an equivalent
    controlled access mechanism.
-   Avoid placing personal information in public URLs, analytics events,
    or unnecessary logs.
-   Restrict access to phone numbers, transcripts, and audio.
-   Define data retention and deletion rules before retaining call
    recordings.
-   Record security-relevant and verification state changes in an audit
    trail.
-   Test organisation isolation and customer/rider access boundaries.

Detailed privacy policy language and operational compliance review are
separate deliverables.

## 14. Deployment and environments

The initial deployment model is:

  -----------------------------------------------------------------------
  Component                           Initial hosting direction
  ----------------------------------- -----------------------------------
  Next.js                             Vercel or equivalent
                                      Next.js-capable hosting

  FastAPI                             Container-capable application
                                      hosting

  PostgreSQL and Supabase services    Supabase

  Background worker                   Separate process on compatible
                                      container hosting when required

  Source repository                   GitHub
  -----------------------------------------------------------------------

Maintain separate development and production configuration. Production
webhooks must use deployed HTTPS endpoints. The real voice workflow must
be tested end-to-end in the deployed environment before the live
demonstration.

Hosting choices may be adjusted based on latency, cost, provider
availability, and deployment constraints without changing domain
boundaries.

## 15. Reliability and observability

The system should provide structured logs and request correlation across
Next.js, FastAPI, background work, and provider callbacks.

At minimum, operational visibility should cover:

-   API errors and latency.
-   AI provider errors and latency.
-   Location search failures and empty results.
-   Speech recognition and synthesis failures.
-   Call initiation and completion status.
-   Verification state transitions.
-   Background job retries and failures.

Logs must avoid unnecessary personal information. Sensitive message and
call content should not be copied into general operational logs.

External provider failures must produce understandable application
states rather than silently creating false success.

## 16. Quality attributes

The architecture must support the following quality goals:

  -----------------------------------------------------------------------
  Attribute                           Requirement
  ----------------------------------- -----------------------------------
  Maintainability                     Clear domain ownership and small
                                      replaceable provider adapters

  Security                            Server-side authorisation and
                                      tenant isolation

  Usability                           Responsive interfaces and
                                      understandable recovery paths

  Reliability                         Explicit state transitions,
                                      retries, and idempotency

  Extensibility                       Additional languages and providers
                                      without rewriting core domains

  Testability                         Domain logic testable without live
                                      external providers

  Accessibility                       Keyboard support, readable
                                      contrast, labels, and status text

  Performance                         Avoid blocking user interactions on
                                      nonessential background work

  Data integrity                      Explicit confirmation and auditable
                                      state changes
  -----------------------------------------------------------------------

## 17. Architecture decisions and open questions

The following decisions are established:

-   Monorepo with separate Next.js and FastAPI applications.
-   Supabase as the primary database and authentication platform.
-   FastAPI as the authority for business rules and state transitions.
-   A shared conversation engine for text and voice channels.
-   Provider adapters for LLM, mapping, speech, and telephony.
-   Explicit customer confirmation before a destination is considered
    verified.
-   English, Yoruba, Nigerian Pidgin, and Hausa as initial supported
    languages.

The following require validation or later specification:

-   Final LLM provider and model.
-   Nigerian speech recognition and synthesis quality for each target
    language.
-   Final telephony provider and availability of suitable Nigerian
    outbound calling.
-   Mapping/geocoding coverage for informal Nigerian landmarks.
-   Exact database schema and RLS policies.
-   Exact API contracts.
-   Audio, transcript, and personal-data retention periods.
-   Production hosting and background job technology.

These open questions must be resolved through documented decisions and
tests, not silently assumed by implementation agents.

## 18. Acceptance criteria

This architecture specification is ready to guide implementation when:

-   The system context and user roles are understood.
-   Frontend and backend responsibilities are unambiguous.
-   Core backend domains have defined ownership.
-   AI, location, speech, and telephony integrations are replaceable.
-   Customer confirmation is an explicit verification requirement.
-   Authentication and data-isolation boundaries are clear.
-   Realtime and background processing constraints are understood.
-   Security and privacy constraints are documented.
-   Open provider decisions are visible and assigned for validation.
-   Database details and API contracts are delegated to their own
    specifications.

------------------------------------------------------------------------

**End of Document 09**

**Next document:** 10 --- Database Architecture and Schema
Specification.
