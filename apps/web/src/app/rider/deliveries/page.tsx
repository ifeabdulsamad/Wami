import { RiderDeliveries } from "@/components/RiderDeliveries";
import { RiderGuard } from "@/components/RiderGuard";

export default function RiderDeliveriesPage() {
  return (
    <RiderGuard>
      <RiderDeliveries />
    </RiderGuard>
  );
}
