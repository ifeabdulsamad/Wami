# Wámi AI — External Provider Evaluation & Abstraction Design

**Status:** Approved Baseline Provider Strategy (2026-12-17)  
**Date:** 2026-12-17  
**Covers:** LLM Integration (Awaari / Awarri), Mapping Providers (Mapbox, Google Maps, OpenStreetMap), and Voice / Speech / Telephony Providers.

> No providers have been integrated, called, or installed during this planning phase. Unverified vendor details are explicitly marked so no code is written against guessed APIs.

---

## 1. LLM Integration: Awaari / Awarri & Provider Abstraction

### 1.1 Confirmed Facts vs. Unverified Details
- **Naming & Identity (Confirmed):** Existing Wámi specs (`AI AGENT ARCHITECTURE AND TOOL SPECIFICATIONS.md`, `Database schema.md`) spell the provider `Awaari`. Public verification shows the Nigerian AI company is **Awarri** (`awarri.com`), co-developer (with Nigeria's FMCIDE / NCAIR) of **N-ATLaS** (open-weights multilingual LLM built on Llama-3 8B for English, Yorùbá, Hausa, Igbo, and Nigerian-accented English) and **Awarri Studio** (localized ASR/TTS APIs supporting Yorùbá, Hausa, Igbo, Nigerian Pidgin, and Nigerian English).
- **API Pattern (Confirmed pattern, unverified project gateway):** Public integrations around Awarri / OpenAtlas / AvariAPI follow OpenAI-compatible REST conventions (`POST /v1/chat/completions`, `Authorization: Bearer <key>`). Hosted `N-ATLaS` open-weights licenses carry commercial user thresholds (e.g., 1,000 MAU free tier on Hugging Face weights) and studio/managed tiers use credit or Naira/USD billing.
- **Explicitly UNVERIFIED items (Must be verified before coding `AwaariProvider`):**
  1. **Official hosted API base URL (`AWAARI_BASE_URL`):** Not present in the repository; public docs do not expose a single self-serve universal production URL without developer portal onboarding.
  2. **Exact authentication header / key provisioning:** Whether the project owner holds an **Awarri Studio** key, **OpenAtlas** key, or self-hosted **N-ATLaS** inference endpoint.
  3. **Exact model ID string (`AWAARI_MODEL`):** e.g., `n-atlas` vs. gateway-specific model identifier.
  4. **Structured output (`response_format: json_schema` strict mode):** Unverified whether the target Awaari/N-ATLaS endpoint enforces constrained JSON decoding server-side, or only prompt-guided JSON. Because N-ATLaS is an 8B-parameter fine-tune, strict Pydantic validation + 1 bounded repair retry in Python is mandatory.
  5. **Nigerian Pidgin (`pcm`) LLM vs. TTS support:** Public N-ATLaS model notes highlight English, Yorùbá, Hausa, Igbo, and Nigerian-accented English, while Awarri Studio highlights Pidgin voice personas (`Efe`). Text extraction accuracy in `pcm`, `yo`, `ha`, and `en` has **not** been tested on Wámi location utterances yet.
  6. **Exact rate limits (RPM/TPM) & pricing:** Dependent on the specific developer account tier / hackathon grant; unverified from public docs.
  7. **Error payload schema:** Exact error JSON structure for `401`, `429`, `500`, `503` must be inspected from the live/sandbox documentation of the chosen gateway.

### 1.2 Existing Project Requirements
- Business logic must call an internal `LLMProvider` interface (`apps/api/app/integrations/llm/base.py`), never a vendor SDK directly (`AGENTS.md` §5; `WAMI-AI-003` §3.2).
- The LLM proposes structured extractions and `next_action` from a closed vocabulary; FastAPI validates via Pydantic and executes deterministic tools (`WAMI-AI-003` §7).
- Must work cleanly when native tool-calling is absent (`WAMI-AI-003` §3.3).

### 1.3 Recommended `LLMProvider` Abstraction Design (No Application Code Written)

```text
apps/api/app/integrations/llm/
├── base.py              # LLMProvider ABC + normalized exceptions & DTOs
├── registry.py          # Config-driven factory selecting provider from LLM_PROVIDER
├── providers/
│   ├── awaari.py        # Awaari / Awarri OpenAI-compatible httpx adapter (when verified)
│   ├── openai_compat.py # Optional fallback OpenAI-compatible / Gemini / OpenRouter adapter
│   └── fake.py          # Deterministic test stub for Pytest & CI (never enabled in prod)
└── validation.py        # Pydantic schema parser + 1-shot JSON repair retry
```

**Interface Contract (`LLMProvider`):**
- `async def generate_structured(messages: list[LLMMessage], schema: type[T], timeout_s: float = 30.0) -> LLMResponse[T]`
- `async def generate_text(messages: list[LLMMessage], timeout_s: float = 30.0) -> LLMTextResponse`
- **Normalized Exceptions:** `LLMAuthenticationError`, `LLMRateLimitError(retry_after_s)`, `LLMTimeoutError`, `LLMSchemaValidationError`, `LLMProviderUnavailableError`.
- **Resilience Rules:** Enforce bounded `httpx` timeouts (e.g., 30s), exponential backoff with jitter only on `429`/`503` (max 2 retries), record sanitized `ai_events` (`provider`, `model`, `latency_ms`, `token_usage`, `success`), and degrade gracefully to a deterministic template clarification or `needs_review` if the provider fails.

### 1.4 Decisions Requiring Project Owner Approval
1. Provide or verify the **official Awaari/Awarri developer portal docs, `BASE_URL`, `MODEL`, and API key** before implementing `awaari.py`.
2. Approve configuring an optional **fallback `LLMProvider`** (e.g., Gemini or OpenAI) behind the same `LLMProvider` interface in case Awaari rate limits, latency, or Pidgin/JSON-schema accuracy fall short during the hackathon.

---

## 2. Mapping & Geocoding Provider Evaluation

### 2.1 Existing Project Requirements
- Must support Nigerian geographic coverage (specifically **Ilorin / Kwara State**, e.g. Tanke, Oja Oba, GRA, Offa Garage, plus Lagos/Abuja), landmark/POI search, forward geocoding, reverse geocoding (for customer GPS), interactive map display, and lawful candidate/confirmed coordinate persistence (`PRD.md` §11.5; `Database schema.md` §4.8; `technical-architecture.md` §8).

### 2.2 Provider Comparison (Confirmed Facts)

| Criterion | **Mapbox** (Search Box + Geocoding v6) | **Google Maps Platform** (Places API New + Geocoding) | **OpenStreetMap** (Nominatim + MapLibre GL JS) |
|---|---|---|---|
| **Nigerian Geographic Coverage** | Built largely on OSM + commercial layers; decent in Lagos/Abuja/Ibadan, **sparser in secondary cities** like Ilorin outside main arterials | **Strongest commercial POI & informal landmark density in Nigeria** (mosques, filling stations, pharmacies, markets, schools in cities like Ilorin) | Community-mapped; strong major roads & university/campus areas (e.g., Unilorin/Tanke), **uneven POI/business coverage** |
| **Landmark Search** | Search Box API handles POIs better than raw Geocoding API, but POI recall in Kwara is weaker than Google | **Best-in-class** for Nigerian landmark queries (`"filling station Tanke Ilorin"`, `"Oja Oba"`), supports `regionCode=ng` + location bias | Weak fuzzy landmark search; struggles with spelling variants or informal descriptions like `"blue pharmacy"` |
| **Forward & Reverse Geocoding** | Forward & reverse supported (`country=ng`, `proximity`) | Forward & reverse supported (`region=ng`) | Forward & reverse supported (`countrycodes=ng`) |
| **Map Interaction** | Mapbox GL JS (proprietary token required) | Google Maps JS SDK | **MapLibre GL JS** (open-source, works with OSM/MapTiler/Stadia tiles) |
| **Pricing (USD)** | Free tier (~2,500 Search Box sessions/mo; temporary geocoding free tier). **Temporary:** ~$0.75–$1/1k. **Permanent (required to store DB coords):** **~$5.00/1k**; Search Box **~$11.50/1k sessions**. Card required | Monthly free usage caps (historically ~$200 credit equivalent / SKU free tiers); overage **~$5/1k** Geocoding, **$2.83–$32+/1k** Places depending on Field Masking. International USD billing card required | Public Nominatim: **$0**, **strict 1 req/sec**, **no autocomplete**, **no bulk**. Commercial OSM (LocationIQ/Geoapify/OpenCage) or self-hosted Nigeria PBF extract removes 1 req/sec cap |
| **API Availability & Persistence ToS (Critical)** | **Temporary Geocoding prohibits DB storage.** Must explicitly use **Permanent Geocoding** (`permanent=true`) to store `location_candidates` / `addresses` coordinates | **Prohibits caching/storing raw geocodes or place metadata in DB.** Allows caching **`place_id`** only; coordinates must be fetched dynamically or explicitly supplied by the user (e.g. customer GPS) | **Permits DB storage** with ODbL attribution (if self-hosted or commercial OSM tier allowing caching) |

### 2.3 Recommended Mapping Decision
1. **Architecture:** Build a `MapsProvider` Python ABC (`search_candidates`, `reverse_geocode`) in `apps/api/app/integrations/maps/base.py` and render maps on the frontend with **MapLibre GL JS** (or a `<LocationMap />` component) so tile/map UI never locks us to one geocoder.
2. **Primary MVP Provider Recommendation:**
   - **Option A (Recommended for Nigerian landmark accuracy): Google Maps Places API (New) with strict Field Masks** (requesting only `id`, `displayName`, `formattedAddress`, `location`), storing `provider = 'google'`, `provider_place_id = place.id` long-term, keeping `location_candidates` ephemeral/session-scoped, and prioritizing **customer-shared GPS** (`source_type = 'customer_gps'`) for final rooftop coordinates.
   - **Option B (Recommended if permanent DB coordinate persistence from geocoding is preferred over `place_id` re-fetch): Mapbox Permanent Geocoding + Search Box** (`permanent=true` only when storing confirmed/candidate coordinates, mindful of weaker secondary-city POI recall in Ilorin).
   - **Development Fallback:** Include an **OSM/Nominatim adapter** (rate-limited at ≤1 req/sec with proper `User-Agent`) for zero-cost local dev/tests when paid keys are absent.

### 2.4 Decisions Requiring Project Owner Approval
- Choose **Option A (Google Maps Places New + Geocoding)** vs. **Option B (Mapbox Permanent Geocoding + Search Box)** as the primary MVP provider, and confirm billing/API key availability for Kwara/Nigeria testing.

---

## 3. Voice, Speech & Telephony Evaluation

### 3.1 Existing Requirements vs. MVP Reality
- **Requirement:** `PRD.md` (§3.2, §17) and `Wami.pdf` (§5, §12–13) feature real AI outbound calling in the customer's Nigerian language. Meanwhile, `AGENTS.md` §4, §5 and `vertical-slice-implementation-plan.md` §6 forbid claiming voice/language works without live tests and mandate that **core verification work via web/text if calls fail or a provider isn't ready**.
- **Voicebip Fact Check:** `Wami.pdf` references `"Voicebip"`. No official public telephony API named `Voicebip` was verified; it is most likely a typo for **Infobip** (or confusion with another provider).

### 3.2 Telephony Comparison for Nigeria (Confirmed Capabilities)

| Criterion | **Africa's Talking (Voice API)** | **Infobip (Calls API)** | **Twilio** |
|---|---|---|---|
| **Nigeria Outbound Support** | Built for African telecoms (MTN/Glo/Airtel/9mobile termination) | Global carrier with direct Nigerian routing | Global, but Nigerian local caller-ID provisioning & regulatory checks can be slow/expensive |
| **Billing** | Prepaid NGN/USD wallet; localized Naira pricing | Pay-as-you-go / enterprise USD tiers | USD credit card |
| **Call Control Model** | Webhook returns XML actions (`<Say>`, `<Play>`, `<GetDigits>`, `<Record>`) | Event webhooks + REST Calls API / CML webhooks | TwiML webhooks + Media Streams (WebSockets) |
| **Live AI Conversational Suitability** | Good for structured IVR / `<Record>` turn-based or `<Play>` pre-synthesized Awarri TTS audio | Strong for programmatic call control & custom voice bots | Best WebSocket media streaming, higher Nigeria per-min cost |

### 3.3 Required Telephony & Speech Capabilities
1. Outbound call API accepting E.164 Nigerian numbers (`+234...`) and `Idempotency-Key`.
2. Cryptographically signed/authenticated status & turn webhooks (`initiated`, `ringing`, `answered`, `completed`, `busy`, `no_answer`, `failed`).
3. Turn-by-turn audio capture + playback (`<Play>` synthesized audio URL from STT/TTS adapter, or real-time media stream).
4. **Separate STT (`SpeechToTextProvider`) and TTS (`TextToSpeechProvider`) adapters** (e.g., evaluating **Awarri Studio** for `yo`, `ha`, `pcm`, `en` alongside OpenAI/Whisper/etc. once credentials are tested).

### 3.4 Interruption, Failure & Confirmation Continuity Rules
- **Interruption / Failure Handling:** If a call is `busy`, `no_answer`, `failed`, or drops before confirmation, FastAPI records `voice_calls.call_status = 'failed' | 'incomplete'`, keeps the `verification_session` active (`collecting_information` or `needs_review`), preserves all landmarks already captured, and automatically provides/surfaces the scoped `/verify/{token}` web link so the customer finishes via mobile web without restarting.
- **Connection to Customer Confirmation:** Voice calls feed utterances into the **exact same Conversation Orchestrator** as web chat. When candidates are ready, the AI either sends the `/verify/{token}` map link for visual pin confirmation (recommended primary path) or requests explicit DTMF/readback confirmation (`Press 1` to confirm candidate). `call_status = completed` **never** sets `verification_status = confirmed`.

### 3.5 Decisions Requiring Project Owner Approval
1. Confirm **deferring live telephony (`T-019..T-022`) to Phase 6 (Milestone 2)**—immediately after the shared web/text + map verification vertical slice passes E2E—without replacing voice in the MVP architecture.
2. Select primary telephony evaluation candidate (**Africa's Talking** recommended for rapid Nigerian hackathon provisioning vs. **Infobip**) and confirm access to a Nigerian voice-enabled number/sandbox.
