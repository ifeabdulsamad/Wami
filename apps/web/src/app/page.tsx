import Link from "next/link";

const HOW_CARDS = [
  {
    num: "1",
    title: "Create the delivery",
    body: "Add the customer’s name and phone number. No perfect street address needed.",
    bg: "bg-[#F2D58A]",
  },
  {
    num: "2",
    title: "Customer explains",
    body: "By call or web link, in their own language, using landmarks they know.",
    bg: "bg-white",
  },
  {
    num: "3",
    title: "Wámi asks what’s missing",
    body: "Short follow-up questions and a shared GPS pin when one is needed.",
    bg: "bg-[#DCE9DF]",
  },
  {
    num: "4",
    title: "Customer confirms",
    body: "The rider receives the confirmed pin, landmarks and instructions.",
    bg: "bg-[#EBC2AF]",
  },
] as const;

const WHY_CARDS = [
  {
    title: "Natural for customers",
    body: "People describe where they are the way they would to a neighbour. No forms, no formal addresses.",
    bg: "bg-[#168568] text-white",
    bodyColor: "text-white",
  },
  {
    title: "Honest about certainty",
    body: "Nothing is marked verified until the customer confirms it. AI guesses are always labelled as guesses.",
    bg: "bg-[#D9A441] text-[#123C32]",
    bodyColor: "text-[#123C32]",
  },
  {
    title: "Clear for riders",
    body: "Pin, landmarks and plain instructions in one place, so fewer repeat calls to the customer.",
    bg: "bg-[#EBC2AF] text-[#123C32]",
    bodyColor: "text-[#123C32]",
  },
] as const;

function KenteStripe({ id }: { id: string }) {
  return (
    <svg aria-hidden="true" width="100%" height="16" className="block">
      <defs>
        <pattern id={id} width="96" height="16" patternUnits="userSpaceOnUse">
          <rect width="24" height="16" fill="#D9A441" />
          <rect x="24" width="24" height="16" fill="#123C32" />
          <rect x="48" width="24" height="16" fill="#C87553" />
          <rect x="72" width="24" height="16" fill="#168568" />
        </pattern>
      </defs>
      <rect width="100%" height="16" fill={`url(#${id})`} />
    </svg>
  );
}

