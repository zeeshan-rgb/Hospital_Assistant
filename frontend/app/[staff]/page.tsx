import { notFound, redirect } from "next/navigation";
import { Billing } from "@/components/staff/Billing";
import { Family } from "@/components/staff/Family";
import { FrontDesk } from "@/components/staff/FrontDesk";
import { Intake } from "@/components/staff/Intake";
import { Laboratory } from "@/components/staff/Laboratory";
import { Pharmacy } from "@/components/staff/Pharmacy";

const HOME: Record<string, () => React.ReactNode> = {
  receptionist: FrontDesk, nurse: Intake, lab_technician: Laboratory, pharmacist: Pharmacy, billing_officer: Billing, caregiver: Family,
};

export default async function StaffHome({ params }: { params: Promise<{ staff: string }> }) {
  const { staff } = await params;
  if (staff === "operations_manager") redirect("/admin");
  const Home = HOME[staff];
  if (!Home) notFound();
  return <Home />;
}
