import { RiderDeliveryDetail } from "@/components/RiderDeliveryDetail";
import { RiderGuard } from "@/components/RiderGuard";

export default async function RiderDeliveryPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  return (
    <main className="mx-auto min-h-screen w-full max-w-md px-4 pb-16 pt-8 sm:px-6">
      <div
        aria-hidden
        className="h-2 w-full bg-[repeating-linear-gradient(90deg,#123C32_0px,#123C32_18px,#D9A441_18px,#D9A441_36px,#C87553_36px,#C87553_54px,#FAF8F2_54px,#FAF8F2_72px)]"
      />
      <div className="pt-6">
        <RiderGuard>
          <RiderDeliveryDetail deliveryId={id} />
        </RiderGuard>
      </div>
    </main>
  );
}
