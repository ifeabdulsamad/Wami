# 11. Implementation Task Breakdown

**Project:** Wámi AI\
**Document ID:** 11\
**Version:** 1.0\
**Status:** Proposed implementation plan\
**Primary stack:** Next.js, FastAPI, Supabase\
**Development environments:** Antigravity on the laptop; Hermes in a
separate WSL environment

------------------------------------------------------------------------

## 1. Purpose

This document converts the Wámi AI product and technical specifications
into an ordered implementation plan.

It defines the recommended development sequence, task boundaries,
dependencies, ownership suggestions, and completion evidence. It is
intended to help the project owner assign small, independently
verifiable tasks to Antigravity and Hermes.

This document does not replace the specifications. Before
implementation, contributors must check the PRD, architecture, technical
architecture, database schema, API specification, UI specification, and
AI agent specification. If this plan conflicts with an approved
specification, stop and resolve the conflict before coding.

**Important:** The task order and ownership suggestions below are a
starting plan. They must be checked against the actual repository and
the current contents of the project documents before tasks are
activated.

## 2. Delivery strategy

Build Wámi AI in vertical slices. Each slice should deliver a
demonstrable capability, including the required interface, backend
behavior, persistence, and tests.

The recommended order is:

1.  Repository and development foundation.
2.  Identity and organisation access.
3.  Delivery creation and management.
4.  Customer location clarification through text.
5.  Location candidate retrieval and customer confirmation.
6.  Rider access to confirmed delivery details.
7.  Multilingual AI conversation.
8.  Real outbound voice call.
9.  Operational hardening and demonstration readiness.

Do not begin by building every screen, every endpoint, or every AI
integration independently. Build a small working path first, then expand
it.

## 3. Task ownership model

Suggested ownership is based on the agreed development setup:

-   **Antigravity:** primary application implementation, local
    integration, and end-to-end assembly on the laptop.
-   **Hermes:** independently scoped backend or test tasks, technical
    research, provider evaluation, and code review from WSL.
-   **Project owner:** prioritisation, approval of product and
    architecture decisions, acceptance of demos, and merge approval.

Ownership is not permanent. Assign one owner to each active task. Do not
have Antigravity and Hermes edit the same files or branch at the same
time.

## 4. Phase 0 --- Repository and engineering foundation

**Goal:** Establish a reproducible development environment before
feature work.

### T-001 --- Inspect and baseline the repository

**Suggested owner:** Antigravity\
**Dependencies:** None

**Scope:** - Inspect the current repository and existing
documentation. - Identify existing application code, configuration, and
generated files. - Confirm the agreed monorepo layout without deleting
existing work. - Record the current state and any inconsistencies.

**Acceptance criteria:** - Existing project files are inventoried. -
Documentation is located in a clear, consistent place. - Any mismatch
between the repository and architecture specification is recorded. - No
existing work is overwritten or removed without approval.

**Evidence:** Repository tree and a concise baseline report.

### T-002 --- Establish reproducible developer setup

**Suggested owner:** Antigravity\
**Dependencies:** T-001

**Scope:** - Establish the frontend and backend application
directories. - Configure the selected JavaScript and Python tooling. -
Add safe example environment variable files. - Document installation,
development, and test commands. - Ensure secrets are not committed.

**Acceptance criteria:** - A fresh clone can follow the setup
instructions. - The frontend and backend can each start locally. -
Required environment variables are documented by name and purpose. - No
real secret values are present in tracked files.

**Evidence:** Successful clean setup and startup logs.

### T-003 --- Establish quality and CI checks

**Suggested owner:** Hermes\
**Dependencies:** T-002

**Scope:** - Configure applicable formatting, linting, type checks, and
automated tests. - Add repository automation for checks on pull requests
where practical. - Document exact commands and expected outcomes.

**Acceptance criteria:** - Checks run reproducibly. - Failures are
visible and attributable to a specific check. - The workflow does not
require secrets for basic static checks. - Setup instructions are
updated.

**Evidence:** Successful check run and documented commands.

## 5. Phase 1 --- Application foundation and access

**Goal:** Establish a secure application shell and authenticated user
context.

### T-004 --- Build the responsive application shell

**Suggested owner:** Antigravity\
**Dependencies:** T-002; UI specification available

**Scope:** - Implement the agreed visual foundation and responsive
layout. - Establish navigation and shared page structure. - Add loading,
empty, error, and not-found presentation patterns. - Follow the approved
UI specification and design references.

**Acceptance criteria:** - The application renders at mobile and desktop
widths. - Navigation and page structure are consistent. - Keyboard focus
and accessible labels are present for interactive controls. - No
placeholder interaction is presented as a completed feature.

