# Wámi AI
## Product Requirements Document (PRD)

**Version:** 1.0  
**Status:** Initial specification  
**Product category:** AI powered address intelligence and delivery coordination  
**Initial market:** Nigeria  
**Preferred technology stack:** Next.js, FastAPI, Supabase  
**Hackathon track:** Work, AI for Business and Work

**Product tagline:** Every location has a way. Wámi finds it.

---

# 1. Product Overview

## 1.1 Product vision

Wámi AI is a multilingual, voice powered address intelligence and delivery coordination platform designed to help businesses, customers and delivery riders overcome the challenges of informal, incomplete and landmark based addresses.

In many Nigerian communities, people do not always communicate their locations using formal street addresses. They may describe locations through landmarks, nearby businesses, junctions, local directions, neighbourhood names or familiar buildings.

Traditional address systems and delivery applications often struggle to interpret these descriptions accurately.

Wámi AI bridges this gap using artificial intelligence, conversational voice interaction, location intelligence and customer confirmation.

A customer should be able to explain where they are naturally, in a language they understand. Wámi AI should interpret the description, identify missing information, ask relevant follow up questions and help establish a location that the customer can confirm.

The verified location and delivery instructions are then made available to the assigned delivery rider.

## 1.2 Product mission

Make location identification and delivery coordination easier, more accurate and more accessible for Nigerian businesses and their customers.

## 1.3 Core value proposition

Wámi AI transforms informal location descriptions into structured, customer confirmed delivery information.

It reduces the communication gap between customers, vendors and delivery riders.

---

# 2. Problem Statement

## 2.1 The problem

Many Nigerian deliveries experience difficulties because customers cannot always provide precise, standardised addresses.

A customer may describe their location using statements such as:

- I am behind the old market.
- Enter the street beside the blue pharmacy.
- My house is close to the second filling station.
- Turn left after the big mosque.
- I am around the junction opposite the school.

These descriptions may be understandable to local residents but difficult for delivery riders, particularly those unfamiliar with the neighbourhood.

## 2.2 Problems experienced by stakeholders

**Customers**

- Difficulty describing their exact location.
- Repeated calls from delivery riders.
- Language barriers.
- Frustration when riders cannot find them.
- Uncertainty about whether a rider understands their directions.

**Vendors**

- Failed or delayed deliveries.
- Repeated communication with customers.
- Increased operational costs.
- Difficulty coordinating multiple deliveries.
- Poor customer delivery experiences.

**Delivery riders**

- Incomplete address information.
- Confusing landmarks.
- Difficulty identifying the correct building.
- Time wasted searching for customers.
- Repeated calls and navigation corrections.

## 2.3 Proposed solution

Wámi AI provides a conversational address intelligence system that:

1. Contacts customers through an AI powered voice call or web interface.
2. Communicates in the customer's selected language.
3. Understands natural location descriptions.
4. Extracts useful address information and landmarks.
5. Identifies missing or ambiguous information.
6. Asks targeted follow up questions.
7. Searches for possible locations using mapping services.
8. Requests GPS sharing when necessary.
9. Obtains customer confirmation before marking a location as verified.
10. Makes the confirmed information available to the delivery rider.

---

# 3. Product Goals and Objectives

## 3.1 Primary goals

1. Help businesses obtain more useful delivery location information.
2. Reduce confusion caused by informal and incomplete addresses.
3. Support multilingual communication.
4. Convert natural language descriptions into structured location information.
5. Provide riders with clear delivery instructions.
6. Establish a reusable address intelligence service that can eventually integrate with other platforms.

## 3.2 Hackathon MVP objectives

The MVP must demonstrate the following complete workflow:

1. A vendor creates a delivery.
2. The vendor initiates an AI customer call.
3. The customer communicates their location.
4. The AI understands and extracts relevant landmarks.
5. The AI asks questions when information is insufficient.
6. The customer shares or confirms their location.
7. Wámi AI stores the confirmed location.
8. The rider dashboard displays the location and delivery instructions.

