import { notFound } from "next/navigation";
import { Shell } from "@/components/Shell";
import { STAFF_ROLES, StaffRole } from "@/lib/types";

/** One portal per staff role, at /receptionist, /nurse and so on. */
export default async function Layout({ children, params }: { children: React.ReactNode; params: Promise<{ staff: string }> }) {
  const { staff } = await params;
  if (!(STAFF_ROLES as readonly string[]).includes(staff)) notFound();
  return <Shell role={staff as StaffRole}>{children}</Shell>;
}
