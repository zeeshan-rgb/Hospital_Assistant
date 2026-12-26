import { notFound } from "next/navigation";
import { Registers } from "@/components/staff/Registers";

export default async function Page({ params }: { params: Promise<{ staff: string }> }) {
  if (["caregiver", "operations_manager"].includes((await params).staff)) notFound();
  return <Registers />;
}
