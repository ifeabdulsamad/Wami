# DOCUMENT 08: WÁMI AI UI REFERENCE BOARD AND SCREEN BY SCREEN SPECIFICATION

**Project:** Wámi AI  
**Document:** 08  
**Design direction:** Balanced African Identity  
**Product type:** Responsive multilingual delivery location clarification and verification platform  
**Primary stack:** Next.js, FastAPI, Supabase  
**Target languages:** English, Yoruba, Nigerian Pidgin and Hausa

---

## 1. Design vision

Wámi AI should look like a modern, trustworthy Nigerian technology product.

The interface should communicate three things immediately:

1. **Clarity:** Users should understand what is happening and what they need to do.
2. **Trust:** Customers must feel confident that their delivery location will be correctly understood.
3. **Cultural identity:** The product should have a recognisable Nigerian identity without relying on stereotypes or excessive decoration.

### Design principle

Modern first, culturally distinctive in the details.

The interface should use contemporary SaaS design patterns, clear typography, consistent spacing and intuitive interactions. Nigerian and Yoruba inspiration should appear through carefully selected colours, geometric patterns, language support and small visual details.

### Suggested tagline

**Every location has a way. Wámi finds it.**

---

## 2. Visual references and their intended use

The collected reference images are presented in the accompanying visual board. Use them as design inspiration, not as templates to reproduce.

| Reference | Design lesson | Wámi AI application |
|---|---|---|
| Smartpin dashboard | Clear navigation and operational cards | Vendor dashboard |
| Intercom conversation interface | Structured conversation and contextual information | AI clarification screen |
| Delivery tracking dashboard | Map, routes and delivery statuses | Location confirmation and rider dashboard |
| British Museum Adire textile | Geometric Nigerian textile patterns | Subtle brand decoration |
| Modern SaaS dashboard | Spacing, hierarchy and restrained components | Overall visual language |

### Reference handling

Create the following directory:

`design/references/`

Organise downloaded reference material as follows:

- `dashboard/`
- `conversation/`
- `maps-and-tracking/`
- `cultural-inspiration/`
- `mobile-layouts/`
- `brand-inspiration/`

Keep the original source URL and creator or publisher information in a `references.md` file.

Do not use reference images as production assets without checking their licensing and usage permissions. The images are primarily for design analysis.

---

## 3. Brand identity and design tokens

### 3.1 Colour palette

Use the following palette as the initial design system.

| Token | Hex | Intended use |
|---|---|---|
| Deep Forest | `#123C32` | Primary brand colour |
| Emerald | `#168568` | Primary actions and active states |
| Warm Ivory | `#FAF8F2` | Main background |
| Soft Sand | `#EEE8DA` | Secondary surfaces |
| Charcoal | `#202824` | Primary text |
| Nigerian Gold | `#D9A441` | Small highlights and cultural accents |
| Terracotta | `#C87553` | Selected warnings and secondary accents |
| Muted Sage | `#DCE9DF` | Soft success backgrounds |
| White | `#FFFFFF` | Cards and form surfaces |

### Colour usage rules

1. Deep Forest should establish the brand identity.
2. Emerald should indicate primary actions and active interface states.
3. Warm Ivory should provide a softer alternative to a completely white interface.
4. Gold should be used sparingly.
5. Terracotta should not be used as a general decorative colour for every screen.
6. Use accessible foreground and background combinations.
7. Never communicate status through colour alone. Include text and appropriate icons.

### 3.2 Typography

Recommended starting typeface: **Manrope** or **Inter**.

The selected font must support:

- English
- Yoruba characters and tone marks
- Nigerian Pidgin
- Hausa characters

Test actual Yoruba words with diacritics during implementation.

Typography hierarchy:

| Element | Suggested treatment |
|---|---|
| Main page heading | 32–40px, bold |
| Section heading | 22–28px, semibold |
| Card heading | 16–18px, semibold |
| Body text | 14–16px, regular |
| Supporting text | 12–14px |
| Buttons | 14–16px, semibold |
| Form labels | 13–14px, medium |

Use responsive typography rather than fixed desktop sizes everywhere.

### 3.3 Shape and spacing

- Card radius: 12–16px.
- Input radius: 10–12px.
- Button radius: 10–12px.
- Use consistent spacing based on a 4px or 8px scale.
- Keep enough white space around important information.
- Avoid excessive shadows.
- Use subtle borders to distinguish cards and form sections.

