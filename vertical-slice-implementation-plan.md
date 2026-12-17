# Document 14: Vertical Slice Implementation Plan

**Project:** Wámi AI  
**Version:** 1.0  
**Status:** Proposed execution plan. Reconcile against the current repository documents before implementation.  
**Preferred stack:** Next.js, FastAPI, Supabase

## 1. Purpose

This document turns the existing Wámi AI product and engineering specifications into a controlled implementation workflow.

The team should build one complete capability at a time. Each capability is divided into a backend task and a frontend task, with a clear API contract between them. Backend work is implemented and tested before the frontend integrates it.

This is a vertical slice workflow. It avoids building every database table first, then every backend endpoint, then every frontend screen, and only discovering integration problems at the end.

This plan does not replace the PRD, architecture, API specification, database schema, UI specification, development workflow, or implementation task breakdown. Those documents remain the source of truth for product and technical requirements.

## 2. Read and reconcile the existing specifications first

The repository screenshot shows these relevant documents:

| Existing document | How this plan uses it |
|---|---|
| `PRD.md` | Product scope, users, requirements, and success criteria |
| `ARCHITECTURE.md` | System boundaries and component responsibilities |
| `technical-architecture.md` | Detailed technology and deployment decisions |
| `API specification and integration.md` | API request and response contracts |
| `Database schema.md` | Existing data model and migration decisions |
| `UI.md` | Frontend behavior and interface requirements |
| `designsystem.md` | Visual design rules and reusable components |
| `development-workflow-and-agent-coordination.md` | Branching, ownership, and agent handoffs |
| `Implementation Task Breakdown.md` | Existing task inventory and acceptance criteria |
| `Implementation roadmap.md` | Milestones and intended delivery order |
| `AI AGENT ARCHITECTURE AND TOOL SP...` | Agent responsibilities, tools, and boundaries |
| `AGENTS.md` | Shared instructions for coding agents |
| `state.md` | Current progress ledger |
| `README.md` | Repository introduction and developer entry point |

Before coding, the project owner should confirm the exact filenames and paths. The screenshot indicates that some documents are in the repository root and a `Docs` folder also exists. Do not create duplicate copies merely to match this plan.

### Reconciliation procedure

The first task is a documentation and repository audit.

1. Read each relevant specification in full.
2. Compare overlapping requirements, especially API contracts, database fields, verification states, and task dependencies.
3. Record contradictions and missing decisions in `state.md`.
4. Identify which documents are authoritative for each subject.
5. Update this plan only after the project owner approves any material changes.
6. Inspect the codebase and migrations to distinguish planned work from existing implementation.

If this plan conflicts with an approved specification, the approved specification takes precedence until the project owner decides otherwise.

## 3. Non negotiable implementation principles

1. Build complete, testable vertical capabilities.
2. Keep frontend and backend implementation in separate tickets.
3. Define the API contract before parallel frontend integration.
4. Complete and test backend behavior before marking its frontend integration ready.
5. Every task must identify its prerequisites, files or modules likely to change, acceptance criteria, and test plan.
6. Use the approved UI references and design system for every frontend task.
7. Do not invent provider choices, environment variables, database fields, or endpoints.
8. Use fresh review agents to challenge completed work rather than relying only on the implementing agent's self review.
9. Update `state.md` at every meaningful handoff or status change.
10. Keep the customer confirmation rule intact. AI suggestions are never customer confirmation.

## 4. Agent roles and boundaries

| Role | Primary responsibility |
|---|---|
| Project owner | Product decisions, priority, scope approval, acceptance, and merge approval |
| Antigravity | Primary Next.js implementation, frontend integration, and end to end coordination |
| Hermes | Assigned FastAPI and database work, backend tests, technical research, and independent review |

The owner may reassign tasks. The table is a starting proposal, not a permanent limitation.

### Separate environments

Antigravity runs on the laptop and Hermes runs in a separate WSL environment. They do not share uncommitted files, local services, or local environment variables.

All cross agent code handoffs must use Git branches and pull requests. All product and architecture decisions must be recorded in repository documentation or pull request discussions.

Do not assign two agents overlapping ownership of the same files at the same time unless they have explicitly coordinated.

## 5. Task lifecycle

Every implementation task follows this lifecycle:

