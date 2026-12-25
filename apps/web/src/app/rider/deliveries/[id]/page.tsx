import { RiderDeliveryDetail } from "@/components/RiderDeliveryDetail";
import { RiderGuard } from "@/components/RiderGuard";

export default async function RiderDeliveryPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  return (
    <RiderGuard>
      <RiderDeliveryDetail deliveryId={id} />
    </RiderGuard>
  );
}