### 3.4 Cultural design elements

Use Adire inspired geometry as a secondary visual language.

Possible applications:

- Small decorative pattern behind the landing page hero.
- A subtle pattern in an empty state.
- A branded illustration on the onboarding screen.
- Small geometric details in the footer.
- A restrained loading animation.

Avoid placing patterns behind long text, maps, forms or important actions.

Do not use random African patterns without understanding their visual context.

---

## 4. Global application layout

### Desktop

The application should generally use:

- Left navigation sidebar.
- Top header with page title and account controls.
- Main content area.
- Contextual right panel where necessary.
- Cards and sections with consistent spacing.

The sidebar should be collapsible where appropriate.

### Tablet

- Reduce sidebar width or use a collapsible navigation.
- Allow dashboard cards to reorganise into two columns.
- Keep important actions visible.
- Avoid making map controls too small.

### Mobile

- Use a compact header.
- Use bottom navigation for frequently used actions where appropriate.
- Stack cards vertically.
- Use full width forms and buttons.
- Keep the most important action visible without excessive scrolling.
- Use a full screen or near full screen map experience for location confirmation.
- Make conversation actions easy to reach with one hand.

Mobile is a first class product experience, not simply a compressed desktop layout.

---

## 5. Screen by screen specification

## SCREEN 01: Landing page

**Purpose:** Explain the product and encourage vendors and delivery businesses to get started.

### Layout

1. Header with Wámi AI logo.
2. Navigation links.
3. Language selector.
4. Hero section.
5. Main call to action.
6. Product illustration or location verification preview.
7. How it works section.
8. Benefits section.
9. Footer.

### Hero content

Headline:

**Every location has a way. Wámi finds it.**

Supporting text:

Wámi AI helps delivery businesses understand difficult addresses through natural language, local landmarks and intelligent location verification.

Primary button:

**Get Started**

Secondary button:

**See How It Works**

### Visual direction

Use a warm ivory background, deep forest heading, emerald action button and a subtle Adire inspired decorative detail.

The hero illustration should communicate a conversation being transformed into a verified delivery destination.

Avoid generic AI robot illustrations.

### Behaviour

- Get Started opens registration.
- See How It Works scrolls to the explanation section.
- Language selector changes the landing page language.
- Navigation works on desktop and mobile.

---

## SCREEN 02: Authentication

**Purpose:** Allow vendors and authorised users to securely access the platform.

### Layout

- Wámi AI logo.
- Welcome heading.
- Email or phone field, depending on authentication implementation.
- Password field where applicable.
- Sign in button.
- Registration link.
- Password recovery.
- Language selector.

### Design requirements

Keep the page simple and trustworthy.

Avoid unnecessary illustrations and excessive content.

### Behaviour

- Validate required fields.
- Display understandable errors.
- Show loading feedback during authentication.
- Provide password visibility controls where relevant.
- Redirect users according to their account role.

---

## SCREEN 03: Vendor dashboard

**Purpose:** Give vendors an overview of deliveries and address verification activity.

### Layout

Left navigation:

- Overview
- Deliveries
- Create Delivery
- Verification History
- Customers
- Settings
- Help

Main dashboard:

- Welcome message.
- Delivery summary cards.
- Pending location verifications.
- Recently created deliveries.
- Recent activity.
- Quick create delivery action.

### Suggested summary cards

- Total deliveries
- Awaiting verification
- Verified locations
- Deliveries requiring attention

Only show real values returned by the backend. Do not create misleading statistics using hardcoded production data.

### Delivery table

Suggested columns:

- Delivery reference
- Customer
- Destination description
- Verification status
- Date created
- Action

### Status labels

- Awaiting verification
- In conversation
- Location found
- Confirmed
- Needs review

### Visual direction

Use the clean operational dashboard reference as inspiration.

Prioritise pending verification tasks. The main purpose of the dashboard is to help vendors resolve delivery location uncertainty quickly.

---

## SCREEN 04: Create delivery

**Purpose:** Allow a vendor to initiate a delivery and request customer location verification.

### Layout

Use a clear step based form.

Step 1: Customer details.

Step 2: Delivery information.

Step 3: Location clarification method.

Step 4: Review and send verification request.

### Fields

- Customer name
- Customer phone number
- Order reference
- Delivery description
- Optional existing address
- Preferred customer language

### Important behaviour