1. **Ready:** Dependencies and acceptance criteria are clear.
2. **In progress:** One named owner is implementing the task.
3. **Backend verification:** Backend tests and contract checks pass for backend tasks.
4. **Frontend integration:** The frontend consumes the agreed contract.
5. **Review:** A fresh reviewer checks requirements, design, security, and maintainability.
6. **Accepted:** The project owner confirms acceptance and approves merge.
7. **Done:** The approved change is merged and `state.md` is updated.

A task must not be marked done merely because an agent generated code or opened a pull request.

## 6. Proposed implementation sequence

The sequence below is a recommended order. Before activating it, map these slices to the existing task IDs in `Implementation Task Breakdown.md`. Reuse existing tasks where possible rather than creating duplicate tickets.

### Slice 0: Repository foundation

**Goal:** Make the project reproducible for both development environments.

**Backend and repository task, suggested owner: Antigravity**
- Inspect the actual repository structure, package files, Python setup, migrations, and scripts.
- Confirm the supported runtime versions.
- Establish or verify the agreed monorepo layout.
- Add or verify formatting, linting, type checking, and test commands.
- Document setup steps that have been tested.

**Independent review task, suggested owner: Hermes**
- Follow the setup instructions in a clean WSL environment.
- Report missing dependencies, undocumented assumptions, and failing checks.
- Do not rewrite the setup without coordinating with the task owner.

**Acceptance criteria**
- A new developer can follow the documented setup.
- Frontend and backend checks have known, verified commands.
- No secrets are committed.
- Actual repository structure is reflected in the README.

### Slice 1: Authentication and current user

**Backend task, suggested owner: Hermes**
- Implement the approved Supabase token verification path in FastAPI.
- Define a current user endpoint only if it is part of the approved API specification.
- Enforce server side authentication and return consistent error responses.
- Add tests for missing, invalid, expired, and valid credentials.

**Frontend task, suggested owner: Antigravity**
- Implement the approved sign in and sign out experience.
- Handle loading, unauthenticated, expired session, and error states.
- Connect to the backend contract.
- Follow `UI.md` and `designsystem.md`.

**Acceptance criteria**
- A valid user can authenticate using the approved flow.
- Protected backend operations reject unauthenticated requests.
- Frontend state reflects the backend authentication result.
- Tests cover authentication failure paths.

### Slice 2: Organisation membership and access control

**Backend task, suggested owner: Hermes**
- Implement organisation membership lookup and role checks.
- Apply approved Supabase RLS policies and backend authorization.
- Test cross organisation access denial.

**Frontend task, suggested owner: Antigravity**
- Show only organisation and role appropriate navigation and actions.
- Handle access denied and no organisation states.
- Do not treat hidden UI controls as security enforcement.

**Acceptance criteria**
- A user can access only organisations they are authorised to access.
- Role restricted operations are denied by the backend when unauthorised.
- RLS and API authorization tests cover cross organisation isolation.

### Slice 3: Delivery creation and retrieval

**Backend task, suggested owner: Hermes**
- Implement delivery creation and retrieval according to the approved API and database specifications.
- Validate all input on the server.
- Preserve the original destination description.
- Enforce organisation access.
- Add unit and API tests.

**Frontend task, suggested owner: Antigravity**
- Build the delivery creation form and delivery list/detail views.
- Display validation errors and request states.
- Use the approved design references.
- Integrate only with the tested backend contract.

**Acceptance criteria**
- An authorised user can create a delivery.
- The original destination description is preserved.
- An authorised organisation member can retrieve the appropriate delivery.
- An unauthorised user cannot read or modify it.

### Slice 4: Verification session and conversation

**Backend task, suggested owner: Hermes**
- Implement verification session creation and retrieval.
- Implement message submission and retrieval.
- Validate that the session belongs to the delivery and that the actor is authorised.
- Preserve message ordering and timestamps.
- Add tests for session access and invalid delivery references.

**Frontend task, suggested owner: Antigravity**
- Build the customer clarification conversation interface.
- Support English, Yoruba, Nigerian Pidgin, and Hausa language selection where specified.
- Include loading, retry, empty, and failure states.
- Keep the original customer description visible where appropriate.

**Acceptance criteria**
- An authorised customer can open the correct verification session.
- Messages are associated with the correct session.
- Another customer cannot read the conversation.
- The interface handles service failures without losing the original description.

