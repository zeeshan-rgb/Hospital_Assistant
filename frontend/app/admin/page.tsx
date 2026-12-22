"use client";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { useApi, when } from "@/lib/api";
import type { Appointment } from "@/lib/types";

type Stats = { patients: number; doctors: number; pending_doctors: number; records: number; ai_questions: number; appointments: Record<string, number> };

export default function Overview() {
  const stats = useApi<Stats>("/admin/stats");
  const appointments = useApi<Appointment[]>("/appointments");
  return (
    <Page title="Overview">
      <Load {...stats}>{(s) => {
        const total = Math.max(1, ...Object.values(s.appointments));
        return (<>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
            {([["Patients", s.patients], ["Doctors", s.doctors], ["Awaiting approval", s.pending_doctors], ["Reports", s.records], ["AI questions", s.ai_questions]] as const).map(([label, value]) => (
              <div key={label} className="card"><p className="muted">{label}</p><p className="text-3xl font-semibold">{value}</p></div>
            ))}
          </div>
          <section className="card space-y-2">
            <h2>Appointments by status</h2>
            {Object.entries(s.appointments).map(([status, n]) => (
              <div key={status} className="flex items-center gap-3 text-sm"><span className="w-24">{status}</span>
                <span className="h-4 rounded bg-primary" style={{ width: `${(n / total) * 60}%` }} /><span>{n}</span></div>
            ))}
          </section>
        </>);
      }}</Load>
      <section className="card">
        <h2 className="mb-2">Recent appointments</h2>
        <Load {...appointments}>{(items) => items.length === 0 ? <Empty>No appointments yet.</Empty> : (
          <div className="overflow-x-auto"><table className="stack">
            <thead><tr><th>When</th><th>Patient</th><th>Doctor</th><th>Status</th></tr></thead>
            <tbody>{items.slice(0, 20).map((a) => <tr key={a.id}><td>{when(a.starts_at)}</td><td>{a.patient}</td><td>{a.doctor}</td><td><Badge value={a.status} /></td></tr>)}</tbody>
          </table></div>
        )}</Load>
      </section>
    </Page>
  );
}