The vendor should not be required to provide a perfect street address.

The customer should be able to explain the destination using landmarks, local descriptions and directions.

### Primary action

**Send Verification Request**

### Validation

- Validate required fields.
- Validate phone number format.
- Display understandable validation errors.
- Confirm before sending the request.
- Prevent accidental duplicate submissions.

---

## SCREEN 05: Customer verification introduction

**Purpose:** Introduce the customer to Wámi AI and explain why location clarification is needed.

### Layout

- Wámi AI branding.
- Short personalised greeting.
- Delivery reference.
- Language selection.
- Explanation of the verification process.
- Start conversation button.

### Example copy

"Hello! We're helping confirm your delivery location so your rider can find you without difficulty."

### Actions

- Start verification.
- Change language.
- Request help.

### Important principle

The customer should understand that Wámi AI is helping the delivery reach the correct destination.

The interface should not make customers feel that their address is incorrect or that they have made a mistake.

---

## SCREEN 06: AI conversation interface

**Purpose:** Collect enough contextual information to identify the intended delivery destination.

This is one of the most important screens in the entire product.

### Layout

Header:

- Wámi AI identity.
- Conversation progress.
- Language indicator.
- Help option.

Conversation area:

- AI messages.
- Customer messages.
- Suggested responses.
- Text input.
- Send button.

Supporting information:

- Delivery reference.
- Optional conversation progress indicator.

### Conversation behaviour

The assistant should:

1. Greet the customer.
2. Ask for the location in the customer's preferred language.
3. Understand natural language descriptions.
4. Extract landmarks, neighbourhoods and directions.
5. Ask targeted follow up questions when information is incomplete.
6. Identify possible map locations.
7. Present candidate locations for customer confirmation.

### Example conversation

**Wámi AI:**

"Please describe where you would like your delivery to reach. You can mention a nearby landmark, shop, school or popular junction."

**Customer:**

"I'm around the big mosque after the filling station, close to the yellow building."

**Wámi AI:**

"Thank you. Can you tell me the name of the area or the nearest main road?"

The assistant should not ask multiple unnecessary questions when one clear question can resolve the uncertainty.

### Language behaviour

Support:

- English
- Yoruba
- Nigerian Pidgin
- Hausa

Language switching should be available without losing conversation context.

### Important design requirement

The AI should feel like a helpful local assistant.

Avoid exposing technical AI information, confidence scores or internal model terminology to customers.

---

## SCREEN 07: Location candidate confirmation

**Purpose:** Present possible destinations and allow the customer to select the correct one.

This screen is central to Wámi AI's trust and accuracy model.

### Layout

- Location confirmation heading.
- Interactive map.
- Candidate location markers.
- Candidate address cards.
- Landmark and area information.
- Confirmation action.
- Option to correct the location.

### Candidate card information

Where available, show:

- Suggested location name.
- Area or neighbourhood.
- Nearby landmark.
- Address description.
- Map preview.

### Actions

- Select this location.
- This is not my location.
- Edit my description.
- Add another landmark.
- Confirm destination.

### Critical interaction

The customer must explicitly confirm the intended destination.

The system must not treat an AI generated suggestion as a verified location.

### Confirmation copy

"Is this the correct place for your delivery?"

Primary action:

**Yes, Confirm This Location**

Secondary action:

**No, Let Me Correct It**

### Safety and trust

- Do not expose a candidate as verified before confirmation.
- Do not automatically select an uncertain result.
- Allow the customer to reject all candidates.
- Keep the original customer description available for review.
- Record confirmation and correction events.

---

## SCREEN 08: Verification success

**Purpose:** Inform the customer that their destination has been successfully confirmed.

### Layout

- Success illustration or simple location icon.
- Confirmation heading.
- Confirmed destination summary.
- Delivery reference.
- Completion message.

### Example copy

"Your delivery location has been confirmed. We've shared the verified destination with the delivery team."

### Behaviour

- Show the confirmed location.
- Show the delivery reference.
- Avoid exposing unnecessary personal information.
- Provide an option to contact the vendor if the customer notices a mistake.

---

## SCREEN 09: Rider dashboard

**Purpose:** Help riders understand where a delivery should go and what location details matter.

### Layout

- Assigned deliveries.
- Delivery status.
- Customer destination.
- Confirmed landmarks.
- Directions or map link.
- Customer contact action where authorised.

### Delivery detail