### Slice 5: Location clue extraction and candidate search

**Backend task, suggested owner: Hermes**
- Implement a provider neutral location intelligence service.
- Extract structured clues from customer descriptions through the approved AI integration.
- Query the approved location provider through an adapter.
- Validate and normalise provider responses.
- Persist candidates according to provider terms and the approved schema.
- Return candidates as suggestions, never as confirmed destinations.
- Add tests using representative local descriptions and provider failure cases.

**Frontend task, suggested owner: Antigravity**
- Display candidate locations with useful distinguishing information.
- Make it clear that candidates require customer review.
- Provide a way to request clarification when no candidate is suitable.
- Use approved map and design components.

**Acceptance criteria**
- Candidate search is connected to the approved provider.
- Unclear descriptions produce a clarification path instead of fabricated results.
- Provider errors are handled safely.
- Candidate results cannot directly set the delivery to confirmed.

### Slice 6: Explicit customer confirmation

**Backend task, suggested owner: Hermes**
- Implement the confirmation operation defined by the approved API contract.
- Verify the actor, session, delivery, and candidate relationship.
- Enforce valid verification state transitions.
- Record an attributable confirmation event.
- Prevent AI output or rider actions from confirming on behalf of the customer.
- Add tests for invalid candidate, wrong session, unauthorised actor, repeated request, and valid confirmation.

**Frontend task, suggested owner: Antigravity**
- Build the candidate review and confirmation interaction.
- Ask the customer to explicitly confirm the intended destination.
- Show the resulting confirmation state clearly.
- Provide a correction or clarification route according to the approved state machine.

**Acceptance criteria**
- Only an authorised explicit customer action can confirm a destination.
- The confirmed candidate belongs to the same delivery and session.
- The backend records who confirmed and when.
- The rider view can distinguish confirmed from unconfirmed destinations.

### Slice 7: Rider assignment and rider experience

**Backend task, suggested owner: Hermes**
- Implement rider assignment and assignment history.
- Enforce rider access to assigned deliveries only.
- Define the permitted information exposed to riders.
- Add tests for assignment, reassignment, and unauthorised access.

**Frontend task, suggested owner: Antigravity**
- Build the rider delivery list and delivery detail experience.
- Display the confirmed destination separately from the original local description.
- Make verification status visible.
- Provide appropriate empty and error states.

**Acceptance criteria**
- An authorised dispatcher can assign a rider.
- A rider can access only deliveries permitted by the assignment rules.
- The rider can distinguish confirmed destination information from pending suggestions.

### Slice 8: Multilingual quality

**Backend evaluation task, suggested owner: Hermes**
- Create a representative evaluation set for English, Yoruba, Nigerian Pidgin, and Hausa.
- Evaluate language identification, clarification quality, clue extraction, and safe fallback behavior.
- Record known limitations and examples of failure.
- Recommend improvements based on measured results.

**Frontend integration task, suggested owner: Antigravity**
- Ensure language selection and language display are consistent.
- Handle mixed language input without silently changing the customer's original message.
- Display clarification prompts and errors in the selected supported language when validated.

**Acceptance criteria**
- Each target language has documented evaluation examples.
- The team does not claim reliable support without test evidence.
- Low confidence or unsupported input has a safe fallback.

### Slice 9: Optional voice call workflow

This slice is conditional. Do not start it until the project owner approves a provider after evaluating Nigerian number availability, pricing, speech quality, webhook security, consent, and reliability.

**Backend task, suggested owner: Hermes**
- Implement call initiation through a provider adapter.
- Validate provider callbacks and call state transitions.
- Connect call events to the existing verification session.
- Define consent, transcript, and retention handling.
- Add tests for success, timeout, busy, failed call, duplicate webhook, and invalid signature.

**Frontend task, suggested owner: Antigravity**
- Build the call request and call status experience.
- Provide a text based fallback.
- Display the outcome without claiming a call succeeded until the provider confirms it.

**Acceptance criteria**
- A real test call is completed with consent.
- Provider callbacks are authenticated.
- Call failures return the user to a usable text workflow.
- Call status and verification status remain separate.

### Slice 10: End to end hardening and demonstration

