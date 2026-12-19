import { VerifyFlow } from "@/components/VerifyFlow";

export default async function VerifyPage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = await params;

  return (
    <main className="mx-auto min-h-screen w-full max-w-2xl px-4 pb-16 pt-8 sm:px-6">
      <div
        aria-hidden
        className="h-2 w-full bg-[repeating-linear-gradient(90deg,#123C32_0px,#123C32_18px,#D9A441_18px,#D9A441_36px,#C87553_36px,#C87553_54px,#FAF8F2_54px,#FAF8F2_72px)]"
      />
      <div className="pt-8">
        <VerifyFlow token={token} />
      </div>
    </main>
  );
}
