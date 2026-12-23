"use client";
import Link from "next/link";
import { useState } from "react";
import { Empty, Load, Page } from "@/components/ui";
import { useApi, when } from "@/lib/api";

type Row = { id: number; name: string; next_visit: string | null; last_visit: string | null };

export default function Patients() {
  const patients = useApi<Row[]>("/doctor/patients");
  const [query, setQuery] = useState("");
  return (
    <Page title="Your patients" hint="People who have an appointment with you.">
      <input type="search" aria-label="Search patients" placeholder="Search by name" className="input max-w-sm" value={query} onChange={(e) => setQuery(e.target.value)} />
      <section className="card">
        <Load {...patients}>{(all) => {
          const rows = all.filter((p) => p.name.toLowerCase().includes(query.trim().toLowerCase()));
          return rows.length === 0 ? <Empty>{all.length === 0 ? "No patients yet." : "No matching patients."}</Empty> : (
            <table className="stack">
              <thead><tr><th>Name</th><th>Next visit</th><th>Last visit</th></tr></thead>
              <tbody>{rows.map((p) => (
                <tr key={p.id}><td><Link className="link" href={`/doctor/patients/${p.id}`}>{p.name}</Link></td>
                  <td>{p.next_visit ? when(p.next_visit) : "—"}</td><td>{p.last_visit ? when(p.last_visit) : "—"}</td></tr>
              ))}</tbody>
            </table>
          );
        }}</Load>
      </section>
    </Page>
  );
}
