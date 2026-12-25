import { notFound } from "next/navigation";
import { Register } from "@/components/staff/Register";

export default async function Page({ params }: { params: Promise<{ staff: string }> }) {
  if ((await params).staff !== "receptionist") notFound();
  return <Register />;
}
