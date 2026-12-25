import { VerifyFlow } from "@/components/VerifyFlow";

export default async function VerifyPage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = await params;
  return <VerifyFlow token={token} />;
}
