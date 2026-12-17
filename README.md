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
├── apps/
│   └── web/
├── services/
│   └── api/
├── packages/
├── supabase/
└── docs/
    ├── 10-development-workflow-and-agent-coordination.md
    └── 11-implementation-task-breakdown.md
```

Keep this section aligned with the real repository as folders and applications are created. Do not create empty folders just to match this diagram.

## Getting started

Wámi AI is under active development. Exact installation and run commands should be added after the repository's application structure and dependency tooling have been established and verified.

### Prerequisites

The planned development environment is expected to use:

- Node.js for the Next.js application.
- Python for the FastAPI service.
- A Supabase project for database and authentication services.
- Git for version control.

Check the relevant project configuration files for the required runtime versions before installing dependencies.

### Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/ifeabdulsamad/Wami-AI.git
   cd Wami-AI
   ```

2. Review [`AGENTS.md`](./AGENTS.md) before making changes.

3. Review [`state.md`](./state.md) to understand the current implementation status, active tasks, blockers, and handoffs.

4. Follow the setup instructions in the relevant application directory once its package and dependency files are available.

5. Configure local environment variables using the example names below. Use the actual variable names documented by each application. Never commit real secrets.

### Environment configuration

The exact environment variable names have not yet been established. The following are categories of configuration that may be needed, not ready to use variable declarations:

- Supabase project URL and public client key for the web application.
- Supabase server side credentials, stored only in the backend environment where required.
- AI provider credentials.
- Mapping or places provider credentials.
- Speech or telephony credentials if voice functionality is approved.

Create local environment files from the eventual example files. Keep `.env` files and all secrets out of version control. Never expose service role keys or private provider credentials in browser code.

## Development workflow

The project uses a task based workflow with separate work environments for Antigravity and Hermes.

Before starting work:

1. Read [`AGENTS.md`](./AGENTS.md).
2. Read [`state.md`](./state.md).
3. Select an implementation task from [`11-implementation-task-breakdown.md`](./docs/11-implementation-task-breakdown.md), or update the path if the document is stored elsewhere.
4. Confirm task ownership and dependencies.
5. Implement and test the smallest complete change.
6. Update the state ledger with evidence, blockers, and handoff details.

Do not assume that a task is complete because code has been written. Record the checks that were actually run and their results.

## Documentation

- [`AGENTS.md`](./AGENTS.md): shared instructions for contributors and coding agents.
- [`state.md`](./state.md): current project status, task progress, blockers, and handoffs.
- [`10-development-workflow-and-agent-coordination.md`](./docs/10-development-workflow-and-agent-coordination.md): development workflow and agent coordination.
- [`11-implementation-task-breakdown.md`](./docs/11-implementation-task-breakdown.md): implementation task breakdown.

If Documents 10 and 11 are stored outside `docs/`, update the links above to their actual locations.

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

Wámi AI is being developed for the Kwara AI Summit 2.0 hackathon, scheduled for 18–19 December 2026. The product scope and implementation may evolve as the team validates the experience.

## Contributing

Contributors and coding agents should follow [`AGENTS.md`](./AGENTS.md), work from assigned tasks, avoid overlapping ownership, and update [`state.md`](./state.md) when work changes project status.

Do not commit secrets, unverified claims, generated build output, or unrelated changes.

## License

A project license has not yet been specified. Until one is added to the repository, do not assume that the source code is available for unrestricted reuse.
