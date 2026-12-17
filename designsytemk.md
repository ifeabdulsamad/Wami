# WÁMI AI
# DOCUMENT 07: DESIGN SYSTEM AND DEVELOPMENT WORKFLOW

**Document ID:** WAMI-DESIGN-007  
**Version:** 1.0  
**Status:** Proposed design specification  
**Design direction:** African-inspired modern  
**Application:** Fully responsive web application  
**Frontend:** Next.js + TypeScript

---

# PART A: VISUAL DESIGN SYSTEM

## 1. Design philosophy

Wámi AI should look and feel like a modern Nigerian technology product.

The design should communicate:

- Trustworthiness.
- Intelligence.
- Simplicity.
- Local identity.
- Accessibility.
- Reliability.

The product must not look like a generic AI chatbot with a different logo.

It should have a recognisable visual identity that connects its technology to the everyday Nigerian delivery experience.

### Design principles

**1. Modern first, cultural second**

Use contemporary layouts, modern typography and clean interfaces. Introduce Nigerian and Yoruba cultural identity through subtle visual details.

**2. Functional over decorative**

Every visual element should contribute to usability or brand identity.

**3. Clarity over complexity**

Users should understand what is happening without needing technical knowledge.

**4. Mobile accessibility**

A delivery vendor should be able to manage an order from a smartphone without struggling with complicated dashboards.

**5. Consistency**

Buttons, cards, typography, forms, colours and navigation should behave consistently throughout the application.

## 2. Brand identity

### Product name

Wámi AI

Meaning: Find me.

The name communicates the central promise of the product: helping people communicate where they are and making their destinations easier to find.

### Brand personality

- Friendly, not childish.
- Intelligent, not intimidating.
- African, not stereotypical.
- Professional, not corporate and boring.
- Approachable, not overly casual.

### Proposed tagline

**Every location has a way. Wámi finds it.**

Alternative:

**Helping people find their way.**

## 3. Colour system

The following is the proposed initial colour palette. It should be tested against actual interface mockups before being finalised.

### Primary colours

| Colour | Hex | Usage |
|---|---|---|
| Deep Forest | #123C32 | Primary brand colour |
| Emerald | #168568 | Primary actions |
| Warm Ivory | #FAF8F2 | Main backgrounds |
| Soft Sand | #EEE8DA | Secondary surfaces |
| Charcoal | #202824 | Main text |

### Accent colours

| Colour | Hex | Usage |
|---|---|---|
| Nigerian Gold | #D9A441 | Highlights |
| Terracotta | #C87553 | Secondary accent |
| Muted Sage | #DCE9DF | Subtle backgrounds |
| White | #FFFFFF | Cards and surfaces |

### Semantic colours

| Purpose | Colour |
|---|---|
| Success | #168568 |
| Warning | #D9A441 |
| Error | #C64C4C |
| Information | #3679B8 |

### Colour usage rules

- Forest green should establish brand identity.
- Emerald should identify primary interactive actions.
- Ivory should provide a warm, comfortable interface background.
- Gold should be used sparingly.
- Terracotta should be an occasional accent, not a dominant colour.
- Status colours must remain consistent across the application.

Do not use every colour in every component.

## 4. Typography

Typography should be modern, highly readable and suitable for English, Yoruba, Pidgin and Hausa.

### Proposed fonts

**Primary:** Inter

**Alternative:** Manrope

Use a typeface with suitable Unicode support for Yoruba diacritics and the additional characters required by Hausa.

Do not remove Yoruba tone marks or special characters during text rendering or processing.

### Typography scale

| Element | Proposed size |
|---|---|
| Main heading | 32–40px |
| Page heading | 26–32px |
| Section heading | 20–24px |
| Card heading | 16–18px |
| Body text | 14–16px |
| Supporting text | 12–14px |
| Small labels | 11–12px |

Use responsive typography where necessary.

## 5. Layout system

### Desktop

- Fixed or collapsible sidebar.
- Top navigation area.
- Main content workspace.
- Consistent page width.
- Comfortable spacing.
- Clear visual hierarchy.

