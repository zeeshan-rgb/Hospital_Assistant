import { Shell } from "@/components/Shell";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <Shell role="patient" links={[["/patient", "Dashboard"], ["/patient/assistant", "Assistant"], ["/patient/appointments", "Appointments"], ["/patient/records", "Medical reports"], ["/patient/profile", "Profile & privacy"]]}>{children}</Shell>;
}
