"use client";
import Link from "next/link";
import { Badge, Empty, Load } from "@/components/ui";
import { api, useApi, useRefresh, when } from "@/lib/api";
import { useFeedback } from "../feedback";
import type { Appointment } from "@/lib/types";

type Data = { today: Appointment[]; awaiting_note: Appointment[]; next: Appointment[] };

function Column({ title, empty, items }: { title: string; empty: string; items: Appointment[] }) {
  return (
    <section className="card">
      <h2 className="mb-2 flex justify-between">{title}<span className="muted">{items.length}</span></h2>
      {items.length === 0 ? <Empty>{empty}</Empty> : (
        <ul className="max-h-72 divide-y divide-line overflow-y-auto text-sm">{items.map((a) => (
          <li key={a.id} className="py-2">
            <Link className="font-medium hover:underline" href={`/doctor/patients/${a.patient_id}?visit=${a.id}`}>{a.patient}</Link> {a.status !== "booked" && <Badge value={a.status} />}
            <span className="muted block">{when(a.starts_at)}{a.reason && ` · ${a.reason}`}</span>
          </li>
        ))}</ul>
      )}
    </section>
  );
}

type Arrival = { visit_id: number; appointment_id: number; token: string; stage: string; patient_id: number; patient: string };

function Arrivals() {
  const arrivals = useApi<Arrival[]>("/doctor/visits");
  const { attempt } = useFeedback();
  useRefresh(arrivals.reload);
  async function act(visit: number, action: "call" | "return") {
    await attempt(() => api(`/doctor/visits/${visit}/${action}`, "POST"));
    await arrivals.reload();
  }
  return (
    <section className="card" aria-label="Arrived patients">
      <h2 className="mb-2">Arrived</h2>
      <Load {...arrivals}>{(items) => items.length === 0 ? <Empty>Nobody is waiting for you.</Empty> : (
        <ul className="divide-y divide-line text-sm">{items.map((v) => (
          <li key={v.visit_id} className="flex flex-wrap items-center gap-3 py-2">
            <b>{v.token}</b>
            <Link className="font-medium hover:underline" href={`/doctor/patients/${v.patient_id}?visit=${v.appointment_id}`}>{v.patient}</Link>
            <Badge value={v.stage} />
            <span className="ml-auto flex gap-2">
              {v.stage === "waiting" && <button className="btn" onClick={() => act(v.visit_id, "call")}>Call in</button>}
              {v.stage === "consultation" && <button className="btn-light" onClick={() => act(v.visit_id, "return")}>Back to waiting room</button>}
            </span>
          </li>
        ))}</ul>
      )}</Load>
    </section>
  );
}

export function Queue() {
  const queue = useApi<Data>("/doctor/queue");
  return (<>
    <Arrivals />
    <Load {...queue}>{(q) => (
      <div className="grid gap-4 lg:grid-cols-3">
        <Column title="Today" empty="No visits today." items={q.today} />
        <Column title="Awaiting a note" empty="Nothing is waiting." items={q.awaiting_note} />
        <Column title="Coming next" empty="Nothing booked." items={q.next} />
      </div>
    )}</Load>
  </>);
}
