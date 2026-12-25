import { notFound } from "next/navigation";
import { Wards } from "@/components/staff/Wards";

export default async function Page({ params }: { params: Promise<{ staff: string }> }) {
  if ((await params).staff !== "nurse") notFound();
  return <Wards />;
}
