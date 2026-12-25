import { DeliveryDetail } from "@/components/DeliveryDetail";
import { VendorGuard } from "@/components/VendorGuard";

export default async function DeliveryPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  return (
    <VendorGuard>
      <DeliveryDetail deliveryId={id} />
    </VendorGuard>
  );
}
