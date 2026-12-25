import { Activity, Bot, Building2, CalendarDays, ClipboardList, FlaskConical, History, FileText, LayoutDashboard, ScrollText, ShieldCheck, Stethoscope, Users, type LucideIcon } from "lucide-react";
import type { Role } from "@/lib/types";

export type NavItem = { href: string; label: string; icon: LucideIcon };

export const NAV: Record<Role, NavItem[]> = {
  patient: [
    { href: "/patient", label: "Home", icon: LayoutDashboard },
    { href: "/patient/assistant", label: "Care Concierge", icon: Bot },
    { href: "/patient/appointments", label: "Appointments", icon: CalendarDays },
    { href: "/patient/prepare", label: "Visit preparation", icon: ClipboardList },
    { href: "/patient/records", label: "Document Lab", icon: FileText },
    { href: "/patient/care", label: "Tests and care", icon: FlaskConical },
    { href: "/patient/timeline", label: "Health timeline", icon: History },
    { href: "/patient/profile", label: "Profile & privacy", icon: ShieldCheck },
  ],
  doctor: [
    { href: "/doctor", label: "Appointments", icon: CalendarDays },
    { href: "/doctor/patients", label: "Patients", icon: Users },
    { href: "/doctor/schedule", label: "Schedule & profile", icon: Stethoscope },
  ],
  receptionist: [
    { href: "/receptionist", label: "Today", icon: CalendarDays },
    { href: "/receptionist/register", label: "Register and walk-in", icon: Users },
    { href: "/receptionist/board", label: "Waiting room", icon: ClipboardList },
  ],
  nurse: [
    { href: "/nurse", label: "Intake", icon: ClipboardList },
    { href: "/nurse/ward", label: "Wards", icon: Building2 },
    { href: "/nurse/board", label: "Waiting room", icon: Users },
  ],
  lab_technician: [{ href: "/lab_technician", label: "Laboratory", icon: FlaskConical }],
  pharmacist: [{ href: "/pharmacist", label: "Pharmacy", icon: ClipboardList }],
  billing_officer: [{ href: "/billing_officer", label: "Billing", icon: FileText }],
  caregiver: [{ href: "/caregiver", label: "Family care", icon: Users }],
  operations_manager: [
    { href: "/admin", label: "Intelligence Center", icon: Activity },
    { href: "/admin/careflow", label: "CareFlow Lab", icon: FlaskConical },
    { href: "/admin/twin", label: "Digital twin", icon: Building2 },
  ],
  admin: [
    { href: "/admin", label: "Intelligence Center", icon: Activity },
    { href: "/admin/careflow", label: "CareFlow Lab", icon: FlaskConical },
    { href: "/admin/twin", label: "Digital twin", icon: Building2 },
    { href: "/admin/governance", label: "AI governance", icon: ShieldCheck },
    { href: "/admin/users", label: "Users", icon: Users },
    { href: "/admin/departments", label: "Departments", icon: Building2 },
    { href: "/admin/audit", label: "Audit log", icon: ScrollText },
  ],
};
