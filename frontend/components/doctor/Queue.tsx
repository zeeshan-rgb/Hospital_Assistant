"use client";
import Link from "next/link";
import { Badge, Empty, Load } from "@/components/ui";
import { useApi, when } from "@/lib/api";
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

export function Queue() {
  const queue = useApi<Data>("/doctor/queue");
  return (
    <Load {...queue}>{(q) => (
      <div className="grid gap-4 lg:grid-cols-3">
        <Column title="Today" empty="No visits today." items={q.today} />
        <Column title="Awaiting a note" empty="Nothing is waiting." items={q.awaiting_note} />
        <Column title="Coming next" empty="Nothing booked." items={q.next} />
      </div>
    )}</Load>
  );
}
