# Wámi AI

**Wámi AI** is a proposed AI powered location clarification and verification platform for delivery experiences in Nigeria.

It helps customers turn informal address descriptions into clearer, reviewable destination options. Customers can describe a location using nearby landmarks, streets, local directions, or familiar places. The system can interpret those clues and suggest candidate locations for the customer to review and confirm.

> **Project status:** Wámi AI is under development. The features and architecture described here are product goals, not a claim that every feature is already implemented.

## The problem

In many Nigerian communities, a delivery address may be described through landmarks, local names, directions, or verbal explanations rather than a precise street address. This can make it difficult for delivery teams to identify the intended destination confidently.

A map pin alone may not capture the local context a customer uses to explain where they are.

## The proposed solution

Wámi AI is designed to:

1. Let a customer describe their destination naturally.
2. Interpret useful location clues such as landmarks, nearby roads, and local descriptions.
3. Search for possible matching locations.
4. Present candidate locations with clear explanations.
5. Ask the customer to review and explicitly confirm the intended destination.
6. Share the confirmed destination and relevant delivery context with the delivery workflow.

**Important distinction:** an AI suggested location is not a verified destination. A location becomes customer confirmed only after the customer explicitly selects or confirms it. The original customer description should remain available as context.

## Intended user journey

1. A customer creates or opens a delivery request.
2. The customer enters an address or describes the destination in their own words.
3. Wámi AI asks follow up questions when the description is unclear.
4. The system extracts location clues and searches for candidate places.
5. The customer reviews the candidates and confirms the correct destination.
6. The delivery request records the confirmation state and relevant location details.
7. The rider uses the confirmed information and original local directions to complete the delivery.

The exact screens and workflow may change as the product is implemented and tested.

## Intended users

- **Customers** who need to describe a destination that is difficult to express as a conventional address.
- **Riders and delivery personnel** who need clear destination information and useful local context.
- **Delivery operators** who need visibility into whether a destination is suggested, awaiting confirmation, or customer confirmed.

## Target languages

The initial language targets are:

| Language | Code |
|---|---|
| English | `en` |
| Yoruba | `yo` |
| Nigerian Pidgin | `pcm` |
| Hausa | `ha` |

Language support should be evaluated with real examples from speakers. Do not assume that a translated prompt or a successful model response proves that the complete experience works well in that language.

## Product principles

- **Customer confirmation matters.** Never present an AI suggestion as a customer verified destination.
- **Keep the original description.** Preserve the customer's words and local directions alongside structured location data.
- **Ask when uncertain.** Request clarification rather than silently guessing.
- **Make status visible.** Distinguish suggested, pending confirmation, and customer confirmed locations throughout the product.
- **Protect personal information.** Limit access to customer and delivery data to authorised users and services.
- **Design for local context.** Support landmarks, informal descriptions, and the language people naturally use.
- **Be honest about capability.** Do not claim that a location, call, language, or integration works until it has been tested.

## Planned capabilities

The following capabilities are part of the product direction. Their implementation status should be tracked in [`state.md`](./state.md).

- Customer authentication and role based access.
- Delivery request creation, listing, and detail views.
- A location clarification conversation.
- Extraction of landmarks and other useful location clues.
- Search for candidate locations using a mapping or places provider.
- Customer review and explicit confirmation of a candidate destination.
- Rider assignment and rider facing delivery information.
- Multilingual conversation support for the target languages.
- Evaluation of speech and telephony providers for possible voice based clarification.
- Call lifecycle handling and fallback to a text based workflow, if voice is adopted.
- Security, validation, and end to end testing.

## Proposed technology stack

The current preferred stack is:

| Area | Preferred technology |
|---|---|
| Web application | Next.js |
| Backend API | FastAPI |
| Database and authentication | Supabase |
| Language and location intelligence | Provider to be evaluated |
| Maps and places search | Provider to be evaluated |
| Speech and telephony | Provider to be evaluated |

These are preferred choices, not proof that integrations have been configured. External providers should not be treated as approved until the project owner has selected them and their credentials, costs, terms, and technical fit have been reviewed.

## High level architecture

The intended architecture separates the user experience, application API, persistent data, and external intelligence services.

```text
Customer / Rider / Operator
            |
            v
      Next.js web app
            |
            v
       FastAPI API
        /   |    \
       v    v     v
 Supabase  AI   Maps and
 Auth/DB  layer places provider
              |
              v
       Candidate locations
              |
              v
     Customer confirmation
```

If voice interaction is added, speech and telephony services will connect through the backend. Provider webhooks and call state must be validated by the backend before they affect a delivery record.

## Repository structure

The following is a target layout for organising the project. The actual repository may differ while the foundation is being established.

