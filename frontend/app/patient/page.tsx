"use client";
import Link from "next/link";
import { Notifications } from "@/components/Notifications";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { useApi, when } from "@/lib/api";
import type { Appointment, Consultation } from "@/lib/types";

type Reminder = { id: number; time: string; medication: string; dosage: string; instructions: string };
type Event = { at: string; type: string; title: string; detail: string };

export default function Dashboard() {
  const appointments = useApi<Appointment[]>("/appointments");
  const reminders = useApi<Reminder[]>("/reminders");
  const consultations = useApi<Consultation[]>("/consultations");
  const timeline = useApi<Event[]>("/timeline");
  return (
    <Page title="Your dashboard">
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="card">
          <h2 className="mb-2">Upcoming appointments</h2>
          <Load {...appointments}>{(all) => {
            const next = all.filter((a) => a.status === "booked" && new Date(a.starts_at) > new Date()).reverse();
            return next.length === 0 ? <Empty>None booked. <Link className="text-teal-700 underline" href="/patient/appointments">Book one</Link></Empty>
              : <ul className="space-y-2 text-sm">{next.slice(0, 4).map((a) => <li key={a.id}><b>{a.doctor}</b><span className="muted block">{when(a.starts_at)}</span></li>)}</ul>;
          }}</Load>
        </section>
        <section className="card">
          <h2 className="mb-2">Today&apos;s medicines</h2>
          <Load {...reminders}>{(items) => items.length === 0 ? <Empty>No reminders. They appear when a doctor prescribes.</Empty>
            : <ul className="space-y-2 text-sm">{items.map((r) => <li key={r.id}><b>{r.time.slice(0, 5)}</b> {r.medication} · {r.dosage}<span className="muted block">{r.instructions}</span></li>)}</ul>}</Load>
        </section>
        <section className="card">
          <h2 className="mb-2">Consultation summaries</h2>
          <Load {...consultations}>{(items) => items.length === 0 ? <Empty>No consultations yet.</Empty>
            : <ul className="space-y-3 text-sm">{items.slice(0, 3).map((c) => <li key={c.id}><b>{c.doctor}</b> · {when(c.date)}<p>{c.patient_summary}</p>{c.prescriptions.map((p) => <p key={p.id} className="muted">{p.medication}, {p.dosage}, until {p.end_date}</p>)}</li>)}</ul>}</Load>
        </section>
        <Notifications />
      </div>
      <section className="card">
        <h2 className="mb-2">Health timeline</h2>
        <Load {...timeline}>{(items) => items.length === 0 ? <Empty>Your history will appear here.</Empty>
          : <ol className="space-y-2 border-l-2 border-teal-200 pl-4 text-sm">{items.slice(0, 12).map((e, i) => <li key={i}><Badge value={e.type} /> {e.title} <span className="muted">· {when(e.at)} · {e.detail}</span></li>)}</ol>}</Load>
      </section>
    </Page>
  );
}
