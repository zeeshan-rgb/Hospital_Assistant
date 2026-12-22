import { Shell } from "@/components/Shell";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <Shell role="doctor" links={[["/doctor", "Appointments"], ["/doctor/patients", "Patients"], ["/doctor/schedule", "Schedule & profile"]]}>{children}</Shell>;
}
