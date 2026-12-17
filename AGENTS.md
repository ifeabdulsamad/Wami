# AGENTS.md

Shared working instructions for every AI agent and developer contributing to Wámi AI.

This file is the common baseline for Antigravity, Hermes, and human contributors. Follow it together with the current task and the relevant project specifications.

## 1. Project purpose

Wámi AI helps customers and delivery teams clarify informal Nigerian destination descriptions.

A customer may describe a destination using landmarks, local expressions, nearby businesses, or directions that are not sufficient for a rider to identify the exact destination. Wámi AI guides the customer through clarification, identifies possible location candidates, and asks the customer to explicitly confirm the intended destination.

The system must distinguish between an AI suggestion and a customer-confirmed destination.

## 2. Read before making changes

Before starting a task:

1. Read this `AGENTS.md`.
2. Read `state.md` if it exists.
3. Read the assigned task and its acceptance criteria.
4. Read the relevant product, architecture, API, database, UI, and agent specifications.
5. Inspect the current repository implementation before deciding what to add or change.

Use the specifications as the project source of truth. If two specifications conflict, do not silently choose one. Record the conflict and ask the project owner to decide.

Do not assume that a planned feature has already been implemented. Do not assume that a file, endpoint, database table, environment variable, or script exists until you have checked.

## 3. Product and safety invariants

These rules must be preserved in every implementation:

- AI can interpret descriptions and suggest possible destinations. AI must never represent an unconfirmed suggestion as a verified destination.
- The customer must explicitly confirm the intended destination before the system marks it as confirmed.
- Preserve the customer's original destination description. Store normalized or extracted interpretations separately rather than overwriting the original.
- Keep the verification status explicit and enforce valid state transitions on the backend.
- A rider must be able to distinguish a confirmed destination from a pending, rejected, or unavailable destination.
- When confidence is low, evidence conflicts, or no suitable candidate is found, ask for clarification or use a safe fallback. Do not invent a location.
- Do not expose one customer's or organisation's delivery information to another unauthorised user.
- Do not initiate calls or other contact with a customer unless the relevant product flow and consent requirements permit it.
- Do not expose secrets, access tokens, private phone numbers, or sensitive customer data in logs, client bundles, test fixtures, or public responses.

## 4. Supported language direction

The current target language set is:

- English: `en`
- Yoruba: `yo`
- Nigerian Pidgin: `pcm`
- Hausa: `ha`

Do not claim that a language, speech model, transcription path, or translation path works reliably without tests using representative examples.

Keep language handling extensible. Avoid hardcoding language-specific assumptions throughout unrelated business logic.

## 5. Architecture boundaries

The current preferred stack is:

- Web application: Next.js
- Backend API: FastAPI
- Database and supporting platform: Supabase

Follow the existing repository structure and the approved technical architecture. Do not introduce a replacement framework, database, infrastructure service, or major dependency without approval from the project owner.

Keep responsibilities clear:

- The frontend presents workflows and collects user input.
- The backend owns authorization, business rules, verification state transitions, and validation.
- AI components interpret language and produce suggestions. They do not bypass backend rules.
- Location services return candidate places or coordinates. They do not establish customer intent.
- External providers should be accessed through clear adapters where practical, so providers can be evaluated or replaced without rewriting core business logic.

Mapbox is a candidate map provider, not a confirmed project decision. LLM, speech, and telephony providers also remain subject to evaluation. Do not treat any unapproved provider as final.

## 6. Implementation rules

- Make the smallest coherent change that satisfies the assigned task.
- Prefer clear, maintainable code over clever abstractions.
- Follow the existing naming, formatting, typing, and error-handling conventions.
- Reuse existing components and services when they are appropriate.
- Validate all untrusted input on the backend.
- Enforce permissions on the server. Hiding a button in the frontend is not authorization.
- Keep API request and response shapes consistent with the API specification.
- Keep database changes consistent with the schema specification and applicable access policies.
- Add or update tests for changed behaviour.
- Handle loading, empty, invalid, timeout, and provider failure states where relevant.
- Do not add mock behaviour to production paths unless it is explicitly isolated and clearly identified.
- Do not silently swallow errors.
- Do not add dependencies without explaining why they are needed.
- Do not reformat or rewrite unrelated files.

