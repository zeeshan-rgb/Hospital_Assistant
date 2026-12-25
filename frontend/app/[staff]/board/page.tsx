import { notFound } from "next/navigation";
import { Board } from "@/components/staff/Board";

export default async function Page({ params }: { params: Promise<{ staff: string }> }) {
  if (!["receptionist", "nurse"].includes((await params).staff)) notFound();
  return <Board />;
}
