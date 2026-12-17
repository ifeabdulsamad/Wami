# 10. Development Workflow and Agent Coordination

**Project:** Wámi AI\
**Status:** Working specification\
**Applies to:** Project owner, Antigravity, Hermes, and any future
contributors\
**Primary stack:** Next.js, FastAPI, Supabase

------------------------------------------------------------------------

## 1. Purpose

This document defines how Wámi AI will be planned, implemented, tested,
reviewed, and integrated when work is shared between the project owner,
Antigravity on the laptop, and Hermes in a separate WSL environment.

The goal is to let contributors work independently without losing a
shared understanding of the product, duplicating effort, or introducing
incompatible changes.

This document describes the workflow. It does not replace the Product
Requirements Document, architecture documents, API specification,
database schema, UI specification, or AI agent specification. Those
documents remain the source of truth for product and technical
decisions.

## 2. Working principles

1.  **Research, specify, implement, test.** Do not begin a substantial
    feature from a vague instruction. First identify the relevant
    requirements, interfaces, dependencies, and acceptance criteria.
2.  **The specifications are the source of truth.** If an implementation
    task conflicts with a project specification, stop and resolve the
    conflict before coding.
3.  **One shared source of truth.** Git is the authoritative record of
    code and reviewed changes. The task ledger records work status and
    handoffs.
4.  **Small, complete slices.** Prefer a vertical feature slice that
    delivers a testable user capability over broad horizontal work that
    leaves incomplete layers.
5.  **Clear ownership.** Every task has one owner. Other agents may
    review or advise, but should not silently edit the same files.
6.  **Test before handoff.** A task is not complete because code has
    been written. It is complete when its acceptance criteria and
    relevant tests pass.
7.  **Human approval for product decisions.** Agents may recommend
    decisions, but changes to product scope, architecture, security
    boundaries, or external provider commitments require project owner
    approval.

## 3. Roles and responsibilities

### Project owner

The project owner is responsible for:

-   Prioritizing the product and deciding what should be built next.
-   Approving changes to requirements, architecture, data handling, and
    security.
-   Assigning task ownership and resolving conflicts between agents.
-   Reviewing demonstrations and deciding whether work meets the
    intended user experience.
-   Approving merges into the shared integration branch.

### Antigravity

Antigravity is the primary implementation and integration environment on
the laptop. It may:

-   Implement assigned application features.
-   Integrate frontend and backend work.
-   Run local development and end to end checks.
-   Review incoming branches and prepare integration changes.
-   Keep project documentation and the task ledger current when
    assigned.

### Hermes

Hermes works from its separate WSL environment. It may:

-   Implement independently assigned features or modules.
-   Research technical options and report evidence and tradeoffs.
-   Write and run tests for assigned work.
-   Review code and identify defects, missing edge cases, and
    specification gaps.
-   Prepare a clear handoff with changed files, test results, and
    remaining work.

### Ownership rule

Only one contributor should own implementation of a particular task at a
time. If two contributors need to work in the same area, split the work
by explicit file or interface boundaries and agree on those boundaries
first.

## 4. Required reading before implementation

At the beginning of every task, the assigned contributor must:

1.  Read this workflow document.
2.  Read the task description and acceptance criteria.
3.  Read the relevant product and technical specifications in full
    enough to understand the affected behavior.
4.  Read the current task ledger and any handoff notes.
5.  Inspect the existing code before proposing changes.
6.  Identify dependencies and confirm that required interfaces already
    exist or have an agreed contract.

Depending on the task, relevant documents may include:

-   Product Requirements Document (PRD)
-   Project summary (`Wami.pdf`) for product context and presentation
    framing
-   Architecture and Technical Architecture
-   Database Schema
-   API Specification and Integration
-   UI Specification
-   AI Agent Architecture and Tool Specification
-   Implementation Roadmap

Do not assume that a document contains a decision merely because its
filename sounds relevant. Open it and confirm the actual requirement.

If a needed decision is missing, record the gap and ask the project
owner. Do not invent a product requirement or silently establish a new
architectural convention.

## 5. Task design

### 5.1 Prefer vertical slices

A task should deliver a small but complete capability across the layers
it needs. For example, a location confirmation slice may include the
relevant UI, API endpoint, validation, persistence, and tests.

Avoid assigning broad tasks such as:

-   Build the entire frontend.
-   Build the entire backend.
-   Add all database functionality.
-   Write all tests at the end.

These tasks are difficult to verify and create long periods where
integration is impossible.

### 5.2 Keep tasks independently verifiable

Each task should state:

-   **Title:** A short description of the outcome.
-   **Purpose:** Why the capability is needed.
-   **Owner:** One named contributor or agent.
-   **Specifications to read:** Exact documents relevant to the work.
-   **Dependencies:** Tasks or interfaces that must be completed first.
-   **Scope:** What is included.
-   **Out of scope:** What must not be changed.
-   **Files or modules:** Expected areas of change, if known.
-   **Interface contract:** Inputs, outputs, errors, and data ownership
    where applicable.
-   **Acceptance criteria:** Observable conditions that demonstrate
    completion.
-   **Tests:** Required automated and manual checks.
-   **Handoff requirements:** What the contributor must report.

A fresh contributor who has not participated in earlier discussions
should be able to understand and implement the task using the task
description and referenced specifications.

### 5.3 Separate frontend and backend work when appropriate

Frontend and backend tasks may be assigned separately when the API
contract is clear.

Before parallel work begins, agree on:

-   Endpoint and HTTP method.
-   Request and response shapes.
-   Authentication requirements.
-   Validation and error behavior.
-   Ownership of database writes.
-   Loading, empty, success, and failure states.
-   Any realtime or background processing behavior.

Do not let the frontend guess the backend contract or let the backend
guess the intended user interaction. If the contract is not ready,
create and approve it first.

### 5.4 Minimize unnecessary task count

Create enough tasks to establish clear ownership and dependencies, but
avoid splitting work into tiny tasks that create excessive coordination.
A task should represent a meaningful, testable outcome.

## 6. Git and branch workflow

Git is the shared source of truth. Each environment should work from its
own local clone and exchange changes through the remote repository.

### Branches

-   `main` is the stable branch. Do not use it for direct feature
    development.
-   `integration` is the shared branch for changes being combined and
    tested.
-   Feature branches use descriptive names, for example:
    -   `feat/location-confirmation`
    -   `feat/voice-session-api`
    -   `fix/pin-validation`
    -   `test/rider-onboarding`

Use one branch per task. Do not reuse a feature branch for unrelated
work.

### Standard task flow

1.  Start from the latest `integration` branch.
2.  Create a branch for the assigned task.
3.  Make only the changes required by that task.
4.  Run formatting, linting, type checks, and relevant tests.
5.  Review the diff for unrelated changes, secrets, debug code, and
    accidental generated files.
6.  Commit with a message that explains the change.
7.  Push the branch and open a pull request into `integration`.
8.  Include the task identifier, summary, test results, and known
    limitations.
9.  Request review from the project owner or designated reviewer.
10. Merge only after review and required checks pass.

Promote `integration` to `main` only when the project owner considers
the integrated state stable.

### Conflict prevention

-   Do not have two agents independently modify the same file at the
    same time.
-   Do not force push shared branches.
-   Do not rewrite another contributor's commits without agreement.
-   If a task requires a change outside its assigned scope, report it
    and request approval.
-   If a merge conflict occurs, the task owner should resolve it with
    the affected contributor or project owner, then rerun tests.

## 7. Task ledger and handoffs

Maintain a root-level `state.md` file as the concise project work
ledger. It should record:

-   Current project phase.
-   Active tasks and owners.
-   Task status: `Not started`, `Ready`, `In progress`, `Blocked`,
    `In review`, or `Done`.
-   Dependencies and blockers.
-   Branch or pull request reference.
-   Latest test status.
-   Next action.
-   Handoff notes.

Keep `state.md` factual and concise. It is a coordination record, not a
replacement for specifications or detailed technical documentation.

### Handoff format

Whenever an agent pauses or finishes, it must provide:

1.  Task name and current status.
2.  Branch and latest commit.
3.  Summary of completed work.
4.  Files and modules changed.
5.  Commands and tests run, with their results.
6.  Known bugs, limitations, or unimplemented requirements.
7.  Decisions made and the specification supporting them.
8.  Exact next steps for the next contributor.

A new agent must read `state.md`, the task description, relevant
specifications, and the previous handoff before continuing. It must
inspect the actual branch and code rather than relying only on the
handoff.

## 8. Dependency ordering and parallel work

Before assigning parallel tasks, identify their dependencies.

A task may start only when:

-   Its required specifications are available.
-   Its upstream dependencies are complete or their interfaces are
    agreed.
-   Its owner has access to the required code and environment.
-   Its acceptance criteria are clear.

Parallel work is appropriate when tasks have stable boundaries. Examples
include an isolated UI component and an independently specified API
module.

Parallel work is not appropriate when contributors are still making
competing decisions about the same schema, API contract, shared state
model, or core architecture.

When a shared interface changes, notify every task owner that depends on
it and update the relevant specification before implementation
continues.

## 9. Implementation and code quality

Contributors should:

-   Follow the existing repository structure and conventions.
-   Prefer a small number of well-defined modules with clear interfaces
    over many thin, tightly coupled files.
-   Reuse established project utilities where appropriate.
-   Avoid introducing a new dependency without explaining why it is
    needed.