If a real outbound phone call cannot be completed, the web based customer conversation must still demonstrate the core address intelligence workflow.

## 3.3 Success metrics

Initial targets for the MVP, to be validated through testing:

| Metric | Initial target |
|---|---:|
| Successful address extraction in test scenarios | At least 85% |
| Correct identification of missing address details | At least 80% |
| Customer confirmation before verified status | 100% |
| Successful end to end demonstration | 100% of planned demo runs |
| Supported language workflows | 4 |
| Rider access to confirmed delivery information | 100% |

These are development targets, not claims of existing product performance.

---

# 4. Target Users and Personas

## 4.1 Vendors

**Description:** Businesses that sell products and need to deliver orders to customers.

**Needs:**
- Create delivery requests.
- Enter customer information.
- Initiate address verification.
- Monitor call outcomes.
- Assign delivery riders.
- Track delivery progress.

**Primary goal:** Ensure that every delivery has useful and reliable location information.

## 4.2 Customers

**Description:** People receiving products or services from businesses.

**Needs:**
- Explain their location naturally.
- Communicate in a preferred language.
- Correct misunderstood information.
- Share GPS location when necessary.
- Confirm the final location.

**Primary goal:** Help the delivery rider find the correct location without unnecessary communication.

## 4.3 Delivery riders

**Description:** Individuals responsible for collecting and delivering orders.

**Needs:**
- View assigned deliveries.
- Access confirmed map locations.
- Read landmark based instructions.
- Contact customers when necessary.
- Update delivery status.

**Primary goal:** Find the correct delivery destination efficiently.

## 4.4 Administrators

**Description:** Platform operators responsible for managing the system.

**Needs:**
- Manage vendors and riders.
- Monitor platform activity.
- Review failed verification attempts.
- Manage access and permissions.
- Monitor operational performance.

**Primary goal:** Maintain a reliable and secure platform.

---

# 5. Supported Languages

Wámi AI is intended to support:

1. English
2. Yoruba
3. Nigerian Pidgin
4. Hausa

The system should allow customers to communicate in their preferred language.

Language detection should identify the customer's language where possible, but customers must also be able to select or correct it.

The architecture should support language specific speech recognition, natural language understanding and voice generation.

Important requirement: language support must be tested independently. The product must not claim that a language is fully supported until its speech recognition and response quality have been validated.

---

# 6. Product Scope

## 6.1 MVP features

### A. Authentication and user management

Users should be able to access the platform according to their roles.

Required functionality:

- User registration.
- User login.
- Logout.
- Role based access.
- User profile management.
- Protected application routes.

Initial roles:

- Vendor
- Rider
- Administrator

Customers do not necessarily need platform accounts for the initial verification workflow.

### B. Vendor dashboard

The vendor dashboard should provide:

- Delivery overview.
- Delivery creation.
- Customer information entry.
- AI call initiation.
- Address verification status.
- Rider assignment.
- Delivery status monitoring.
- Delivery history.

### C. Delivery creation

Vendors should be able to create delivery requests.

Required fields:

- Customer name.
- Customer phone number.
- Order reference.
- Optional initial address description.
- Preferred language, if known.
- Delivery notes.
- Assigned rider, when available.

The system should generate a unique delivery reference.

### D. AI voice interaction

The platform should support initiating an outbound customer call through an integrated telephony provider.

The AI should:

- Introduce itself as Wámi AI.
- Explain why it is contacting the customer.
- Ask permission to continue the conversation.
- Identify or confirm the customer's language.
- Ask the customer to describe their location.
- Understand relevant location details.
- Ask follow up questions.
- Summarise the extracted information.
- Request location sharing or confirmation when needed.
- End the conversation politely.

The system must handle:

- Unanswered calls.
- Rejected calls.
- Interrupted calls.
- Poor speech recognition.
- Unsupported language input.
- Incomplete descriptions.
- Repeated clarification attempts.

