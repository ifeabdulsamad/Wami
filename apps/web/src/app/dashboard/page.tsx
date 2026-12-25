import { VendorGuard } from "@/components/VendorGuard";
import { VendorDashboard } from "@/components/vendor/VendorDashboard";

export default function DashboardPage() {
  return (
    <VendorGuard>
      <VendorDashboard />
    </VendorGuard>
  );
}