-   Keep secrets and private credentials out of source control.
-   Validate all untrusted input at system boundaries.
-   Keep authorization and data access enforcement on the server.
-   Add tests for important success, failure, and edge cases.
-   Avoid unrelated refactoring in feature branches.
-   Update documentation when a public interface or important behavior
    changes.

For Wámi AI, location and language behavior require particular care.
AI-generated location clues must not be treated as verified coordinates.
A destination should not be marked verified until the required user
confirmation has occurred. Speech recognition and speech generation must
be tested for each language the product claims to support.

## 10. Testing and review

Testing should happen throughout implementation, not only at the end.

### Contributor checks

For each task, run the checks that apply:

-   Formatter.
-   Linter.
-   Type checker.
-   Unit tests.
-   API or integration tests.
-   Relevant frontend interaction tests.
-   Manual verification against acceptance criteria.

Record the exact commands and results in the handoff or pull request.

### Reviewer checks

The reviewer should verify:

-   The change matches the task and specifications.
-   Acceptance criteria are demonstrably met.
-   Tests cover meaningful success and failure cases.
-   Security, authorization, and data isolation are preserved.
-   Error and loading states are handled.
-   No unrelated changes or secrets are included.
-   The implementation does not create an undocumented contract.
-   The full relevant test suite passes.

Where practical, ask a contributor who did not implement the feature to
test it. A fresh reviewer is more likely to notice unclear behavior and
missing edge cases.

### Definition of done

A task is done only when:

-   All acceptance criteria pass.
-   Required tests pass.
-   The code has been reviewed.
-   Documentation and interfaces are updated where necessary.
-   The pull request is merged into `integration`.
-   `state.md` reflects the completed status and any remaining follow-up
    work.

## 11. Design references

When a task changes the user interface:

1.  Identify the approved UI specification and any design reference
    images.
2.  Read the relevant design guidance before implementation.
3.  Record important layout, interaction, responsive, and accessibility
    expectations in the task.
4.  Compare the implementation with the reference at the relevant screen
    sizes.
5.  Do not treat a reference image as permission to change product
    behavior that is specified elsewhere.

If a design reference or required screen is missing, ask the project
owner whether to create one before implementing a substantial UI change.

## 12. Working with separate environments

Antigravity and Hermes operate in separate environments. They must not
assume they share local files, terminals, installed dependencies,
environment variables, or running services.

-   Exchange code through Git branches and pull requests.
-   Exchange decisions and task status through specifications,
    `state.md`, and handoff notes.
-   Document required environment variables by name and purpose, but
    never put secret values in tracked files.
-   Keep setup instructions reproducible.
-   Do not assume a service running on one machine is reachable from the
    other.
-   Report environment-specific failures separately from code failures.

## 13. Suggested task lifecycle

``` text
Idea or requirement
        |
        v
Clarify against project specifications
        |
        v
Define task, contract, dependencies, and acceptance criteria
        |
        v
Assign one owner
        |
        v
Implement on a task branch
        |
        v
Run checks and complete handoff
        |
        v
Review and test
        |
        v
Merge into integration
        |
        v
Update state.md
        |
        v
Promote stable integration to main
```

## 14. Decisions requiring project owner approval

Agents must request approval before:

-   Changing the product scope or supported user workflows.
-   Changing the primary stack or major architectural boundaries.
-   Changing database ownership, authorization, or data isolation rules.
-   Changing public API contracts used by another active task.
-   Adding paid external services or committing to provider-specific
    infrastructure.
-   Making a claim that a language, speech provider, or location
    workflow is production-ready without test evidence.
-   Removing a requirement or weakening an acceptance criterion.

## 15. Initial operating checklist

Before the first implementation tasks are assigned:

-   [ ] Confirm the current project specifications are present and
    readable.
-   [ ] Confirm the repository has the agreed stable and integration
    branch strategy.
-   [ ] Create and maintain `state.md`.
-   [ ] Record the available development and test commands.
-   [ ] Identify the first end-to-end user capability to implement.
-   [ ] Define its API and data contracts before parallel frontend and
    backend work.
-   [ ] Create a small set of dependency-ordered vertical-slice tasks.
-   [ ] Assign one owner to each task.
-   [ ] Ensure each task includes acceptance criteria and required
    tests.
-   [ ] Agree on the pull request and review process.

------------------------------------------------------------------------

## 16. Open items

The following details should be confirmed as the repository and
implementation environment are established:

-   Whether `integration` should be protected in the same way as `main`.
-   The exact formatter, linter, type-check, and test commands for each
    application.
-   The chosen local development approach for Supabase and any external
    services.
-   The exact pull request template and required status checks.
-   The first approved implementation slice and its owner.

Until these are confirmed, contributors should follow the principles and
workflow in this document without inventing repository-specific commands
or configuration.