The application should provide a web based conversation fallback.

### E. Address intelligence engine

This is the core intelligence capability of Wámi AI.

The engine should transform natural language location descriptions into structured information.

It should identify:

- State.
- City.
- Neighbourhood.
- Street.
- Junction.
- Nearby landmarks.
- Building descriptions.
- Relative directions.
- Additional delivery instructions.

Not every field will be available for every customer.

The engine should distinguish between:

- Information explicitly supplied by the customer.
- Information inferred by the AI.
- Information returned by external mapping services.
- Information confirmed by the customer.

It must not invent missing address details.

### F. Conversational clarification

The AI should identify missing or ambiguous information and ask relevant questions.

Example:

Customer: "My house is behind the old market."

Wámi AI: "Can you tell me which entrance or nearby landmark is closest to your house?"

Customer: "There is a blue pharmacy beside the entrance."

Wámi AI: "Thank you. Is the blue pharmacy directly beside the entrance you use?"

The AI should avoid asking unnecessary questions when sufficient information is already available.

### G. Location verification

The system should search for possible locations using a mapping or geocoding provider.

It should support:

- Candidate location search.
- Location comparison.
- GPS sharing requests.
- Customer confirmation.
- Location correction.
- Verification status updates.

A candidate location must never automatically become a verified location.

A location may only be marked confirmed after an appropriate confirmation process, such as explicit customer confirmation of a candidate or customer authorised GPS sharing followed by confirmation.

### H. Rider dashboard

Riders should be able to:

- View assigned deliveries.
- See customer information necessary for delivery.
- View confirmed map coordinates.
- Read landmark descriptions.
- Read delivery instructions.
- Contact customers when necessary.
- Update delivery status.
- Report incorrect or inaccessible locations.

Riders must not be presented with unconfirmed coordinates as verified destinations.

### I. Delivery tracking

Initial delivery statuses:

- Awaiting address verification.
- Verification in progress.
- Address confirmed.
- Ready for pickup.
- Picked up.
- In transit.
- Delivered.
- Delivery failed.
- Cancelled.

### J. Admin dashboard

Administrators should be able to:

- View registered users.
- Manage vendors.
- Manage riders.
- View delivery records.
- Monitor verification activity.
- Review failed calls.
- Review operational metrics.
- Manage platform settings.

---

# 7. Main User Workflows

## 7.1 Vendor workflow

1. Vendor logs in.
2. Vendor opens the delivery dashboard.
3. Vendor creates a delivery.
4. Vendor enters the customer's information.
5. Vendor selects the customer's language when known.
6. Vendor initiates address verification.
7. Wámi AI contacts the customer.
8. The vendor monitors the verification result.
9. The vendor assigns a rider when appropriate.
10. The vendor monitors delivery progress.

## 7.2 Customer workflow

1. Customer receives a call or opens a secure web link.
2. Wámi AI introduces itself.
3. Customer agrees to continue.
4. Customer selects or confirms a preferred language.
5. Customer describes their location.
6. AI extracts address details.
7. AI asks relevant questions.
8. Customer provides missing information.
9. AI requests GPS sharing if necessary.
10. Customer reviews the proposed location.
11. Customer confirms or corrects the information.
12. Wámi AI saves the verified location.

## 7.3 Rider workflow

1. Rider logs in.
2. Rider opens assigned deliveries.
3. Rider selects a delivery.
4. Rider views the confirmed location.
5. Rider reads landmark based instructions.
6. Rider navigates to the destination.
7. Rider updates delivery status.
8. Rider reports any delivery problem.

## 7.4 Administrator workflow

1. Administrator logs in.
2. Administrator views platform activity.
3. Administrator manages vendor and rider accounts.
4. Administrator monitors delivery verification.
5. Administrator reviews failed interactions.
6. Administrator investigates reported problems.

---

# 8. AI Architecture Requirements

Wámi AI should use one coordinated AI orchestration layer with specialised capabilities.