**Backend task, suggested owner: Hermes**
- Review authorization, RLS, state transitions, validation, rate limits, logging, and provider failure handling.
- Run backend integration and security tests.
- Record unresolved risks.

**Frontend task, suggested owner: Antigravity**
- Run the full customer to rider journey.
- Check responsive layouts, accessibility basics, loading, error, and empty states.
- Fix issues against the approved design system.
- Prepare a stable demonstration path.

**Acceptance criteria**
- A complete delivery can be created, clarified, confirmed, assigned, and viewed by the authorised rider.
- The original description and confirmed destination remain distinguishable.
- Security and integration tests pass.
- Demo claims match functionality that has actually been tested.

## 7. Ticket template

Use this template for each ticket in the task tracker.

```markdown
## [TASK-ID] Task title

### Goal
One outcome this task must deliver.

### Owner
One named agent or developer.

### Type
Backend / Frontend / Review / Infrastructure

### Required reading
List exact specification files and sections.

### Dependencies
List task IDs that must be completed first.

### Scope
State what is included.

### Out of scope
State what must not be changed.

### Contract
For frontend tasks, identify the approved API request and response.
For backend tasks, identify the endpoint, data behavior, and error contract.

### Acceptance criteria
- [ ] Observable requirement one
- [ ] Observable requirement two
- [ ] Relevant failure behavior

### Tests
List exact tests to add and checks to run.

### Handoff
Branch, commit, pull request, test results, limitations, and next owner.
```

## 8. Review by a fresh agent

After implementation, use a fresh agent that did not write the code to review the task.

The reviewer must inspect:

1. The task requirements and acceptance criteria.
2. The actual diff, not only the implementation agent's summary.
3. API and database contract compatibility.
4. Authorization and data isolation.
5. Error handling and provider failure behavior.
6. Tests and whether they exercise meaningful failure cases.
7. Design system compliance for frontend work.
8. Unnecessary complexity, duplication, and unrelated changes.

The reviewer should report findings with file paths and evidence. The implementing agent must address blocking findings before the task is accepted.

A reviewer must not approve a change solely because the test suite passes. Tests can be incomplete or encode the wrong behavior.

## 9. Git workflow

Use the branch workflow already approved in `development-workflow-and-agent-coordination.md`. If the repository does not yet have an agreed workflow, the project owner must confirm it before multiple agents begin parallel work.

Suggested conventions, subject to that approval:

- `main` remains stable.
- `integration` is used for validated feature integration.
- Each task uses a focused branch such as `feat/TASK-ID-short-name` or `fix/TASK-ID-short-name`.

Rules:

- Do not commit directly to `main`.
- Do not force push shared branches.
- Do not merge without the required review and owner approval.
- Keep one task per focused pull request where practical.
- Record the exact branch and pull request in `state.md`.
- Rebase or merge from the agreed base branch according to the repository workflow.

## 10. State tracking requirements

`state.md` is the shared ledger. It must be updated when:

- A task is assigned or started.
- A task is blocked or unblocked.
- A task enters review.
- A review finds issues.
- A task is accepted and merged.
- Ownership changes.
- A decision affects dependencies or scope.

Each task entry should include its existing task ID, owner, status, branch or pull request, dependencies, and next action.

Use **Not verified** when the current implementation status is unknown. Do not reset existing progress based on this plan.

## 11. Immediate execution checklist

Before starting the first implementation ticket:

- [ ] Confirm the actual repository root and monorepo layout.
- [ ] Read all existing specifications listed in Section 2.
- [ ] Compare the existing task breakdown and roadmap with the slices in this document.
- [ ] Inspect existing code, migrations, tests, and branches.
- [ ] Resolve conflicts between API and database specifications.
- [ ] Confirm the verification state machine.
- [ ] Confirm the approved authentication and access control model.
- [ ] Confirm the first task owner and reviewer.
- [ ] Update `state.md` with verified status.
- [ ] Start only the first ready task.

## 12. Definition of done for this plan

This plan is ready for active use when the project owner has reconciled it with the existing specifications, mapped its slices to existing task IDs, confirmed task ownership, and updated `state.md` using repository evidence.

The project is not required to implement every optional capability for the first working release. Prioritise a reliable customer clarification and confirmation journey before optional voice features.

**End of Document 14**
