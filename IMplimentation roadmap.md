# Wámi AI
## Document 06: Implementation Roadmap and AI Agent Instructions

**Project:** Wámi AI  
**Stack:** Next.js, TypeScript, FastAPI, Python, Supabase  
**Initial market:** Kwara State, Nigeria  
**Supported languages:** English, Yoruba, Nigerian Pidgin, Hausa  
**Document status:** Implementation blueprint

---

## 1. Implementation objective

Build Wámi AI in small, testable stages, starting with a working delivery address clarification flow before adding advanced voice capabilities.

The first working version must allow:

1. A vendor to create a delivery.
2. A customer to describe their location in natural language.
3. Wámi AI to interpret the description and identify missing details.
4. The system to ask useful clarification questions.
5. The system to search for possible location candidates.
6. The customer to review and explicitly confirm a candidate.
7. The vendor or rider to receive the confirmed delivery location.

Voice calling is an enhancement to this flow. The core product must still work if the voice provider is unavailable.

## 2. Recommended repository structure

Use a monorepo so the frontend, backend, database migrations, and project documentation remain in one repository.

```text
wami-ai/
│
├── apps/
│   ├── web/
│   │   ├── src/
│   │   │   ├── app/
│   │   │   ├── components/
│   │   │   ├── features/
│   │   │   │   ├── authentication/
│   │   │   │   ├── deliveries/
│   │   │   │   ├── customers/
│   │   │   │   ├── conversations/
│   │   │   │   ├── locations/
│   │   │   │   └── dashboard/
│   │   │   ├── hooks/
│   │   │   ├── lib/
│   │   │   └── types/
│   │   ├── public/
│   │   ├── package.json
│   │   └── .env.example
│   │
│   └── api/
│       ├── app/
│       │   ├── main.py
│       │   ├── core/
│       │   ├── api/
│       │   │   └── v1/
│       │   ├── models/
│       │   ├── schemas/
│       │   ├── repositories/
│       │   ├── services/
│       │   ├── agents/
│       │   ├── providers/
│       │   └── tests/
│       ├── pyproject.toml
│       └── .env.example
│
├── supabase/
│   ├── migrations/
│   ├── seed.sql
│   └── config.toml
│
├── docs/
│   ├── 01-product-requirements.md
│   ├── 02-system-architecture.md
│   ├── 03-ai-agent-architecture.md
│   ├── 04-database-schema.md
│   ├── 05-api-specification.md
│   └── 06-implementation-roadmap.md
│
├── scripts/
├── .github/
│   └── workflows/
├── AGENTS.md
├── state.md
├── README.md
├── .gitignore
└── .env.example
```

### Repository rules

- `apps/web` contains the user interface.
- `apps/api` contains backend business logic and AI orchestration.
- `supabase/migrations` contains version controlled database changes.
- `docs` contains the approved project specifications.
- `AGENTS.md` contains persistent instructions for coding agents.
- `state.md` records the current implementation status.
- `.env.example` documents required environment variable names without containing real secrets.

Do not put business logic in frontend components. Do not allow the frontend to communicate directly with private provider credentials.

## 3. Technology responsibilities

| Technology | Responsibility |
|---|---|
| Next.js | Vendor, customer and rider interfaces |
| TypeScript | Frontend type safety |
| FastAPI | Backend API and business logic |
| Python | AI orchestration and provider integrations |
| Supabase Auth | User authentication |
| Supabase PostgreSQL | Application data |
| Supabase RLS | Database access restrictions |
| Mapping provider | Location search and candidate coordinates |
| LLM provider adapter | Language understanding and structured extraction |
| Speech provider adapter | Speech to text and text to speech |
| Telephony adapter | Phone calls and call events |

Use FastAPI as the authority for business operations. Next.js should call the FastAPI API for delivery, conversation, location and verification operations.

Generate or maintain frontend API types from the backend OpenAPI contract where practical. Avoid maintaining two conflicting versions of the same API schema.

## 4. Development environment

### Required software

Install:

