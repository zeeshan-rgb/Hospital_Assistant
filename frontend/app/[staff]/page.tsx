import { redirect } from "next/navigation";
import { FrontDesk } from "@/components/staff/FrontDesk";
import { Intake } from "@/components/staff/Intake";
import { Page } from "@/components/ui";

// What each role will get, and does not have yet. Remove a line when its screens exist.
const COMING: Record<string, [string, string]> = {
  lab_technician: ["Laboratory", "Test orders, samples, results and verification."],
  pharmacist: ["Pharmacy", "Stock, expiry and dispensing against a doctor's prescription."],
  billing_officer: ["Billing", "Itemized bills and insurance paperwork."],
  caregiver: ["Family care", "Appointments and documents that a patient has chosen to share with you."],
};

export default async function StaffHome({ params }: { params: Promise<{ staff: string }> }) {
  const { staff } = await params;
  if (staff === "operations_manager") redirect("/admin");
  if (staff === "receptionist") return <FrontDesk />;
  if (staff === "nurse") return <Intake />;
  const [title, work] = COMING[staff] ?? ["Home", ""];
  return (
    <Page title={title}>
      <section className="card space-y-2">
        <h2>Not built yet</h2>
        <p>{work}</p>
        <p className="muted">Your account is ready, but these screens have not been built. You cannot open patient information from here.</p>
      </section>
    </Page>
  );
}
