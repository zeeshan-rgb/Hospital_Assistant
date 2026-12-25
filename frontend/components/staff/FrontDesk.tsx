"use client";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { useApi, when } from "@/lib/api";

type Visit = { id: number; starts_at: string; status: string; patient: string; doctor: string; department: string | null };

export function FrontDesk() {
  const visits = useApi<Visit[]>("/reception/today");
  return (
    <Page title="Today" hint="Appointments booked for today. The reason for a visit is not shown at the front desk.">
      <section className="card overflow-x-auto">
        <Load {...visits}>{(rows) => rows.length === 0 ? <Empty>No appointments today.</Empty> : (
          <table className="stack">
            <thead><tr><th>Time</th><th>Patient</th><th>Doctor</th><th>Department</th><th>Status</th></tr></thead>
            <tbody>{rows.map((v) => (
              <tr key={v.id}><td>{when(v.starts_at)}</td><td>{v.patient}</td><td>{v.doctor}</td><td>{v.department}</td><td><Badge value={v.status} /></td></tr>
            ))}</tbody>
          </table>
        )}</Load>
      </section>
    </Page>
  );
}