- Node.js, using a supported LTS release.
- pnpm.
- Python, using a supported version compatible with the selected dependencies.
- Git.
- Docker or a compatible container runtime.
- Supabase CLI.
- A code editor such as VS Code.
- Antigravity and/or Hermes Agent.

Pin project dependency versions. Do not let different development machines silently use incompatible versions.

### Environment variables

Create separate environment files for the frontend and backend.

**Frontend `.env.example`**

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
```

**Backend `.env.example`**

```env
APP_ENV=development
APP_NAME=Wami AI
API_V1_PREFIX=/api/v1

SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
SUPABASE_JWT_SECRET=

LLM_PROVIDER=
LLM_API_KEY=
LLM_MODEL=

MAPS_PROVIDER=
MAPS_API_KEY=

STT_PROVIDER=
STT_API_KEY=

TTS_PROVIDER=
TTS_API_KEY=

TELEPHONY_PROVIDER=
TELEPHONY_API_KEY=
TELEPHONY_WEBHOOK_SECRET=
```

These are configuration placeholders. The exact variables must be adapted to the selected provider's official documentation.

**Security rules:**

1. Never commit `.env` files containing secrets.
2. Never expose service role keys in browser code.
3. Never put private LLM, mapping, speech or telephony credentials in `NEXT_PUBLIC_` variables.
4. Use separate development and production credentials.
5. Rotate credentials if they are accidentally exposed.
6. Validate all incoming webhook signatures.

## 5. Initial setup commands

Run these commands from the project root when creating the repository.

### Frontend

```bash
pnpm create next-app@latest apps/web
```

Choose TypeScript and the App Router. Configure the remaining options consistently with the project.

### Backend

Create the Python application directory and initialize its project configuration.

```bash
mkdir -p apps/api
cd apps/api
python -m venv .venv
```

Activate the environment:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS or Linux
source .venv/bin/activate
```

Install the initial backend dependencies:

```bash
pip install fastapi uvicorn pydantic pydantic-settings
pip install pytest httpx
```

Add dependencies to the project's chosen package management configuration and pin versions before sharing the project.

### Supabase

From the repository root:

```bash
supabase init
supabase start
supabase status
```

Use migration files for schema changes. Test migrations locally before applying them to a hosted environment.