The MVP should avoid unnecessary complexity from multiple independent autonomous agents.

## 8.1 Language intelligence module

Responsibilities:

- Detect language.
- Process customer speech or text.
- Maintain conversation context.
- Generate responses in the selected language.

## 8.2 Address intelligence module

Responsibilities:

- Extract location entities.
- Identify landmarks.
- Identify relative directions.
- Structure informal address descriptions.
- Detect ambiguous or missing information.

## 8.3 Location verification module

Responsibilities:

- Search candidate locations.
- Compare possible locations.
- Request GPS sharing when appropriate.
- Record customer confirmation.
- Maintain verification status.

## 8.4 Conversation orchestration module

Responsibilities:

- Manage conversation state.
- Decide when clarification is required.
- Select the next question.
- Handle corrections.
- Manage retries and escalation.

## 8.5 Delivery coordination module

Responsibilities:

- Save verified address information.
- Update delivery records.
- Notify vendors and riders.
- Generate rider friendly delivery instructions.

## 8.6 AI reliability requirements

The AI must:

- Never fabricate GPS coordinates.
- Never treat a vague landmark description as verified.
- Preserve the original customer description.
- Clearly distinguish candidate and confirmed locations.
- Ask for clarification when confidence is insufficient.
- Provide a safe fallback when speech recognition fails.
- Avoid making unsupported claims about location accuracy.

---

# 9. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-001 | Users can authenticate | Must have |
| FR-002 | Users have role based permissions | Must have |
| FR-003 | Vendors can create deliveries | Must have |
| FR-004 | Vendors can initiate verification | Must have |
| FR-005 | AI can receive customer descriptions | Must have |
| FR-006 | AI can extract landmarks | Must have |
| FR-007 | AI can ask clarification questions | Must have |
| FR-008 | Customers can confirm locations | Must have |
| FR-009 | System can store confirmed coordinates | Must have |
| FR-010 | Riders can view assigned deliveries | Must have |
| FR-011 | Riders can view location instructions | Must have |
| FR-012 | Riders can update delivery status | Must have |
| FR-013 | System can support four target languages | Must have, subject to validation |
| FR-014 | System can initiate real phone calls | Target for MVP |
| FR-015 | System can provide delivery analytics | Should have |
| FR-016 | System can expose external integration APIs | Architecture requirement, later implementation |

---

# 10. Non Functional Requirements

## 10.1 Performance

- Dashboard pages should load efficiently.
- API responses should be designed for low latency.
- AI interactions should provide timely responses.
- Long running operations should not block unrelated application functionality.

## 10.2 Reliability

- Failed calls should be recorded.
- Delivery records should remain consistent.
- Failed integrations should return understandable errors.
- The web conversation fallback should remain available if telephony fails.
- Verification history should be preserved.

## 10.3 Security

- Authentication is required for protected application features.
- Role based access control must be enforced on the backend.
- Database access must use appropriate Supabase Row Level Security policies.
- API secrets must remain server side.
- Customer phone numbers and location information must be protected.
- Access to sensitive delivery information must be restricted.

## 10.4 Privacy

Wámi AI must:

- Explain why customer location information is requested.
- Obtain appropriate permission before GPS sharing.
- Use customer location information only for legitimate delivery purposes.
- Provide a way to correct inaccurate information.
- Avoid collecting unnecessary personal data.
- Handle voice recordings and transcripts responsibly.
- Avoid enabling call recording by default unless properly disclosed and justified.

The implementation must consider the Nigeria Data Protection Act 2023 and applicable data protection requirements.

## 10.5 Scalability

The system should be designed so that:

- Additional vendors can register.
- Additional riders can be assigned.
- More languages can be introduced.
- External mapping and voice providers can be replaced.
- Other applications can integrate through APIs.

---

# 11. Technical Requirements

## 11.1 Frontend

**Technology:** Next.js with TypeScript.

Responsibilities:

- Vendor dashboard.
- Rider dashboard.
- Customer verification interface.
- Admin dashboard.
- Authentication interfaces.
- Realtime status updates.

## 11.2 Backend

**Technology:** Python FastAPI.

Responsibilities:

- Business logic.
- Authentication validation.
- Delivery management.
- AI orchestration.
- Address extraction.
- Location verification.
- Telephony integration.
- External API integration.

## 11.3 Database and authentication

**Technology:** Supabase.

Responsibilities:

- PostgreSQL database.
- Authentication.
- User profiles.
- Delivery records.
- Address records.
- Conversation history.
- Realtime notifications.
- Access control.

## 11.4 Voice and speech

The platform should use an interchangeable provider architecture for:

- Outbound phone calls.
- Speech to text.
- Text to speech.
- Voice call webhooks.

Provider selection must depend on API availability, Nigerian number support, language quality, latency, pricing and documentation.

No provider should be treated as confirmed until its capabilities have been tested.

## 11.5 Mapping

The platform should integrate with a mapping or geocoding service for:

- Candidate location search.
- Coordinate retrieval.
- Map display.
- Navigation handoff.

The system must preserve the distinction between a mapping result and a customer confirmed destination.

## 11.6 Future API capability

The backend should be designed with clear service boundaries so external applications can eventually access address intelligence through authenticated API endpoints.

---

# 12. Initial Data Requirements

The initial database should support the following entities:

1. Profiles
2. Vendors
3. Riders
4. Customers
5. Deliveries
6. Addresses
7. Landmarks
8. Voice calls
9. Conversations
10. Agent events
11. Notifications

A delivery should be associated with a customer, vendor and optionally an assigned rider.

Address information should preserve the original description, extracted structured fields, candidate locations, coordinates and verification history.

## 12.1 Example delivery record

```json
{
  "delivery_reference": "WAMI-001",
  "customer_name": "Example Customer",
  "phone": "+234XXXXXXXXXX",
  "language": "yoruba",
  "original_description": "Behind the old market",
  "landmarks": [
    "Old market",
    "Blue pharmacy",
    "Yellow gate"
  ],
  "coordinates": {
    "latitude": null,
    "longitude": null
  },
  "verification_status": "pending",
  "delivery_status": "awaiting_verification"
}
```

This is an illustrative record, not an existing database implementation.

---

# 13. Verification States

The address verification lifecycle should use the following states:

**Pending:** No usable location information has been confirmed.

**Candidate found:** The system has identified one or more possible locations.

**Needs clarification:** The information is incomplete or ambiguous.

**Awaiting customer confirmation:** A candidate or shared location is waiting for customer approval.

**Confirmed:** The customer has explicitly confirmed the location through an accepted verification process.

**Needs review:** Automated verification could not establish a sufficiently reliable result.

The delivery workflow must not confuse address verification status with delivery progress.

---

# 14. Out of Scope for the Initial MVP

The following features are not required for the first working version:

- Native Android application.
- Native iOS application.
- Advanced multi rider route optimisation.
- Independent foundation model training.
- Nationwide landmark database.
- Enterprise logistics integrations.
- Automated payments.
- Predictive delivery analytics.
- International expansion.
- Complex fleet management.

These features may be considered after the MVP has been validated.

---

# 15. Risks and Mitigation

## 15.1 Poor speech recognition

**Risk:** Speech services may misunderstand local accents or languages.

**Mitigation:** Test each target language, support text input, allow customer corrections and provide a web fallback.

## 15.2 Inaccurate location results

**Risk:** Mapping services may return the wrong candidate.

**Mitigation:** Require customer confirmation and preserve the original location description.

## 15.3 Telephony integration problems

**Risk:** Outbound calls may fail due to provider limitations.

**Mitigation:** Keep the voice provider interchangeable and maintain a working web conversation interface.

## 15.4 Network interruptions

**Risk:** Customer conversations may be interrupted.

**Mitigation:** Preserve conversation state and provide a retry or secure web link.