If the task requires a product or architecture decision that is not specified, stop before making an irreversible assumption. Record the question and ask the project owner.

## 7. Security and privacy

Treat destination descriptions, customer contact details, precise coordinates, delivery records, and call content as sensitive operational data.

- Apply authentication and organisation or user level authorization on every protected backend operation.
- Follow Supabase Row Level Security requirements where applicable. Do not rely on frontend filtering for data isolation.
- Keep service role keys and provider credentials on trusted server environments only.
- Use environment variables for secrets. Never commit real credentials.
- Avoid logging full customer messages, phone numbers, precise coordinates, or call transcripts unless explicitly required and approved.
- Use synthetic data in tests and demonstrations wherever possible.
- Validate provider callbacks and webhook authenticity using the approved integration design.
- Apply appropriate rate limits and abuse protections to public or customer-facing endpoints.
- Do not weaken security controls to make a demo easier.

Raise security concerns to the project owner rather than making an undocumented compromise.

## 8. Git and agent coordination

The Git repository is the shared source of truth. Antigravity and Hermes run in separate environments. They do not share a filesystem or local runtime unless a task explicitly establishes one.

Use the agreed branch workflow:

- `main` is the stable branch.
- `integration` is the shared integration branch.
- Feature work uses focused branches such as `feat/task-name`, `fix/task-name`, or `test/task-name`.

Rules:

- Do not commit directly to `main`.
- Do not assume another agent can see your uncommitted files or local services.
- Do not edit the same files as another active agent without coordination.
- Keep each task focused and use a separate branch or clearly agreed ownership boundary.
- Push work and open a pull request for review and integration.
- Do not merge your own work unless the project owner has explicitly delegated that authority.
- Never force push shared branches.
- Before beginning, fetch the latest branch state and check for overlapping work.
- Before handing off, ensure your changes are committed and pushed.

The project owner approves product scope, architecture, security policy, public API changes, provider selection, and other decisions that affect multiple workstreams.

## 9. Testing and quality checks

First inspect the repository to discover the actual commands and test setup. Do not invent commands or claim that a check passed if it was not run.

For each task:

1. Run the most relevant tests.
2. Run applicable linting, formatting, and type checks.
3. Check the changed behaviour against every acceptance criterion.
4. Review the diff for unrelated changes, secrets, debug output, and accidental data exposure.
5. Report checks that could not be run and explain why.

For changes to destination verification, include tests for at least the relevant valid and invalid state transitions, authorization boundaries, and confirmation behaviour.

For AI or language changes, include representative examples and document known limitations. A successful response from a model is not proof of reliable language or location performance.

## 10. Task execution and handoff

Work only within the scope of the assigned task.

If a task is too broad, split it into smaller tasks and ask the project owner to approve the split before expanding scope.

A task is ready for handoff when:

- Its acceptance criteria have been addressed.
- Relevant tests and checks have been run, with results reported.
- The code is committed and pushed to the appropriate branch.
- The pull request explains what changed and why.
- Known limitations, risks, and follow-up work are documented.
- Any required API, schema, or specification changes are included or clearly identified.

Use this handoff format:

### Handoff

- Task:
- Agent:
- Branch:
- Summary:
- Files changed:
- Tests and checks run:
- Acceptance criteria status:
- Known limitations:
- Decisions needed:
- Pull request:

Update `state.md` when task ownership, status, blockers, or handoff information changes. Keep it factual and concise. Do not mark a task complete until its acceptance criteria have been checked.

## 11. Communication rules

- State what you inspected before making assumptions about the repository.
- Distinguish verified facts from assumptions and recommendations.
- Ask one focused question when a required decision is missing.
- Surface blockers early.
- Do not claim that code was tested, deployed, merged, or verified unless that action actually happened.
- Do not change product requirements just to fit an implementation.

## 12. Definition of done

A task is complete only when the implementation meets its acceptance criteria, relevant checks have been run and reported, security and product invariants remain intact, and the work is available for review through the agreed Git workflow.