### Tablet

- Collapsible sidebar.
- Reduced horizontal spacing.
- Flexible card layouts.
- Touch-friendly controls.

### Mobile

- Compact navigation.
- Single-column content.
- Full-width primary actions where appropriate.
- Readable delivery cards.
- Bottom navigation where appropriate.
- No unnecessary horizontal scrolling.

### Spacing system

Use a consistent 4px spacing scale:

4px, 8px, 12px, 16px, 20px, 24px, 32px, 40px and 48px.

### Border radius

| Component | Radius |
|---|---|
| Small inputs | 8px |
| Buttons | 10px |
| Cards | 14px |
| Modals | 18px |
| Large containers | 20px |

## 6. Component design language

The following components must share a consistent design language.

### Buttons

Primary buttons:

- Deep green or emerald background.
- White text.
- Clear hover and focus states.

Secondary buttons:

- Neutral surface.
- Dark text.
- Subtle border.

Destructive buttons:

- Red semantic styling.

### Cards

Cards should have:

- Clean backgrounds.
- Subtle borders.
- Consistent padding.
- Minimal shadows.
- Clear headings.

Avoid excessive shadows, gradients and decorative borders.

### Forms

Forms should include:

- Visible labels.
- Clear placeholders.
- Helpful validation.
- Accessible error messages.
- Appropriate input types.

### Status indicators

Delivery statuses must be visually distinguishable.

Examples:

- Awaiting address.
- Address verification required.
- Address confirmed.
- Assigned.
- In transit.
- Delivered.
- Failed.

Never communicate status using colour alone. Include readable status text.

## 7. Cultural identity and visual motifs

The African-inspired identity should be subtle and intentional.

Possible design elements:

- Geometric patterns inspired by Yoruba textile motifs.
- Subtle Adire-inspired surface patterns.
- Warm earth tones.
- Carefully selected traditional pattern references.
- Custom illustrations reflecting Nigerian delivery experiences.

Avoid:

- Excessive tribal patterns.
- Random African masks and symbols.
- Unrelated cultural decorations.
- Overuse of national flags.
- Decorative Yoruba text that does not contribute to meaning.

Cultural elements must complement usability rather than compete with it.

## 8. Iconography and illustrations

Use a consistent icon library such as Lucide.

Icons should be:

- Simple.
- Recognisable.
- Consistent in stroke weight.
- Accessible with appropriate labels.

Illustrations should reflect actual product functionality.

Examples:

- Customer describing an address.
- AI interpreting landmarks.
- Rider receiving a destination.
- Customer confirming a location.

Do not introduce an unnecessary mascot. The product identity should stand on its own.

## 9. Accessibility requirements

Target WCAG 2.2 AA where practical.

Requirements:

- Sufficient colour contrast.
- Keyboard navigation.
- Visible focus indicators.
- Semantic HTML.
- Accessible form labels.
- Screen reader friendly status updates.
- Proper button labels.
- Responsive text scaling.
- Touch-friendly controls.

The interface must preserve Yoruba diacritics and multilingual text correctly.

---

# PART B: APPLICATION DESIGN STRUCTURE

## 10. Main application areas

### Vendor dashboard

Purpose: Allow vendors to manage delivery operations.

Main elements:

- Overview statistics.
- Recent deliveries.
- Delivery creation button.
- Address verification status.
- Pending actions.
- Delivery history.

### Delivery management

Purpose: Allow vendors to create and manage deliveries.

Main elements:

- Customer information.
- Destination description.
- Delivery status.
- Verification progress.
- Assigned rider.
- Delivery details.

### Wámi conversation interface

Purpose: Show how the AI understands customer location descriptions.

Main elements:

- Conversation messages.
- Language indicator.
- Voice interaction controls.
- Transcription display.
- Clarification questions.
- Verification progress.

### Location verification interface

Purpose: Allow customers to confirm their destinations.

Main elements:

- Structured address.
- Landmark information.
- Location candidates.
- Interactive map.
- Confirmation action.
- Reject or request clarification action.

### Rider dashboard

Purpose: Help riders understand and manage assigned deliveries.