**Evidence:** Screenshots or a short walkthrough at representative
screen sizes.

### T-005 --- Implement Supabase authentication integration

**Suggested owner:** Hermes\
**Dependencies:** T-002; authentication decisions in the architecture
and database documents

**Scope:** - Integrate the approved Supabase Auth flow with FastAPI
token validation. - Define the frontend session handling boundary. -
Handle expired, invalid, and missing sessions. - Keep privileged
credentials on the server.

**Acceptance criteria:** - A valid user can authenticate using the
selected initial authentication flow. - FastAPI rejects invalid or
expired tokens. - The browser cannot access service-role credentials. -
Logout and expired-session behavior are handled.

**Evidence:** Automated authentication tests and a successful user flow.

### T-006 --- Implement organisation membership and role authorisation

**Suggested owner:** Hermes\
**Dependencies:** T-005; approved role and database definitions

**Scope:** - Implement organisation membership and role checks. -
Enforce resource-level access on protected backend operations. - Add or
verify database RLS policies for client-accessible data.

**Acceptance criteria:** - Users cannot access another organisation's
protected resources. - Riders and customers cannot access vendor-only
operations. - Customer access is restricted to their own permitted
session and delivery context. - Access-control tests cover allowed and
denied cases.

**Evidence:** Automated permission and isolation tests.

## 6. Phase 2 --- Delivery workflow

**Goal:** Create the delivery record that location clarification will
serve.

### T-007 --- Implement delivery creation

**Suggested owner:** Antigravity\
**Dependencies:** T-006; approved delivery schema and API contract

**Scope:** - Build the vendor-facing delivery creation flow. - Validate
required delivery and customer contact information. - Persist the
delivery through FastAPI. - Display clear success and validation
feedback.

**Acceptance criteria:** - An authorised vendor user can create a
delivery. - Invalid input is rejected with understandable errors. - The
delivery is associated with the correct organisation. - Unauthorised
users cannot create deliveries for another organisation.

**Evidence:** End-to-end test from form submission to persisted
delivery.

### T-008 --- Implement delivery list and detail views

**Suggested owner:** Antigravity\
**Dependencies:** T-007

**Scope:** - Display authorised deliveries. - Provide useful status and
destination information. - Add empty, loading, error, and pagination
behavior if required by the approved product scope.

**Acceptance criteria:** - Vendor users see only deliveries they are
permitted to access. - Delivery details reflect backend state. -
Refreshing the page does not lose persisted records. - Status labels are
consistent with the approved workflow.

**Evidence:** End-to-end list and detail tests.

## 7. Phase 3 --- Core location clarification and verification

**Goal:** Deliver the core Wámi AI experience without depending on
voice.

### T-009 --- Define and implement the verification state machine

**Suggested owner:** Hermes\
**Dependencies:** Approved PRD, database schema, and API specification

**Scope:** - Define allowed verification states and transitions. -
Implement backend transition validation. - Record state-changing events
and their actor. - Ensure AI output cannot directly mark a destination
verified.

**Acceptance criteria:** - Only documented transitions are accepted. -
Invalid transitions are rejected. - A location cannot become verified
solely because an AI model or geocoder returned a result. - Confirmation
events are attributable and auditable.

**Evidence:** Unit and API tests for valid and invalid transitions.

### T-010 --- Build customer location clarification interface

**Suggested owner:** Antigravity\
**Dependencies:** T-009; approved customer UI and API contract

**Scope:** - Provide a secure customer entry point to the relevant
verification session. - Allow the customer to describe a destination in
natural language. - Display conversation history and clarification
prompts. - Provide clear retry and error states.

**Acceptance criteria:** - The customer can open only the intended
verification session. - The original description is submitted and
preserved. - The customer can respond to clarification questions. - The
interface works on mobile and desktop.

**Evidence:** Mobile and desktop walkthrough plus end-to-end test.

### T-011 --- Implement conversation session and message API

**Suggested owner:** Hermes\
**Dependencies:** T-009; approved API and database contracts

**Scope:** - Create and retrieve authorised conversation sessions. -
Store messages with role, channel, timestamp, and language metadata as
defined by the schema. - Enforce session ownership and access rules. -
Return stable, documented response structures.

**Acceptance criteria:** - Messages persist and can be retrieved in the
correct order. - A user cannot read or write another customer's
session. - Duplicate or retried requests are handled according to the
API contract. - Error responses are consistent.

**Evidence:** API integration and access-control tests.

### T-012 --- Implement location clue extraction and clarification orchestration

