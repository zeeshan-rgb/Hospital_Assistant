"use client";
import { useState } from "react";
import { BillLines } from "@/components/patient/BillLines";
import { Results } from "@/components/patient/Results";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { useApi, when } from "@/lib/api";
import type { Bill, Care } from "@/lib/types";

type Person = { patient_id: number; name: string; scopes: string[]; expires_at: string };
type Shared = { name: string; appointments?: { id: number; starts_at: string; doctor: string; status: string }[]; care?: Care; bills?: Bill[] };

function Details({ id }: { id: number }) {
  const shared = useApi<Shared>(`/family/${id}`);
  return (
    <Load {...shared}>{(s) => (<>
      {s.appointments && (
        <section className="card" aria-label="Appointments">
          <h2 className="mb-2">Appointments</h2>
          {s.appointments.length === 0 ? <Empty>None.</Empty> : s.appointments.map((a) => <p key={a.id} className="py-1 text-sm">{when(a.starts_at)} · {a.doctor} <Badge value={a.status} /></p>)}
        </section>
      )}
      {s.care && (
        <section className="card space-y-2" aria-label="Tests and care">
          <h2>Tests and care</h2>
          {s.care.orders.map((o) => <div key={o.id} className="text-sm"><p><b>{o.test}</b> <Badge value={o.status} /></p>{o.status === "verified" && <Results results={o.results} comment={o.comment} />}</div>)}
          {s.care.discharges.map((d) => <div key={d.id} className="text-sm"><p className="muted">Discharge summary · {d.doctor}</p><p className="whitespace-pre-wrap">{d.summary}</p><p className="whitespace-pre-wrap">{d.advice}</p></div>)}
          {s.care.referrals.map((r) => <p key={r.id} className="text-sm">Referral: {r.department} · {r.reason}</p>)}
          {s.care.dispensed.map((d) => <p key={d.id} className="text-sm">Medicine given: {d.given} · {d.quantity} {d.unit}</p>)}
        </section>
      )}
      {s.bills && (
        <section className="card space-y-3" aria-label="Bills">
          <h2>Bills</h2>
          {s.bills.length === 0 ? <Empty>None.</Empty> : s.bills.map((b) => <div key={b.id}><p className="muted">{when(b.visit)} · <Badge value={b.status} /></p><BillLines bill={b} /></div>)}
        </section>
      )}
    </>)}</Load>
  );
}

export function Family() {
  const people = useApi<Person[]>("/family");
  const [chosen, setChosen] = useState<number>();
  return (
    <Page title="Family care" hint="Only what each person has chosen to share with you, until the date shown.">
      <section className="card" aria-label="People">
        <Load {...people}>{(rows) => rows.length === 0 ? <Empty>Nobody is sharing anything with you.</Empty> : (
          <ul className="divide-y divide-line text-sm">{rows.map((p) => (
            <li key={p.patient_id} className="flex flex-wrap items-center gap-3 py-2">
              <span className="font-medium">{p.name}</span><span className="muted">until {when(p.expires_at)}</span>
              <button className="btn-light ml-auto" aria-pressed={chosen === p.patient_id} onClick={() => setChosen(p.patient_id)}>Open</button>
            </li>
          ))}</ul>
        )}</Load>
      </section>
      {people.data?.some((p) => p.patient_id === chosen) && <Details key={chosen} id={chosen!} />}
    </Page>
  );
}