Main elements:

- Assigned deliveries.
- Customer contact information.
- Confirmed location.
- Landmarks and directions.
- Navigation action.
- Delivery progress.

## 11. Core design experience

The most important screen is the address verification experience.

It should visually communicate the difference between:

1. Original customer description.
2. AI interpretation.
3. Suggested geographic location.
4. Customer-confirmed destination.

These must be separate visual states.

A customer should never mistake an AI interpretation for a verified destination.

---

# PART C: DESIGN RESEARCH

## 12. UI reference collection

Create this directory:

```text
design/
    references/
        dashboards/
        maps/
        conversations/
        mobile/
        typography/
        illustrations/
    design.md
    components.md
    assets.md
```

Collect reference screenshots from products with strong:

- Dashboard design.
- Mapping interfaces.
- Conversation experiences.
- Mobile navigation.
- Data visualisation.
- Form interactions.

Reference images should inspire the design, not be copied blindly.

### Design research instruction

Before implementing the frontend, the coding agent must:

1. Inspect every supplied reference image.
2. Identify common visual patterns.
3. Identify layout conventions.
4. Extract typography and colour patterns.
5. Identify component behaviour.
6. Compare the references against the Wámi brand identity.
7. Document the final design decisions in `design/design.md`.

If no reference images have been supplied, the agent must report that limitation rather than pretending to have analysed them.

## 13. Design documentation

The following files must exist:

**design.md**

Contains the complete visual design language.

**components.md**

Contains reusable component specifications.

**assets.md**

Contains icons, illustrations, logos and image references.

Changes to the approved design system must be documented.

---

# PART D: IMPLEMENTATION WORKFLOW

## 14. Core development philosophy

The development process follows three stages:

### RESEARCH

Understand the requirement, inspect the architecture, identify dependencies and establish acceptance criteria.

### IMPLEMENT

Build one small, complete feature at a time.

### TEST

Use automated tests and independent agents to challenge the implementation.

An agent must never assume that a feature is complete simply because it has generated code.

## 15. Vertical-slice implementation

Every implementation ticket must deliver one complete feature within its assigned application boundary.

Example:

A backend ticket for address extraction includes:

- API endpoint.
- Request validation.
- Business logic.
- AI provider interaction.
- Persistence where required.
- Error handling.
- Tests.

A separate frontend ticket implements:

- Address input interface.
- Loading states.
- Results display.
- Error handling.
- API integration.
- Frontend tests.

Do not combine unrelated frontend and backend implementation into one ticket.

The two tickets must share an approved API contract.

## 16. Ticket dependency management

Every ticket must specify:

- Ticket ID.
- Objective.
- Scope.
- Relevant specification documents.
- Dependencies.
- Files or modules expected to change.
- Acceptance criteria.
- Testing requirements.
- Completion status.

A ticket cannot begin until its required dependencies are completed.

Avoid unnecessarily large tickets.

Each ticket should be suitable for implementation and review by a fresh coding agent.

## 17. Fresh-agent review

After implementation, a fresh agent should independently inspect the work.

The reviewing agent must:

1. Read the original ticket.
2. Read the relevant specifications.
3. Inspect the actual code changes.
4. Challenge the implementation.
5. Identify missing edge cases.
6. Check security and authorization.
7. Review tests.
8. Run relevant checks.
9. Report whether acceptance criteria are satisfied.

The reviewing agent must not automatically trust the implementing agent's completion report.

## 18. Git workflow

Use feature branches.

Suggested naming:

```text
main
develop
feature/authentication
feature/delivery-creation
feature/address-extraction
feature/location-search
feature/verification
feature/voice-integration
```

Rules:

- Do not work directly on main.
- Use focused commits.
- Review changes before merging.
- Keep branches small.
- Run relevant tests before merging.
- Do not merge failing or unreviewed work.

Git worktrees may be used for independent agent tasks when their files and responsibilities do not conflict.

## 19. Agent handoff system

`state.md` is the source of truth for development progress.

Every agent must read it before implementation.

Every completed task must update:

- Current milestone.
- Completed tickets.
- In-progress tickets.
- Blocked tickets.
- Relevant architectural decisions.
- Known bugs.
- Next recommended task.

The agent must hand off unfinished work clearly.

## 20. Reusable agent skills

Keep reusable skills small and focused.

Recommended initial skills:

```text
.agents/
    skills/
        frontend-design/
            SKILL.md
        fastapi-development/
            SKILL.md
        database-engineering/
            SKILL.md
        ai-provider-integration/
            SKILL.md
        testing-and-review/
            SKILL.md
```

Each skill must describe:

- When it should be used.
- Relevant project constraints.
- Implementation rules.
- Common mistakes.
- Completion requirements.

Avoid creating too many skills. They should reduce repeated instructions, not overwhelm agent context.

---

# PART E: IMPLEMENTATION TICKET PLAN

## 21. Proposed ticket sequence

The initial implementation should use the following grouped tickets.

| Ticket | Scope | Priority |
|---|---|---|
| T01 | Monorepo scaffolding and configuration | P0 |
| T02 | Supabase authentication and profile backend | P0 |
| T03 | Authentication and responsive frontend | P0 |
| T04 | Delivery creation backend | P0 |
| T05 | Vendor dashboard and delivery frontend | P0 |
| T06 | Customer conversation and address collection backend | P0 |
| T07 | Responsive conversation interface | P0 |
| T08 | AI address extraction and clarification backend | P0 |
| T09 | Mapping and location candidate backend | P0 |
| T10 | Location candidate and confirmation interface | P0 |
| T11 | Rider assignment and delivery backend | P1 |
| T12 | Rider dashboard frontend | P1 |
| T13 | Voice and telephony integration | P1 |
| T14 | Integration testing, security review and demo polish | P0 |

Tickets must be further divided where their implementation would otherwise become too large.

## 22. Dependency order

```text
T01
 |
 +---- T02 ---- T03
 |
 +---- T04 ---- T05
 |
 +---- T06 ---- T07
 |
 +---- T08
 |
 +---- T09 ---- T10
 |
 +---- T11 ---- T12
 |
 +---- T13
 |
 +---- T14
```

This is a conceptual dependency overview. The actual implementation must respect API and database dependencies between tickets.

For example, address extraction must not be implemented as an isolated horizontal AI module that cannot be integrated with the conversation workflow.

## 23. Demo-focused implementation order

For the hackathon, prioritise the following end-to-end scenario:

1. Vendor creates a delivery.
2. Customer receives a verification request.
3. Customer describes their address.
4. Wámi AI understands the description.
5. Wámi asks a clarification question.
6. Customer provides more information.
7. System finds location candidates.
8. Customer confirms the correct location.
9. Vendor sees the verified destination.
10. Rider can view the destination.

Live AI phone calling should be added once the text-based workflow is stable.

---

# PART F: FINAL DEVELOPMENT RULES

## 24. Non-negotiable engineering requirements

1. No undocumented architectural changes.
2. No hardcoded provider dependencies in business logic.
3. No fabricated coordinates.
4. No automatic address verification based solely on AI confidence.
5. No frontend exposure of private credentials.
6. No bypassing authorization to simplify development.
7. No large unreviewed code changes.
8. No claiming tests passed without running them.
9. No starting tickets before dependencies are complete.
10. No declaring a task complete without satisfying its acceptance criteria.

## 25. Definition of design completion

The design system is ready when:

- Brand identity is documented.
- Colour tokens are defined.
- Typography is defined.
- Responsive layouts are specified.
- Main application screens are documented.
- Reusable components are documented.
- Accessibility requirements are established.
- UI references have been inspected or their absence documented.
- Design decisions are consistent across the application.

## 26. Final product philosophy

Wámi AI must not be built as an AI demonstration disguised as a delivery application.

It must be a genuine, usable delivery-location intelligence product.

Its visual identity should communicate Nigerian innovation.

Its engineering should communicate reliability.

Its AI should communicate naturally.

Its location verification should communicate trust.

**Wámi AI: Every location has a way. Wámi finds it.**