**Suggested owner:** Hermes\
**Dependencies:** T-011; approved AI agent specification; selected LLM
adapter

**Scope:** - Extract structured location clues from a customer
message. - Validate model output against a strict schema. - Detect
insufficient or ambiguous information. - Generate a relevant
clarification question when needed. - Preserve the original customer
text.

**Acceptance criteria:** - Structured output is validated before use. -
Invalid model output is handled safely. - Ambiguous descriptions trigger
clarification rather than fabricated precision. - Model output cannot
execute privileged actions or change verification state. - Provider
errors leave the conversation recoverable.

**Evidence:** Test cases covering clear descriptions, ambiguous
descriptions, malformed model output, and provider failure.

### T-013 --- Integrate location search and candidate normalisation

**Suggested owner:** Hermes\
**Dependencies:** T-012; approved mapping provider and location data
contract

**Scope:** - Implement the location provider adapter. - Convert
validated clues into provider queries. - Normalise candidate results for
the application. - Preserve provider identifiers and required
attribution metadata. - Handle zero, one, and multiple candidates.

**Acceptance criteria:** - Provider results are represented in a stable
internal format. - No-result and provider-error cases are
distinguishable. - The system does not treat the first result as
confirmed. - Candidate precision is not overstated. - Provider
credentials remain server-side.

**Evidence:** Adapter tests using mocked responses and a controlled
live-provider test.

### T-014 --- Implement candidate review and explicit customer confirmation

**Suggested owner:** Antigravity\
**Dependencies:** T-009, T-010, T-013

**Scope:** - Display candidate locations with enough context for
customer review. - Allow selection, rejection, and further
clarification. - Submit confirmation through an authorised backend
operation. - Display the final verification outcome.

**Acceptance criteria:** - The customer can distinguish suggested
candidates from a confirmed destination. - A rejected candidate does not
become verified. - Confirmation is recorded only after the required
explicit customer action. - The confirmed result is visible to
authorised vendor users. - Repeated confirmation requests do not create
inconsistent state.

**Evidence:** End-to-end tests for select, reject, retry, and confirm
paths.

## 8. Phase 4 --- Rider workflow

**Goal:** Make the confirmed destination useful to the person completing
the delivery.

### T-015 --- Implement rider assignment and authorised delivery access

**Suggested owner:** Hermes\
**Dependencies:** T-007, T-006; approved rider permissions and workflow

**Scope:** - Implement the approved assignment mechanism. - Restrict
rider access to assigned deliveries and permitted fields. - Record
assignment changes.

**Acceptance criteria:** - Only authorised vendor users or approved
workflows can assign riders. - A rider cannot access unrelated
deliveries. - Assignment changes are auditable. - Invalid assignments
are rejected.

**Evidence:** Permission and assignment integration tests.

### T-016 --- Build rider delivery detail experience

**Suggested owner:** Antigravity\
**Dependencies:** T-015, T-014

**Scope:** - Display assigned delivery details. - Display the
customer-confirmed destination and relevant navigation information. -
Make unverified or uncertain location status explicit. - Provide
responsive rider views.

**Acceptance criteria:** - Riders see only assigned deliveries. -
Confirmed destination details are clearly distinguished from unverified
clues. - The interface does not imply a destination is confirmed when it
is not. - The experience is usable on a mobile device.

**Evidence:** Mobile walkthrough and access-control end-to-end test.

## 9. Phase 5 --- Multilingual capability

**Goal:** Support the four target languages with evidence-based
capability claims.

### T-017 --- Establish language handling and evaluation set

**Suggested owner:** Hermes\
**Dependencies:** T-012

**Scope:** - Define language metadata and language-selection behavior. -
Create representative test utterances for English, Yoruba, Nigerian
Pidgin, and Hausa. - Include informal directions, landmarks, ambiguity,
and code-switching examples where appropriate. - Define evaluation
criteria for extraction and response quality.

**Acceptance criteria:** - Test examples exist for all four target
languages. - Language metadata is preserved through the conversation
lifecycle. - Evaluation distinguishes text understanding from speech
capability. - Known limitations are documented.

**Evidence:** Versioned evaluation dataset and evaluation report.

### T-018 --- Implement multilingual prompt and response behavior

**Suggested owner:** Hermes\
**Dependencies:** T-017; selected LLM provider

**Scope:** - Configure language-aware prompts and response behavior. -
Keep structured extraction output language-independent where
appropriate. - Preserve names, landmarks, and original text. - Handle
uncertainty and code-switching conservatively.

