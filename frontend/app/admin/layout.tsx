import { Shell } from "@/components/Shell";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <Shell role="admin" links={[["/admin", "Overview"], ["/admin/users", "Users"], ["/admin/departments", "Departments"], ["/admin/audit", "Audit log"]]}>{children}</Shell>;
}
