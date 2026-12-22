"use client";
import Link from "next/link";
import { Empty, Load, Page } from "@/components/ui";
import { useApi } from "@/lib/api";

export default function Patients() {
  const patients = useApi<{ id: number; name: string }[]>("/doctor/patients");
  return (
    <Page title="Your patients" hint="People who have an appointment with you.">
      <section className="card">
        <Load {...patients}>{(items) => items.length === 0 ? <Empty>No patients yet.</Empty>
          : <ul className="divide-y divide-slate-100">{items.map((p) => <li key={p.id} className="py-2"><Link className="text-teal-700 underline" href={`/doctor/patients/${p.id}`}>{p.name}</Link></li>)}</ul>}</Load>
      </section>
    </Page>
  );
}