**Acceptance criteria:** - The application can respond in each target
language for the tested text scenarios. - Location clues are not
silently lost during translation or normalisation. - Unsupported or
low-confidence behavior is handled transparently. - Quality results and
limitations are recorded per language.

**Evidence:** Evaluation results for each target language.

## 10. Phase 6 --- Real outbound AI phone call

**Goal:** Connect an actual telephone call to the same verification
workflow used by text.

### T-019 --- Evaluate and select telephony and speech providers

**Suggested owner:** Hermes\
**Dependencies:** T-017

**Scope:** - Evaluate providers for Nigerian outbound calling, webhook
support, pricing, setup requirements, and operational constraints. -
Evaluate speech recognition and speech synthesis separately for the
target languages. - Record a recommended provider combination and
fallback plan. - Do not commit to a provider based on marketing claims
alone.

**Acceptance criteria:** - A provider decision record includes evidence,
limitations, and cost considerations. - The selected path can be tested
with an authorised number. - Language capability claims are based on
actual test results. - The project owner approves paid services and
provider commitments.

**Evidence:** Provider comparison and approved decision record.

### T-020 --- Implement secure call initiation and provider callbacks

**Suggested owner:** Hermes\
**Dependencies:** T-019, T-011

**Scope:** - Initiate calls through a server-side provider adapter. -
Authenticate and validate provider callbacks. - Associate call events
with the correct customer and conversation session. - Handle duplicate
events and retry behavior safely.

**Acceptance criteria:** - Only authorised application operations can
initiate calls. - Invalid provider callbacks are rejected. - Call events
are idempotently processed. - Provider credentials are not exposed to
the browser. - Call status is persisted and recoverable.

**Evidence:** Webhook signature tests and controlled call lifecycle
tests.

### T-021 --- Connect speech to the shared conversation engine

**Suggested owner:** Antigravity\
**Dependencies:** T-012, T-018, T-020

**Scope:** - Connect inbound speech transcription to the existing
conversation engine. - Send generated responses to the selected speech
synthesis service. - Preserve conversation state across turns. - Handle
silence, low-confidence transcription, interruptions, and provider
failures according to the selected provider capabilities.

**Acceptance criteria:** - A controlled call can exchange multiple turns
with the shared conversation engine. - Voice and web text use the same
verification rules. - Low-confidence speech does not trigger an unsafe
location confirmation. - The system can recover or end the call
gracefully.

**Evidence:** Recorded test procedure and controlled end-to-end call
results. Recording actual calls must follow the approved consent and
retention policy.

### T-022 --- Build call status and fallback experience

**Suggested owner:** Antigravity\
**Dependencies:** T-020, T-021

**Scope:** - Display call requested, ringing, connected, completed, and
failed states where supported. - Provide a text fallback when a call
cannot be completed. - Show an understandable outcome to the vendor and
customer.

**Acceptance criteria:** - Call failures do not lose the verification
session. - The user can continue through an approved alternative
channel. - The UI reflects persisted call state rather than assuming
success. - Duplicate call actions are prevented or handled safely.

**Evidence:** End-to-end tests for successful and failed call paths.

## 11. Phase 7 --- Hardening and hackathon readiness

**Goal:** Validate the complete product path and prepare a reliable
demonstration.

### T-023 --- Security and data-isolation review

**Suggested owner:** Hermes\
**Dependencies:** Core workflow implemented

**Scope:** - Review authentication, authorisation, RLS, customer session
access, rider access, webhook security, and secret handling. - Test
cross-organisation and cross-user access attempts. - Review logging for
unnecessary personal data.

**Acceptance criteria:** - Critical access-control tests pass. - No
privileged secrets are exposed in the client. - Webhook verification is
enabled for supported providers. - Findings are documented and critical
issues are fixed before public demonstration.

**Evidence:** Security review checklist and test results.

### T-024 --- End-to-end product validation

**Suggested owner:** Antigravity\
**Dependencies:** T-014, T-016, T-022

**Scope:** - Test the complete vendor-to-customer-to-rider journey. -
Validate representative Kwara location descriptions. - Test text and
voice paths. - Test all target languages to the level actually
implemented. - Verify failure and fallback paths.

**Acceptance criteria:** - A delivery can be created. - A customer can
clarify a destination. - Location candidates can be reviewed. - Explicit
confirmation is recorded. - An authorised rider can see the confirmed
destination. - The voice path works in the demonstrated configuration,
or the demo clearly uses the tested fallback. - No unverified location
is presented as confirmed.

**Evidence:** Repeatable end-to-end test script and results.

### T-025 --- Prepare the live demonstration

**Suggested owner:** Project owner with Antigravity\
**Dependencies:** T-024