The Supabase CLI supports local development, migrations, seed data and generated database types. See the official [Supabase local development guide](https://supabase.com/docs/guides/local-development) and [migration guide](https://supabase.com/docs/guides/local-development/database-migrations).

## 6. Implementation milestones

Build the product in the order below. Each milestone should produce something demonstrable.

### Milestone 1: Project foundation

**Tasks**

- Create the repository.
- Configure Next.js and FastAPI.
- Configure Supabase.
- Add environment templates.
- Add formatting and linting.
- Add a basic health endpoint.
- Confirm the frontend can reach the backend.

**Acceptance criteria**

- Frontend starts locally.
- Backend starts locally.
- `GET /health` returns a successful response.
- No secrets are committed.
- Setup instructions work on a fresh clone.

### Milestone 2: Authentication and user roles

**Tasks**

- Configure Supabase Auth.
- Implement backend JWT validation.
- Create user profiles.
- Support vendor, rider, customer and admin roles.
- Add authorization checks.

**Acceptance criteria**

- Users can sign in and sign out.
- Backend identifies the authenticated user.
- Users cannot access another user's restricted records.
- Role permissions are tested.

### Milestone 3: Vendor delivery creation

**Tasks**

- Build vendor dashboard.
- Build customer information form.
- Create delivery API.
- Store delivery records.
- Add delivery status management.

**Acceptance criteria**

- A vendor can create a delivery.
- The delivery is stored in Supabase.
- The vendor can view their deliveries.
- Another vendor cannot access the record without authorization.

### Milestone 4: Customer address collection

**Tasks**

- Build a customer address input interface.
- Store the original address description.
- Create a conversation session.
- Display conversation messages.
- Support English and Nigerian Pidgin as initial conversation languages.

**Acceptance criteria**

- Customer can submit a natural language description.
- Original wording is preserved.
- Conversation history is associated with the correct delivery.
- The system does not silently replace the customer's description.

### Milestone 5: AI address understanding

**Tasks**

- Implement the LLM provider interface.
- Implement structured address extraction.
- Extract landmarks, neighbourhoods, directions and missing information.
- Implement clarification question generation.
- Add provider error handling.

**Acceptance criteria**

- AI returns schema validated output.
- Missing details are identified.
- The system asks targeted questions.
- Unsupported location claims are rejected.
- The application remains usable when the LLM provider fails.

### Milestone 6: Location search

**Tasks**

- Implement mapping provider interface.
- Search using extracted location information.
- Store returned candidates separately.
- Display candidate details and map position.
- Support customer supplied GPS coordinates where permission is granted.

**Acceptance criteria**

- Coordinates originate from a mapping provider or customer supplied GPS.
- Candidate results are stored with their source.
- The system does not treat a search result as a verified address.
- No fabricated coordinates are displayed.

### Milestone 7: Customer confirmation

**Tasks**

- Build candidate confirmation interface.
- Implement confirm, reject and escalate actions.
- Store confirmation events.
- Connect verification status to delivery status.

**Acceptance criteria**

- Customer can review a candidate.
- Customer can explicitly confirm or reject it.
- Only an authorized confirmation action can mark the address verified.
- Confirmation is recorded with a timestamp and relevant session details.

### Milestone 8: Voice integration

**Tasks**

- Select and validate a speech to text provider.
- Select and validate a text to speech provider.
- Select and validate a telephony provider.
- Implement outbound call initiation.
- Process provider webhooks.
- Connect call transcripts to the correct conversation.
- Test English and Nigerian Pidgin first, then Yoruba and Hausa.

**Acceptance criteria**

- A test call can be initiated.
- The customer can hear the AI response.
- Customer speech is transcribed.
- The conversation remains linked to the correct delivery.
- Failed calls can fall back to text.
- The system does not claim a call succeeded without provider confirmation.

### Milestone 9: Rider interface

**Tasks**

- Build rider dashboard.
- Show assigned deliveries.
- Display confirmed destination information.
- Display original location description and useful landmarks.
- Add delivery status updates.

**Acceptance criteria**

- Rider can see only authorized assigned deliveries.
- Rider can access confirmed location information.
- Unconfirmed candidates are clearly labelled.
- Delivery status changes are recorded.

### Milestone 10: Demo readiness

**Tasks**

- Prepare realistic test deliveries.
- Test the complete customer journey.
- Test poor network and provider failure scenarios.
- Prepare a fallback prerecorded or simulated conversation only if clearly labelled as a simulation.
- Prepare the presentation and demo environment.

**Acceptance criteria**

- The complete flow can be demonstrated repeatedly.
- No real customer data is exposed.
- No fake verification is presented as genuine.
- The demo has a reliable fallback if voice services fail.

## 7. Prioritisation for the hackathon

Do not attempt to build every feature at once.

The most important deliverable is one complete vertical slice:

**Vendor creates delivery → customer describes location → AI asks clarification → system finds candidate → customer confirms → rider sees destination.**

Prioritise the work in this order:

| Priority | Feature | Importance |
|---|---|---|
| P0 | Delivery creation | Essential |
| P0 | Address conversation | Essential |
| P0 | AI extraction and clarification | Essential |
| P0 | Location candidate search | Essential |
| P0 | Customer confirmation | Essential |
| P1 | Vendor dashboard polish | High |
| P1 | Rider interface | High |
| P1 | Live AI phone call | High impact, integration dependent |
| P2 | Advanced analytics | Later |
| P2 | Multiple logistics integrations | Later |
| P2 | Advanced admin tools | Later |

If time becomes limited, finish the P0 flow before adding more features.

## 8. AI provider architecture

Keep integrations behind interfaces so providers can be changed without rewriting the application.

Suggested structure:

```text
providers/
│
├── llm/
│   ├── base.py
│   └── selected_provider.py
│
├── speech_to_text/
│   ├── base.py
│   └── selected_provider.py
│
├── text_to_speech/
│   ├── base.py
│   └── selected_provider.py
│
├── telephony/
│   ├── base.py
│   └── selected_provider.py
│
└── maps/
    ├── base.py
    └── selected_provider.py
```

The base interfaces define what the application needs. Provider implementations handle the provider's specific API.

Do not write provider integration code based on guessed endpoint names, guessed SDK methods or assumed language support. Read the official provider documentation and test a minimal integration before adopting it.

## 9. Coding agent instructions

Antigravity and Hermes Agent should act as implementation assistants, not independent product architects.

Every coding agent must follow these rules:

1. Read `AGENTS.md` before changing code.
2. Read the relevant architecture and API documents.
3. Read `state.md` to understand the current implementation.
4. Inspect the existing repository before creating or replacing files.
5. Work on one clearly defined task at a time.
6. Preserve existing working functionality.
7. Do not introduce a new provider without approval.
8. Do not invent API endpoints, database fields or provider capabilities.
9. Add tests for new business logic.
10. Do not weaken authentication, authorization or RLS policies to make a feature work.
11. Do not place secrets in source code.
12. Update documentation when an implementation changes an approved contract.
13. Update `state.md` after completing a task.
14. Report blockers instead of silently making major architectural decisions.

### Antigravity workflow

Use Antigravity to:

- Inspect the codebase.
- Plan a specific implementation task.
- Implement a small feature.
- Run tests and inspect errors.
- Review changes before accepting them.

Give it a clear task and ask it to inspect the relevant files before editing.

### Hermes Agent workflow

Use Hermes Agent for:

- Working through defined implementation tickets.
- Reviewing backend and AI orchestration code.
- Writing tests.
- Checking API contracts.
- Finding inconsistencies between documentation and implementation.
- Producing implementation summaries.

Do not let two agents edit the same files simultaneously unless you have a deliberate coordination process.

## 10. Root AGENTS.md template

Create this file at the repository root.

```md
# Wámi AI Agent Instructions

## Project purpose

Wámi AI helps customers describe and confirm delivery locations
using natural language, multilingual conversations and location
intelligence.

## Approved stack

Frontend: Next.js and TypeScript
Backend: FastAPI and Python
Database: Supabase PostgreSQL
Authentication: Supabase Auth

## Required reading

Before making changes, read:

1. README.md
2. state.md
3. Relevant documents in docs/
4. Relevant code and tests

## Architecture rules

1. Keep business logic in the FastAPI backend.
2. Keep frontend components focused on presentation and interaction.
3. Use provider interfaces for LLM, maps, speech and telephony.
4. Validate all external data.
5. Keep location candidates separate from verified addresses.
6. Require explicit customer confirmation before verification.
7. Enforce authentication and authorization on protected operations.

## AI safety rules

1. Never invent coordinates.
2. Never invent landmarks.
3. Never claim an address is verified without a valid confirmation event.
4. Preserve the customer's original address description.
5. Treat mapping results as candidates, not confirmed truth.
6. Do not expose another customer's conversation.
7. Do not store unrestricted internal model reasoning.

## Development rules

1. Inspect before editing.
2. Work on one task at a time.
3. Avoid unrelated refactoring.
4. Add or update tests.
5. Run relevant checks before reporting completion.
6. Do not commit secrets.
7. Do not silently change API contracts.
8. Update state.md after completing work.

## Completion report

At the end of each task, report:

- What changed
- Files created or modified
- Tests executed
- Test results
- Known limitations
- Remaining work
```

## 11. state.md template

This file helps both coding agents understand what has already been implemented.

```md
# Wámi AI Development State

## Current milestone

Milestone 1: Project foundation

## Completed

- [ ] Repository created
- [ ] Next.js configured
- [ ] FastAPI configured
- [ ] Supabase initialized
- [ ] Environment templates created
- [ ] Health endpoint implemented

## In progress

Nothing currently assigned.

## Blocked

No known blockers.

## Current architecture decisions

- Next.js frontend
- FastAPI backend
- Supabase database and authentication
- Provider independent AI architecture
- Customer confirmation required for address verification

## Known limitations

Provider integrations have not been confirmed until
their official APIs and capabilities are tested.

## Next task

Create the initial repository structure and verify
that the frontend and backend run locally.

## Last updated

Update this field after each completed task.
```

## 12. Standard task template

Use this template when assigning work to Antigravity or Hermes.

```md
# Task: [Task name]

## Objective

Describe exactly what needs to be implemented.

## Relevant documents

List the architecture, database and API documents
that apply to this task.

## Requirements

1. Requirement one
2. Requirement two
3. Requirement three

## Constraints

- Do not change unrelated features.
- Follow the approved architecture.
- Do not invent provider APIs.
- Do not expose secrets.
- Preserve existing authorization rules.

## Acceptance criteria

- [ ] Expected behaviour works.
- [ ] Invalid input is handled.
- [ ] Authorization is enforced.
- [ ] Tests have been added.
- [ ] Relevant tests pass.
- [ ] Documentation is updated if needed.
- [ ] state.md is updated.

## Final report

Explain what changed, tests performed,
known issues and remaining work.
```

## 13. Testing strategy

Testing should cover the product's most important risks.

### Backend tests

Test:

- Authentication and permissions.
- Delivery creation.
- Address extraction.
- Missing information detection.
- Clarification question generation.
- Mapping candidate storage.
- Customer confirmation.
- Conversation ownership.
- Provider failure handling.
- Webhook signature verification.

### Frontend tests

Test:

- Sign in and sign out.
- Vendor delivery creation.
- Customer address submission.
- Conversation display.
- Candidate review.
- Confirmation and rejection.
- Rider delivery view.

### AI evaluation tests

Build a small test dataset containing realistic Nigerian address descriptions.

Example test inputs:

```text
My house dey behind the filling station for Tanke.

I stay close to the big market, after the second junction.

The house is opposite the blue gate near the school.

You go reach my street after the mosque, turn left.

My house dey around Oja Oba, ask for the white building.
```

Evaluate:

- Correct language identification.
- Landmark extraction.
- Direction extraction.
- Missing information detection.
- Quality of clarification questions.
- Structured response validity.
- Unsupported location claims.

Treat evaluation percentages as measured results only after running the tests. Do not present targets as achieved performance.

### Security tests

Verify that:

- A vendor cannot access another vendor's deliveries.
- A rider cannot access unassigned deliveries.
- A customer cannot confirm another customer's address.
- Private credentials never appear in browser responses.
- Invalid webhook requests are rejected.

## 14. Definition of Done

A task is complete only when:

- The requested feature works.
- It follows the approved architecture.
- Input validation is implemented.
- Authentication and permissions are enforced where required.
- Tests are added and relevant checks pass.
- Existing features still work.
- Documentation is updated where necessary.
- `state.md` reflects the actual implementation.
- Known limitations are reported honestly.

## 15. First implementation ticket

Do not begin by building the AI agent. Start with the project foundation.

**Ticket 001: Create the Wámi AI monorepo foundation**

Objective:

Create the repository structure and configure the Next.js frontend, FastAPI backend and Supabase local development environment.

Acceptance criteria:

- [ ] Create the repository structure.
- [ ] Initialize the Next.js TypeScript application.
- [ ] Initialize the FastAPI application.
- [ ] Add a backend health endpoint.
- [ ] Initialize Supabase.
- [ ] Add `.env.example` files.
- [ ] Add `.gitignore`.
- [ ] Add `AGENTS.md`.
- [ ] Add `state.md`.
- [ ] Write setup instructions in `README.md`.
- [ ] Confirm frontend and backend start locally.
- [ ] Confirm no secrets are committed.

**Do not start Ticket 002 until Ticket 001 is working.**

---

## Final implementation principle

Build Wámi AI around one reliable promise: help a delivery customer explain where they are, understand the location details, and confirm the correct destination.

The AI conversation is the intelligence layer. The backend is the authority. The mapping service supplies location candidates. The customer supplies the final confirmation.

That separation is what makes the product useful, testable and trustworthy.