export default function HomePage() {
  return (
    <div id="top" className="min-h-screen bg-[#FAF8F2] font-body leading-normal text-[#202824]">
      {/* Header */}
      <header className="mx-auto flex h-[76px] max-w-[1200px] items-center justify-between px-5 md:px-8">
        <Link
          href="/"
          className="flex items-center gap-2.5 text-[20px] font-extrabold text-[#123C32] no-underline"
        >
          <svg width="34" height="34" viewBox="0 0 32 32" aria-hidden="true">
            <rect width="32" height="32" rx="9" fill="#123C32" />
            <path
              d="M16 7a6.5 6.5 0 0 0-6.5 6.5C9.5 18.5 16 25 16 25s6.5-6.5 6.5-11.5A6.5 6.5 0 0 0 16 7z"
              fill="#FAF8F2"
            />
            <circle cx="16" cy="13.5" r="2.4" fill="#D9A441" />
          </svg>
          <span>Wámi AI</span>
        </Link>

        <nav aria-label="Main" className="hidden items-center gap-7 md:flex">
          <a
            href="#how"
            className="px-1 py-3 text-[15px] font-semibold text-[#123C32] no-underline hover:text-[#168568]"
          >
            How it works
          </a>
          <a
            href="#why"
            className="px-1 py-3 text-[15px] font-semibold text-[#123C32] no-underline hover:text-[#168568]"
          >
            Why Wámi
          </a>
          <a
            href="#languages"
            className="px-1 py-3 text-[15px] font-semibold text-[#123C32] no-underline hover:text-[#168568]"
          >
            Languages
          </a>
          <Link
            href="/sign-in"
            className="px-1 py-3 text-[15px] font-semibold text-[#123C32] no-underline hover:text-[#168568]"
          >
            Sign in
          </Link>
        </nav>

        <div className="flex items-center gap-3">
          <Link
            href="/sign-in"
            className="inline-flex min-h-[44px] items-center justify-center rounded-[10px] border border-[#123C32] bg-white px-4 text-[15px] font-bold text-[#123C32] no-underline shadow-[4px_4px_0_#D9A441] md:hidden"
          >
            Sign in
          </Link>
          <span
            aria-label="Language: English"
            className="inline-flex min-h-[44px] items-center justify-center rounded-[10px] border border-[#123C32] bg-white px-4 text-[15px] font-bold text-[#123C32] shadow-[4px_4px_0_#D9A441]"
          >
            English ▾
          </span>
        </div>
      </header>

      <KenteStripe id="kt" />

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-[#123C32]">
        <svg
          aria-hidden="true"
          className="absolute right-0 top-0 h-full w-[58%]"
        >
          <defs>
            <pattern id="ad" width="72" height="72" patternUnits="userSpaceOnUse">
              <path d="M36 4 68 36 36 68 4 36Z" fill="none" stroke="#2A7A64" strokeWidth="3" />
              <path d="M36 18 54 36 36 54 18 36Z" fill="#D9A441" />
              <path d="M36 28 44 36 36 44 28 36Z" fill="#123C32" />
              <circle cx="4" cy="4" r="4" fill="#C87553" />
              <circle cx="68" cy="4" r="4" fill="#C87553" />
              <circle cx="4" cy="68" r="4" fill="#C87553" />
              <circle cx="68" cy="68" r="4" fill="#C87553" />
            </pattern>
          </defs>
          <rect width="100%" height="100%" fill="url(#ad)" />
        </svg>

        <div
          aria-hidden="true"
          className="absolute inset-0"
          style={{ background: "linear-gradient(90deg,#123C32 36%,rgba(18,60,50,0) 72%)" }}
        />

        <div className="relative mx-auto grid max-w-[1200px] grid-cols-1 items-center gap-8 px-5 pb-[88px] pt-16 md:grid-cols-[1.05fr_1fr] md:gap-14 md:px-8">
          {/* Left Copy */}
          <div>
            <span className="mb-5 inline-flex items-center rounded-full bg-[#D9A441] px-3.5 py-1.5 text-[14px] font-bold text-[#123C32]">
              Built for Nigerian deliveries
            </span>

            <h1
              className="m-0 mb-6 text-[34px] font-black leading-[1.02] tracking-[-0.03em] text-[#FAF8F2] md:text-[68px]"
              style={{ fontFamily: "'Archivo', 'Manrope', sans-serif" }}
            >
              Every location has a way.{" "}
              <span className="inline-block -rotate-[1.5deg] rounded-[14px] bg-[#D9A441] px-3.5 text-[#123C32]">
                Wámi finds it.
              </span>
            </h1>

            <p className="m-0 mb-8 max-w-[520px] text-[19px] text-[#DCE9DF]">
              Wámi AI helps delivery businesses understand difficult addresses through natural
              language, local landmarks and intelligent location verification.
            </p>

            <div className="flex flex-wrap gap-3">
              <Link
                href="/register"
                className="inline-flex min-h-[56px] items-center justify-center rounded-[10px] border border-[#0b241d] bg-[#D9A441] px-6 text-[16px] font-bold text-[#123C32] no-underline shadow-[4px_4px_0_#0b241d]"
              >
                Get Started
              </Link>
              <a
                href="#how"
                className="inline-flex min-h-[56px] items-center justify-center rounded-[10px] border border-[#123C32] bg-white px-6 text-[16px] font-bold text-[#123C32] no-underline shadow-[4px_4px_0_#D9A441]"
              >
                See How It Works
              </a>
            </div>

            <p id="languages" className="m-0 mt-7 text-[14px] text-[#DCE9DF]">
              Designed for English, Yorùbá, Nigerian Pidgin and Hausa. Each language is tested
              before we call it supported.
            </p>
          </div>

          {/* Right Call Concept Preview Card */}
          <div
            role="group"
            aria-label="Concept preview of a Wámi call"
            className="mx-auto w-full max-w-[400px]"
          >
            <div className="overflow-hidden rounded-[38px] border-[5px] border-[#0b241d] bg-[#FAF8F2] shadow-[10px_10px_0_#D9A441]">
              <div className="flex items-center gap-3 bg-[#168568] px-5 py-[18px] text-white">
                <svg width="40" height="40" viewBox="0 0 32 32" aria-hidden="true">
                  <rect width="32" height="32" rx="9" fill="#FAF8F2" />
                  <path
                    d="M16 7a6.5 6.5 0 0 0-6.5 6.5C9.5 18.5 16 25 16 25s6.5-6.5 6.5-11.5A6.5 6.5 0 0 0 16 7z"
                    fill="#123C32"
                  />
                  <circle cx="16" cy="13.5" r="2.4" fill="#D9A441" />
                </svg>
                <div className="flex-1">
                  <div className="text-[12px] font-bold tracking-[0.06em]">
                    INCOMING CALL · WAMI-001
                  </div>
                  <div
                    className="text-[22px] font-black leading-[1.1]"
                    style={{ fontFamily: "'Archivo', 'Manrope', sans-serif" }}
                  >
                    Wámi AI
                  </div>
                </div>
                <svg width="44" height="28" viewBox="0 0 44 28" aria-hidden="true">
                  <rect x="2" y="9" width="4" height="10" rx="2" fill="#D9A441" />
                  <rect x="10" y="4" width="4" height="20" rx="2" fill="#D9A441" />
                  <rect x="18" y="8" width="4" height="12" rx="2" fill="#D9A441" />
                  <rect x="26" y="1" width="4" height="26" rx="2" fill="#D9A441" />
                  <rect x="34" y="6" width="4" height="16" rx="2" fill="#D9A441" />
                </svg>
              </div>

              <div className="grid gap-2.5 p-4">
                <div className="max-w-[86%] justify-self-start rounded-[16px_16px_16px_4px] bg-[#DCE9DF] px-3.5 py-2.5 text-[14px] text-[#123C32]">
                  Good afternoon! I’m Wámi. I’m helping your rider find you. Where are you?
                </div>
                <div className="max-w-[86%] justify-self-end rounded-[16px_16px_4px_16px] border-2 border-[#123C32] bg-white px-3.5 py-2.5 text-[14px] text-[#202824]">
                  I dey Tanke, near the big filling station, opposite pharmacy.
                </div>
                <div className="max-w-[86%] justify-self-start rounded-[16px_16px_16px_4px] bg-[#DCE9DF] px-3.5 py-2.5 text-[14px] text-[#123C32]">
                  Plenty filling stations dey Tanke. Wetin be the name of the one wey dey near you?
                </div>

                <div>
                  <p className="m-0 mb-1 mt-1 text-[12px] font-bold uppercase tracking-[0.04em] text-[#55645D]">
                    Wámi understood
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    <span className="inline-flex items-center rounded-full bg-[#DCE9DF] px-2.5 py-1 text-[12px] font-bold text-[#0E5A45]">
                      Area: Tanke
                    </span>
                    <span className="inline-flex items-center rounded-full bg-[#EEE8DA] px-2.5 py-1 text-[12px] font-bold text-[#4a463a]">
                      Landmark: filling station
                    </span>
                    <span className="inline-flex items-center rounded-full bg-[#EEE8DA] px-2.5 py-1 text-[12px] font-bold text-[#4a463a]">
                      Landmark: pharmacy
                    </span>
                  </div>
                </div>

                <svg
                  viewBox="0 0 360 130"
                  width="100%"
                  role="img"
                  aria-label="Map with two possible locations, A and B, not yet verified"
                  className="block rounded-[12px] border-2 border-[#123C32]"
                >
                  <rect width="360" height="130" fill="#EEE8DA" />
                  <rect x="250" y="70" width="90" height="50" rx="8" fill="#DCE9DF" />
                  <path d="M0 95 360 62" stroke="#fff" strokeWidth="10" fill="none" />
                  <path d="M120 0 152 130" stroke="#fff" strokeWidth="10" fill="none" />
                  <path d="M250 0 232 130" stroke="#fff" strokeWidth="7" fill="none" />
                  <path d="M0 28 360 18" stroke="#fff" strokeWidth="6" fill="none" />
                  <g transform="translate(150 66)">
                    <path
                      d="M0-14a10 10 0 0 1 10 10c0 8-10 17-10 17S-10 4-10-4a10 10 0 0 1 10-10z"
                      fill="#C87553"
                      stroke="#123C32"
                      strokeWidth="2"
                    />
                    <text
                      x="0"
                      y="0"
                      textAnchor="middle"
                      fontSize="11"
                      fontWeight="800"
                      fill="#fff"
                      fontFamily="Manrope,sans-serif"
                    >
                      A
                    </text>
                  </g>
                  <g transform="translate(262 52)">
                    <path
                      d="M0-14a10 10 0 0 1 10 10c0 8-10 17-10 17S-10 4-10-4a10 10 0 0 1 10-10z"
                      fill="#C87553"
                      stroke="#123C32"
                      strokeWidth="2"
                    />
                    <text
                      x="0"
                      y="0"
                      textAnchor="middle"
                      fontSize="11"
                      fontWeight="800"
                      fill="#fff"
                      fontFamily="Manrope,sans-serif"
                    >
                      B
                    </text>
                  </g>
                </svg>

                <span className="inline-flex items-center justify-self-start rounded-full bg-[#F8EBCB] px-2.5 py-1 text-[12px] font-bold text-[#6B4A00]">
                  ◆ 2 possible places · not verified
                </span>

                <div className="flex min-h-[46px] items-center justify-center rounded-[10px] border-2 border-dashed border-[#123C32] text-[14px] font-bold text-[#55645D]">
                  ○ Waiting for customer to confirm
                </div>
              </div>
            </div>
            <p className="m-0 mt-5 text-center text-[12px] text-[#DCE9DF]">
              Concept preview of the call experience
            </p>
          </div>
        </div>
      </section>

      <KenteStripe id="kt2" />

      {/* How It Works */}
      <section id="how" className="bg-[#EEE8DA] py-20">
        <div className="mx-auto max-w-[1200px] px-5 md:px-8">
          <h2
            className="m-0 mb-2 text-[36px] font-black tracking-[-0.01em] text-[#123C32] md:text-[48px]"
            style={{ fontFamily: "'Archivo', 'Manrope', sans-serif" }}
          >
            How it works
          </h2>
          <p className="m-0 mb-10 text-[17px] text-[#55645D]">
            From a vague description to a destination the rider can trust.
          </p>

          <div className="grid grid-cols-2 gap-5 md:grid-cols-4">
            {HOW_CARDS.map((card) => (
              <div
                key={card.num}
                className={`rounded-[16px] border-[2.5px] border-[#123C32] p-6 shadow-[6px_6px_0_#123C32] ${card.bg}`}
              >
                <span
                  className="inline-flex items-center rounded-full bg-[#123C32] px-3.5 py-1.5 text-[16px] font-black text-white"
                  style={{ fontFamily: "'Archivo', sans-serif" }}
                >
                  {card.num}
                </span>
                <h3
                  className="m-0 mb-1.5 mt-3.5 text-[18px] font-black tracking-[-0.02em] text-[#123C32]"
                  style={{ fontFamily: "'Archivo', 'Manrope', sans-serif" }}
                >
                  {card.title}
                </h3>
                <p className="m-0 text-[15px] text-[#3b4a43]">{card.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Why delivery teams use Wámi */}
      <section id="why" className="py-20">
        <div className="mx-auto max-w-[1200px] px-5 md:px-8">
          <h2
            className="m-0 mb-10 text-[36px] font-black tracking-[-0.01em] text-[#123C32] md:text-[48px]"
            style={{ fontFamily: "'Archivo', 'Manrope', sans-serif" }}
          >
            Why delivery teams use Wámi
          </h2>

          <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
            {WHY_CARDS.map((card) => (
              <div
                key={card.title}
                className={`rounded-[16px] border-[2.5px] border-[#123C32] p-6 shadow-[6px_6px_0_#123C32] ${card.bg}`}
              >
                <h3
                  className="m-0 mb-2 text-[19px] font-black tracking-[-0.02em]"
                  style={{ fontFamily: "'Archivo', 'Manrope', sans-serif" }}
                >
                  {card.title}
                </h3>
                <p className={`m-0 ${card.bodyColor}`}>{card.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Stop chasing addresses CTA */}
      <section id="signin" className="pb-20">
        <div className="mx-auto max-w-[1200px] px-5 md:px-8">
          <div className="rounded-[20px] border-[3px] border-[#123C32] bg-[#D9A441] px-6 py-12 text-center shadow-[8px_8px_0_#123C32] md:px-10 md:py-14">
            <h2
              className="m-0 mb-3 text-[36px] font-black tracking-[-0.02em] text-[#123C32] md:text-[48px]"
              style={{ fontFamily: "'Archivo', 'Manrope', sans-serif" }}
            >
              Stop chasing addresses.
            </h2>
            <p className="mx-auto mb-7 max-w-[480px] text-[18px] font-semibold text-[#123C32]">
              Create your first delivery and let Wámi do the asking.
            </p>
            <Link
              href="/register"
              className="inline-flex min-h-[56px] items-center justify-center rounded-[10px] border border-[#123C32] bg-[#168568] px-6 text-[16px] font-bold text-white no-underline shadow-[4px_4px_0_#123C32]"
            >
              Get Started
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-[#E3DCCB] pb-10 pt-8">
        <svg aria-hidden="true" width="100%" height="14" className="mb-6 block">
          <defs>
            <pattern id="ft" width="28" height="14" patternUnits="userSpaceOnUse">
              <path
                d="M14 1 26 7 14 13 2 7Z"
                fill="none"
                stroke="#D9A441"
                strokeWidth="1.5"
              />
            </pattern>
          </defs>
          <rect width="100%" height="14" fill="url(#ft)" />
        </svg>
        <div className="mx-auto flex max-w-[1200px] flex-wrap justify-between gap-3 px-5 text-[14px] text-[#55645D] md:px-8">
          <strong className="text-[#123C32]">Wámi AI</strong>
          <span>Every location has a way. Wámi finds it.</span>
          <span>© 2026 Wámi AI</span>
        </div>
      </footer>
    </div>
  );
}