**Scope:** - Prepare a realistic demonstration scenario with a
consenting participant. - Verify phone connectivity and provider account
readiness. - Prepare a backup text-only demonstration. - Prepare sample
data that does not expose real customer information. - Rehearse the
complete demonstration and recovery path.

**Acceptance criteria:** - The demo can be repeated reliably. - Consent
is obtained for any live call and any recording. - No real private
customer data is used in sample screens. - A tested backup path is
available. - Claims made during the presentation match demonstrated
capability.

**Evidence:** Rehearsal checklist and approved demo script.

## 12. Recommended dependency sequence

The phases are ordered to reduce rework. Within a phase, independent
tasks may run in parallel only when their contracts and file ownership
are clear.

``` text
T-001 Repository baseline
   |
T-002 Developer setup
   | \
   |  T-003 Quality checks
   |
T-004 Application shell
   |
T-005 Authentication
   |
T-006 Authorisation
   |
T-007 Delivery creation
   |
T-008 Delivery views
   |
T-009 Verification state machine
   | \
   |  T-011 Conversation API
   |       |
   |      T-012 AI clarification
   |       |
   |      T-013 Location search
   |       |
   +------T-010 Customer interface
           |
          T-014 Candidate confirmation
           |
          T-015 Rider assignment
           |
          T-016 Rider experience

T-017 Language evaluation
   |
T-018 Multilingual behavior

T-019 Provider evaluation
   |
T-020 Call lifecycle
   |
T-021 Voice conversation
   |
T-022 Call fallback

Core workflow + voice
   |
T-023 Security review
   |
T-024 End-to-end validation
   |
T-025 Live demonstration
```

The diagram is a simplified dependency view. The task descriptions and
approved API contracts determine the actual order when implementation
details are known.

## 13. First recommended sprint

Do not activate all tasks at once. Begin with a small foundation sprint.

  Priority   Task                                 Suggested owner
  ---------- ------------------------------------ -----------------
  1          T-001 Repository baseline            Antigravity
  2          T-002 Developer setup                Antigravity
  3          T-003 Quality and CI checks          Hermes
  4          T-004 Responsive application shell   Antigravity
  5          T-005 Authentication integration     Hermes

T-006 should begin only after the identity and membership model is
confirmed. If the current repository already contains any of these
capabilities, inspect and test them rather than rebuilding them.

## 14. Task activation template

Copy this template when assigning an individual task. Keep one owner per
task.

### Task: \[ID\] --- \[Short title\]

**Owner:**\
**Status:** Not started / Ready / In progress / Blocked / In review /
Done\
**Branch:**\
**Dependencies:**

**Purpose:**\
What user or system outcome does this task deliver?

## **Specifications to read:**

-   

## **Scope:**

-   

## **Out of scope:**

-   

## **Interface or data contract:**

-   

**Acceptance criteria:** - \[ \] - \[ \] - \[ \]

## **Required tests:**

-   

**Handoff must include:** - Changed files and summary. - Branch and
commit reference. - Exact commands run and test results. - Known
limitations and follow-up work. - Updated `state.md` entry.

## 15. Rules for changing this plan

-   The project owner approves priority changes and scope changes.
-   Contributors may recommend splitting or combining tasks when
    repository evidence justifies it.
-   Update dependencies when an interface or architecture decision
    changes.
-   Mark a task `Blocked` when a required decision, credential, provider
    capability, or upstream task is unavailable.
-   Do not mark a task `Done` until its acceptance criteria and required
    checks pass.
-   Record tasks discovered during implementation rather than silently
    expanding an existing task.

## 16. Open decisions before task activation

The following must be checked against the existing project
specifications and repository:

1.  The exact initial authentication method and onboarding flow.
2.  The approved delivery and verification status model.
3.  The exact database tables and RLS policy design.
4.  The API contract for customer verification links and sessions.
5.  The selected LLM and its structured-output capabilities.
6.  Mapping coverage and provider terms for Nigerian locations.
7.  Nigerian outbound telephony availability and provider requirements.
8.  Speech recognition and synthesis quality for English, Yoruba,
    Nigerian Pidgin, and Hausa.
9.  The permitted call recording, transcript, and data retention policy.
10. The actual hackathon demonstration scope and time available.

Do not assume every planned capability must be production-complete for
the first demonstration. Prioritise a reliable end-to-end path and
clearly label capabilities that remain experimental.

------------------------------------------------------------------------

**End of Document 11**

**Next recommended action:** Review the task list against the current
repository and specifications, then activate T-001 or the earliest task
that is not already complete.