Display:

- Delivery reference.
- Confirmed destination.
- Landmark description.
- Area and neighbourhood.
- Customer supplied directions.
- Verification status.

### Important distinction

Show confirmed location information separately from unverified original descriptions.

Riders should be able to recognise which information has been explicitly confirmed by the customer.

---

## SCREEN 10: Mobile navigation and responsive interaction

**Purpose:** Make the core workflows accessible on smaller devices.

### Navigation

Vendor mobile navigation should prioritise:

- Dashboard
- Deliveries
- Create
- Settings

Customer verification should avoid complicated navigation.

### Mobile interaction requirements

- Large touch targets.
- Clear form labels.
- Readable text.
- Minimal horizontal scrolling.
- Accessible buttons.
- Map controls that do not obstruct important content.
- Keyboard friendly forms.
- Persistent access to important conversation actions.

### Map interaction

The map should support:

- Pin selection.
- Zoom controls.
- Dragging or repositioning a marker where supported.
- Candidate selection.
- A clear confirmation action.

If the map is unavailable or cannot identify a useful result, the customer should still have a way to describe and confirm the location.

---

## 6. Shared reusable components

Create a consistent component library.

### Brand components

- WamiLogo
- BrandPattern
- LanguageSelector
- BrandButton

### Layout components

- AppSidebar
- AppHeader
- MobileNavigation
- PageContainer
- SectionHeader

### Form components

- TextInput
- PhoneInput
- SelectInput
- TextArea
- FormField
- FormError

### Delivery components

- DeliveryCard
- DeliveryTable
- DeliveryStatusBadge
- DeliverySummaryCard

### Conversation components

- ChatMessage
- ChatInput
- SuggestedReply
- ConversationHeader
- ConversationProgress

### Location components

- LocationMap
- LocationCandidateCard
- LocationMarker
- LandmarkList
- LocationConfirmationPanel

### Feedback components

- SuccessState
- EmptyState
- LoadingState
- ErrorState
- ConfirmationDialog

All shared components should use the same design tokens and interaction conventions.

---

## 7. Motion and interaction principles

Animations should communicate state changes, not distract users.

Recommended interactions:

- Subtle hover states.
- Short button transitions.
- Smooth opening and closing of panels.
- Conversation message appearance.
- Clear map marker selection.
- Loading indicator while the AI is processing.
- Success feedback after location confirmation.

Avoid excessive animated backgrounds, constant bouncing icons and decorative animations that reduce performance.

Respect reduced motion preferences.

---

## 8. Accessibility requirements

The interface must support:

- Keyboard navigation.
- Visible focus indicators.
- Accessible form labels.
- Appropriate contrast.
- Screen reader friendly status messages.
- Clear error descriptions.
- Touch friendly controls.
- Readable typography at mobile sizes.
- Language appropriate text rendering.

Do not depend exclusively on colour to communicate delivery or verification status.

---

## 9. Design implementation requirements

### Suggested frontend structure

```text
frontend/
  app/
    (marketing)/
    (auth)/
    vendor/
    customer/
    rider/
  components/
    brand/
    layout/
    forms/
    dashboard/
    conversation/
    location/
    feedback/
  styles/
    tokens.css
    globals.css
  lib/
  hooks/
  types/
```

### Design system files

```text
design/
  references/
    dashboard/
    conversation/
    maps-and-tracking/
    cultural-inspiration/
    mobile-layouts/
    brand-inspiration/
  tokens/
    colors.md
    typography.md
    spacing.md
    components.md
  screens/
    landing.md
    authentication.md
    vendor-dashboard.md
    create-delivery.md
    customer-verification.md
    conversation.md
    location-confirmation.md
    rider-dashboard.md
    responsive-navigation.md
  references.md
```

### Technical requirements

- Build responsive components.
- Keep reusable components separate from page specific logic.
- Use shared design tokens.
- Keep business logic outside presentational components.
- Support dynamic language changes.
- Use realistic loading, error and empty states.
- Do not hardcode fake production statistics.
- Keep map functionality independent of the chosen map provider.
- Keep AI conversation functionality independent of the chosen LLM provider.

---

## 10. Design acceptance criteria

The design is considered ready for implementation when:

- [ ] All ten screen specifications have been reviewed.
- [ ] Desktop, tablet and mobile layouts are considered.
- [ ] The colour palette and typography are documented.
- [ ] Reusable component definitions are documented.
- [ ] The landing page communicates the product clearly.
- [ ] The vendor can understand pending verification tasks.
- [ ] The customer can complete the conversation without confusion.
- [ ] Location candidates are easy to compare.
- [ ] Explicit customer confirmation is required.
- [ ] The rider can distinguish verified destination details.
- [ ] Yoruba diacritics and Hausa text render correctly.
- [ ] Loading, error, empty and success states are designed.
- [ ] Accessibility has been considered.
- [ ] Reference images and source information are organised.
- [ ] No reference design has been copied without considering licensing.

---

## 11. Instructions for Antigravity and Hermes Agent

Use the following prompt when beginning UI implementation.

### Primary design instruction

You are implementing the frontend of Wámi AI, a multilingual Nigerian delivery location clarification and verification platform.

Read the project documentation and shared project state before making changes.

Your design direction is Balanced African Identity.

Build a modern, polished, responsive SaaS application with a subtle Nigerian and Yoruba inspired visual identity.

Use the documented design tokens, component specifications, visual references and screen requirements.

Study the reference images in `design/references/`. Identify the visual principles behind their layouts, spacing, typography, hierarchy and interactions. Do not copy their exact interfaces.

### Mandatory requirements

1. Use Next.js.
2. Build reusable components.
3. Follow the documented colour palette.
4. Use accessible typography.
5. Support mobile, tablet and desktop.
6. Support English, Yoruba, Nigerian Pidgin and Hausa.
7. Preserve Yoruba tone marks and other language specific characters.
8. Implement meaningful loading, error, empty and success states.
9. Do not invent production data.
10. Do not treat unconfirmed map results as verified destinations.
11. Keep the UI independent of a specific AI provider.
12. Keep the UI independent of a specific map provider where practical.

### Implementation sequence

1. Review the project state and documentation.
2. Inspect the reference images.
3. Create the design tokens.
4. Create shared layout components.
5. Implement authentication screens.
6. Implement the vendor dashboard.
7. Implement the create delivery workflow.
8. Implement customer verification.
9. Implement the AI conversation interface.
10. Implement location confirmation.
11. Implement rider screens.
12. Complete responsive behaviour.
13. Test all screen states.

Work in small, reviewable vertical slices. Do not attempt to implement every screen in one large operation.

Before declaring a screen complete, test its actual interactions and responsive behaviour.

---

## 12. Testing instructions for a fresh review agent

A separate testing agent should inspect the implementation without assuming that the original implementation is correct.

Review against:

- This document.
- Document 06: Implementation Roadmap and AI Agent Instructions.
- Document 07: Design System and Development Workflow.
- The shared `state.md` file.
- The original product requirements.

Test:

1. Visual consistency.
2. Responsive behaviour.
3. Navigation.
4. Form validation.
5. Conversation interaction.
6. Language switching.
7. Map candidate selection.
8. Explicit customer confirmation.
9. Error and loading states.
10. Accessibility.

Report each issue with its screen, reproduction steps, expected behaviour and actual behaviour.

Do not mark a screen as complete merely because it renders without errors.

---

## 13. External design and technical references

These resources support the design and implementation process.

1. Mapbox Delivery Web App: https://docs.mapbox.com/help/demo-apps/delivery-web-app/
2. Mapbox Geocoding Guide: https://docs.mapbox.com/mapbox-search-js/guides/geocoding/
3. Mapbox GL JS Examples: https://docs.mapbox.com/mapbox-gl-js/example/
4. CMS Design System for Designers: https://design.cms.gov/getting-started/for-designers/
5. British Museum Adire textile reference: https://www.britishmuseum.org/collection/object/E_Af1993-02-263
6. Intercom customer support interface: https://www.intercom.com/why-choose-intercom

These resources are reference material. They do not dictate the final Wámi AI implementation.

---

## 14. Final design decision

Wámi AI will use a balanced African inspired modern SaaS design.

The product should not look like a generic foreign delivery application, nor should it use cultural decoration at the expense of usability.

Its identity should come from the combination of:

- Deep forest and emerald brand colours.
- Warm ivory backgrounds.
- Clean modern typography.
- Subtle Adire inspired geometric details.
- Natural multilingual conversation.
- Clear location confirmation.
- Trustworthy delivery workflows.

**Final design principle: Make finding a location feel as natural as explaining it to someone who knows the neighbourhood.**