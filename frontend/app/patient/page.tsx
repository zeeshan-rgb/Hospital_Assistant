"use client";
import { useT } from "@/lib/i18n";
import { Bot, CalendarPlus, ClipboardList, Upload } from "lucide-react";
import Link from "next/link";
import { TimelineList } from "@/components/patient/TimelineList";
import { Badge, Empty, Load } from "@/components/ui";
import { useApi, when } from "@/lib/api";
import type { Appointment, CareMember, Consultation, MedicalRecord, TimelineEvent } from "@/lib/types";

type Reminder = { id: number; time: string; medication: string; dosage: string; instructions: string };

const ACTIONS = [
  { href: "/patient/appointments", label: "Book appointment", icon: CalendarPlus },
  { href: "/patient/records", label: "Upload report", icon: Upload },
  { href: "/patient/assistant", label: "Ask a health question", icon: Bot },
  { href: "/patient/prepare", label: "Prepare for a visit", icon: ClipboardList },
];

function greeting() {
  const hour = Number(new Date().toLocaleString("en-GB", { hour: "2-digit", hourCycle: "h23", timeZone: "Asia/Kolkata" }));
  return hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
}

export default function PatientHome() {
  const t = useT();
  const profile = useApi<{ full_name: string }>("/profile");
  const appointments = useApi<Appointment[]>("/appointments");
  const reminders = useApi<Reminder[]>("/reminders");
  const consultations = useApi<Consultation[]>("/consultations");
  const records = useApi<MedicalRecord[]>("/records");
  const team = useApi<CareMember[]>("/care-team");
  const timeline = useApi<TimelineEvent[]>("/timeline");
  return (
    <div className="space-y-5">
      <h1>{profile.data ? `${t(greeting())}, ${profile.data.full_name}` : t(greeting())}</h1>

      <div className="grid gap-4 lg:grid-cols-3">
        <section className="rounded-2xl bg-navy p-5 text-on-navy shadow-card lg:col-span-2" aria-labelledby="next-title">
          <h2 id="next-title" className="text-sm font-medium">{t("Next appointment")}</h2>
          <Load {...appointments}>{(all) => {
            const upcoming = all.filter((a) => a.status === "booked" && new Date(a.starts_at) > new Date()).reverse();
            const next = upcoming[0];
            if (!next) return <p className="mt-2">{t("Nothing booked.")} <Link className="font-semibold text-white underline" href="/patient/appointments">{t("Choose a time")}</Link></p>;
            return (
              <div className="mt-2 flex flex-wrap items-end justify-between gap-3">
                <div>
                  <p className="text-2xl font-semibold text-white">{when(next.starts_at)}</p>
                  <p>{next.doctor}{next.reason && ` · ${next.reason}`}</p>
                  {upcoming.length > 1 && <p className="text-sm">{t("{n} more booked", { n: upcoming.length - 1 })}</p>}
                </div>
                <div className="flex gap-2">
                  <Link className="btn" href="/patient/prepare">{t("Prepare")}</Link>
                  <Link className="btn-light" href="/patient/appointments">{t("Manage")}</Link>
                </div>
              </div>
            );
          }}</Load>
        </section>
        <nav aria-label="Quick actions" className="grid grid-cols-2 gap-2">
          {ACTIONS.map(({ href, label, icon: Icon }) => (
            <Link key={href} href={href} className="card flex flex-col gap-2 !p-3 text-sm font-medium transition-colors hover:border-accent">
              <Icon className="size-5 text-accent" aria-hidden />{t(label)}
            </Link>
          ))}
        </nav>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <section className="card">
          <h2 className="mb-2">{t("Today's medicines")}</h2>
          <Load {...reminders}>{(items) => items.length === 0 ? <Empty>No reminders. They appear when a doctor prescribes.</Empty>
            : <ul className="space-y-2 text-sm">{items.map((r) => <li key={r.id}><b>{r.time.slice(0, 5)}</b> {r.medication} · {r.dosage}<span className="muted block">{r.instructions}</span></li>)}</ul>}</Load>
        </section>
        <section className="card">
          <h2 className="mb-2">{t("Care team")}</h2>
          <Load {...team}>{(members) => members.length === 0 ? <Empty>Doctors you book appear here.</Empty> : (
            <ul className="space-y-3 text-sm">{members.map((m) => (
              <li key={m.id}>
                <b>{m.name}</b><span className="muted block">{[m.specialization, m.department].filter(Boolean).join(" · ")}</span>
                <span className="muted block">{m.next_visit ? t("Next: {when}", { when: when(m.next_visit) }) : m.last_visit ? t("Last: {when}", { when: when(m.last_visit) }) : ""}</span>
                <Link className="link text-xs" href="/patient/profile">{t(m.shares.includes("records") ? "Can read your reports" : "Cannot read your reports")}</Link>
              </li>
            ))}</ul>
          )}</Load>
        </section>
        <section className="card">
          <h2 className="mb-2">{t("Recent documents")}</h2>
          <Load {...records}>{(items) => items.length === 0 ? <Empty>No reports uploaded.</Empty> : (
            <>
              <ul className="space-y-2 text-sm">{items.slice(0, 3).map((r) => (
                <li key={r.id} className="flex items-start justify-between gap-2">
                  <span className="min-w-0"><span className="block truncate font-medium">{r.title}</span><span className="muted">{when(r.uploaded_at)}</span></span>
                  <Badge value={r.status} />
                </li>
              ))}</ul>
              <Link className="link mt-3 inline-block text-sm" href="/patient/records">{t("Open all {n}", { n: items.length })}</Link>
            </>
          )}</Load>
        </section>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <section className="card lg:col-span-2">
          <div className="mb-3 flex items-center justify-between"><h2>{t("Recent activity")}</h2><Link className="link text-sm" href="/patient/timeline">{t("Full timeline")}</Link></div>
          <Load {...timeline}>{(items) => items.length === 0 ? <Empty>Your history will appear here.</Empty> : <TimelineList events={items.slice(0, 5)} />}</Load>
        </section>
        <section className="card">
          <h2 className="mb-2">{t("From your doctors")}</h2>
          <Load {...consultations}>{(items) => items.length === 0 ? <Empty>No consultations yet.</Empty> : (
            <ul className="space-y-3 text-sm">{items.slice(0, 3).map((c) => (
              <li key={c.id}>
                <b>{c.doctor}</b> <span className="muted">· {when(c.date)}</span>
                <p>{c.patient_summary}</p>
                {c.follow_up_on && <p className="font-medium">{t("Follow-up on {date}", { date: c.follow_up_on })}</p>}
                {c.prescriptions.map((p) => <p key={p.id} className="muted">{p.medication}, {p.dosage}, {t("until {date}", { date: p.end_date })}</p>)}
              </li>
            ))}</ul>
          )}</Load>
        </section>
      </div>
    </div>
  );
}