```text
Wami-AI/
├── AGENTS.md
├── README.md
├── state.md
├── package.json                  npm workspaces root (apps/web, packages/api-contracts)
├── apps/
│   ├── web/                      Next.js (App Router) + Tailwind CSS
│   └── api/                      FastAPI service, uv managed
├── packages/
│   └── api-contracts/            shared TypeScript API types and enums
├── supabase/
│   ├── config.toml
│   ├── migrations/               version controlled SQL migrations (0001 initial schema)
│   └── seed.sql
├── Docs/
│   ├── DEVELOPMENT_SETUP.md
│   ├── SPECIFICATION_RECONCILIATION.md
│   ├── ARCHITECTURE_DECISIONS.md
│   ├── PROVIDER_EVALUATION.md
│   ├── IMPLEMENTATION_SEQUENCE.md
│   └── Design/                   frozen design references (HTML prototypes and PNGs)
└── <specification documents at the repository root, e.g. PRD.md,
    technical-architecture.md, Database schema.md, API specification and integration.md>
```

Keep this section aligned with the real repository as folders and applications are created. Do not create empty folders just to match this diagram.

## Getting started

### Prerequisites

| Tool | Version | Notes |
|---|---|---|
| Node.js | 20 or newer | runs `apps/web`; workspace root uses npm workspaces |
| npm | 10 or newer | `pnpm` is not used (see `Docs/ARCHITECTURE_DECISIONS.md`, ADR-001) |
| Python | 3.12 | pinned in `apps/api/.python-version` |
| uv | 0.11 or newer | installs and runs the backend |
| Supabase CLI and Docker | needed to apply migrations | or use `scripts/verify_migrations.sh` with local Postgres |

On Windows PowerShell, `npm.ps1` may be blocked by the execution policy. Use `npm.cmd`
instead, e.g. `npm.cmd install`. The commands below are written for bash and WSL.

### Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/ifeabdulsamad/Wami-AI.git
   cd Wami-AI
   ```

2. Review [`AGENTS.md`](./AGENTS.md) and [`state.md`](./state.md).

3. Install JavaScript dependencies from the repository root (npm workspaces):

   ```bash
   npm install
   ```

4. Install the backend environment:

   ```bash
   cd apps/api
   uv sync
   cd ../..
   ```

5. Create local environment files from the examples. Nothing else is required to start
   the two applications; the placeholders can stay empty at this stage.

   ```bash
   cp apps/web/.env.example apps/web/.env.local
   cp apps/api/.env.example apps/api/.env
   ```

### Running the applications

| Action | Command | Address |
|---|---|---|
| Web app (Next.js) | `npm run dev` | http://localhost:3000 |
| Backend (FastAPI) | `npm run api:dev` | http://localhost:8000 |
| Backend health | `curl http://localhost:8000/api/v1/health` | JSON envelope |
| API docs | open http://localhost:8000/docs | Swagger UI |

`npm run api:dev` runs `uv run --no-sync uvicorn app.main:app --reload --port 8000` inside
`apps/api`. Run `npm run api:sync` (that is `uv sync`) after cloning and whenever backend
dependencies change. The run and test scripts pass `--no-sync` so they start fast and do
not require network access. The web app reads the API base URL from
`NEXT_PUBLIC_API_BASE_URL`, which defaults to `http://localhost:8000/api/v1`.

### Checks

| Check | Command |
|---|---|
| Frontend typecheck | `npm run typecheck` |
| Frontend production build | `npm run build` |
| Backend tests | `npm run api:test` |
| Backend lint and format | `cd apps/api && uv run ruff check . && uv run ruff format --check .` |
| Backend typecheck | `cd apps/api && uv run mypy app` |

CI runs these later; `T-002` only establishes the local commands.

### What exists today

- Monorepo layout: Next.js web app, FastAPI service, shared TypeScript contracts, Supabase
  migrations applied to the hosted development project.
- Vendor deliveries at `/deliveries` and `/deliveries/[id]`, with a customer verification
  link and the customer screen at `/verify/[token]`.
- Customer confirmation loop: GPS position or Nominatim candidates, explicit confirmation,
  audit log. The customer's original description is never overwritten.
- Vendor sign in and registration with Supabase Auth: `/sign-in`, `/register`,
  `/register/business`. The API verifies the access token with Supabase before using it and
  scopes every query to the token's vendor. A development bypass (`DEV_AUTH_BYPASS`,
  development only) remains for local work without keys.
- Location clue extraction by model: the `LLMProvider` adapter over DeepSeek, the extraction
  schema with no coordinate field, the conversation orchestrator (closed next-action
  vocabulary, bounded clarifications, refused backend-only actions) and
  `POST /api/v1/addresses/extract`. See [`Docs/LLM_AND_ORCHESTRATOR.md`](./Docs/LLM_AND_ORCHESTRATOR.md).