## 15.5 Privacy concerns

**Risk:** Customers may be uncomfortable sharing location information.

**Mitigation:** Explain the purpose, obtain permission and restrict access to location data.

## 15.6 Overengineering

**Risk:** Too many agents, integrations and features may delay the MVP.

**Mitigation:** Build one coordinated intelligence engine and implement small, independently testable features.

---

# 16. MVP Acceptance Criteria

The MVP is considered functionally demonstrable when the following workflow succeeds:

1. A vendor can log in.
2. A vendor can create a delivery.
3. The system generates a delivery reference.
4. The vendor can initiate a customer verification session.
5. The customer can communicate through the phone or web interface.
6. The AI can extract relevant landmarks and address details.
7. The AI can ask a meaningful clarification question.
8. The customer can share or confirm a location.
9. The system records the verification status correctly.
10. The confirmed location is visible to the assigned rider.
11. The rider can view delivery instructions.
12. The rider can update delivery status.
13. Unconfirmed locations are never presented as verified.
14. Errors and failed interactions are recorded.

Testing must include incomplete descriptions, ambiguous landmarks, incorrect candidate locations, missed calls, language changes and GPS permission denial.

---

# 17. Hackathon Demonstration Scenario

The demonstration should show a complete delivery verification workflow.

**Scenario: A restaurant delivery in Ilorin, Kwara State.**

1. The restaurant vendor logs into Wámi AI.
2. The vendor creates a delivery and enters a customer's phone number.
3. The vendor initiates address verification.
4. The customer receives an AI phone call or opens the web fallback.
5. The customer responds in Yoruba or Nigerian Pidgin.
6. The AI extracts the neighbourhood and nearby landmarks.
7. The AI asks a clarification question.
8. The customer shares their GPS location through a secure link.
9. The customer confirms the displayed location.
10. The vendor sees the confirmed status.
11. The rider dashboard receives the location and instructions.
12. The rider updates the delivery status.

The demonstration should highlight the difference between a traditional address form and a system that understands how people naturally describe their locations.

---

# 18. Product Roadmap

## Phase 1: Hackathon MVP

- Authentication.
- Vendor dashboard.
- Delivery creation.
- AI address extraction.
- Conversational clarification.
- Location confirmation.
- Rider dashboard.
- Basic delivery status tracking.
- Working voice integration where feasible.

## Phase 2: Operational product

- Improved multilingual speech support.
- More robust call handling.
- Better location matching.
- Analytics.
- Vendor management.
- Rider management.
- Improved notifications.
- Operational monitoring.

## Phase 3: Platform expansion

- Public developer API.
- E-commerce integrations.
- Logistics integrations.
- Additional mapping providers.
- Expanded language coverage.
- Local landmark intelligence.
- Enterprise features.

---

# 19. Product Principles

Every implementation decision should follow these principles:

1. **Accuracy before automation:** Never fabricate location information.
2. **Customer confirmation matters:** The customer must have a way to verify or correct the proposed location.
3. **Local language accessibility:** Customers should be able to explain locations naturally.
4. **Simple interactions:** Ask only the questions necessary to establish a useful location.
5. **Privacy by design:** Protect personal information and location data.
6. **Modular architecture:** External services must be replaceable.
7. **Testable intelligence:** AI outputs must be evaluated against defined scenarios.
8. **Real user value:** Prioritise solving address confusion over adding unnecessary features.

---

# 20. Final Product Definition

Wámi AI is a multilingual address intelligence and delivery coordination platform that helps businesses turn informal customer location descriptions into structured, customer confirmed delivery information.

Its initial product is a standalone platform for vendors, customers and riders, with an architecture designed to support future API integrations.

Its core competitive capability is not simply making phone calls or displaying maps.

It is understanding how people describe their locations, identifying what is missing, asking the right questions and helping establish a location that the customer confirms.

**Wámi AI: Every location has a way. Wámi finds it.**