- The customer conversation: `POST /api/v1/public/verify/{token}/messages` stores the
  customer's message and the assistant reply in `conversations` and `messages`, moves the
  conversation state along the documented edges, and records every turn in `ai_events`.
  `GET /api/v1/public/verify/{token}/messages` returns the transcript in order. The route
  only talks; searching is still `POST /api/v1/public/verify/{token}/search`.
- Not yet: the customer screen that drives that conversation (T-010), RLS policies for the
  browser anon key (the API uses the server key and scopes queries itself), rider surfaces,
  and voice.

Check [`state.md`](./state.md) for task level status and the checks that actually ran.

### Environment configuration

Environment variable names are documented in the example files:

- `apps/web/.env.example`: browser safe values only (`NEXT_PUBLIC_*`).
- `apps/api/.env.example`: server side configuration, including Supabase, LLM, mapping,
  speech, and telephony credentials.

Never commit `.env`, `.env.local`, or real secrets. Never place service role keys, JWT
secrets, or provider API keys in `NEXT_PUBLIC_*` variables or in `apps/web` client code.

## Development workflow

The project uses a task based workflow with separate work environments for Antigravity and Hermes.

Before starting work:

1. Read [`AGENTS.md`](./AGENTS.md).
2. Read [`state.md`](./state.md).
3. Select an implementation task from [`Implementation Task Breakdown.md`](./Implementation%20Task%20Breakdown.md), or update the path if the document is stored elsewhere.
4. Confirm task ownership and dependencies.
5. Implement and test the smallest complete change.
6. Update the state ledger with evidence, blockers, and handoff details.

Do not assume that a task is complete because code has been written. Record the checks that were actually run and their results.

## Documentation

- [`AGENTS.md`](./AGENTS.md): shared instructions for contributors and coding agents.
- [`state.md`](./state.md): current project status, task progress, blockers, and handoffs.
- [`Docs/DEVELOPMENT_SETUP.md`](./Docs/DEVELOPMENT_SETUP.md): environment, setup, and git workflow.
- [`Docs/SPECIFICATION_RECONCILIATION.md`](./Docs/SPECIFICATION_RECONCILIATION.md): reconciled schema, enums, and API contract (overrides older specs where they conflict).
- [`Docs/IMPLEMENTATION_SEQUENCE.md`](./Docs/IMPLEMENTATION_SEQUENCE.md): active task sequence and owners.
- [`Docs/LLM_AND_ORCHESTRATOR.md`](./Docs/LLM_AND_ORCHESTRATOR.md): LLM provider adapter, extraction schema and orchestrator rules (T-012).
- [`development-workflow-and-agent-coordination.md`](./development-workflow-and-agent-coordination.md): development workflow and agent coordination.
- [`Implementation Task Breakdown.md`](./Implementation%20Task%20Breakdown.md): implementation task breakdown.

## Security and privacy

Location descriptions and delivery details can reveal sensitive information. Implementation should follow these rules:

- Enforce authentication and role based authorisation on protected operations.
- Validate user input and external provider responses on the backend.
- Keep private credentials on the server.
- Avoid logging full addresses, phone numbers, or conversation content unless there is a clear operational need and an appropriate retention policy.
- Restrict access to delivery records to the users who need them.
- Make the location confirmation state explicit and auditable.
- Document data retention and deletion behaviour before production use.

## Roadmap

The implementation plan is organised into these broad stages:

1. Repository foundation and development workflow.
2. Application shell, authentication, and access control.
3. Delivery request creation and management.
4. Location clarification, clue extraction, candidate search, and customer confirmation.
5. Rider workflow and delivery handoff.
6. Language quality evaluation and multilingual support.
7. Evaluation of voice providers and optional voice workflow.
8. Security hardening, end to end validation, and hackathon demonstration.

Refer to the implementation task breakdown and `state.md` for the current task level status.

## Project context

Wámi AI is being built as a product. It was originally scoped for the Kwara AI Summit 2.0 hackathon (18 to 19 December 2026), which the team did not enter. Unresolved specification conflicts and the resulting scope reset are proposed in [`Docs/ADR-008-scope-reset-and-open-conflicts.md`](./Docs/ADR-008-scope-reset-and-open-conflicts.md) and await owner approval.

## Contributing

Contributors and coding agents should follow [`AGENTS.md`](./AGENTS.md), work from assigned tasks, avoid overlapping ownership, and update [`state.md`](./state.md) when work changes project status.

Do not commit secrets, unverified claims, generated build output, or unrelated changes.

## License

A project license has not yet been specified. Until one is added to the repository, do not assume that the source code is available for unrestricted reuse.

