"use client";
import { Download } from "lucide-react";
import { useState } from "react";
import { Bars, Daily, DailyColumns, Hour, PeakHours, percent } from "@/components/admin/charts";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { useApi, when } from "@/lib/api";
import { saveFile, toCsv } from "@/lib/download";
import type { Appointment, User } from "@/lib/types";

type Stats = { patients: number; doctors: number; pending_doctors: number; records: number };
type DoctorRow = { doctor: string; department: string; appointments: number; cancelled: number; booked_minutes: number; offered_minutes: number; utilization: number | null };
type Report = {
  from: string; to: string;
  totals: { appointments: number; booked: number; completed: number; cancelled: number; cancellation_rate: number | null; utilization: number | null; median_days_booked_ahead: number | null };
  daily: Daily[]; departments: { name: string; appointments: number }[]; hours: Hour[]; doctors: DoctorRow[];
  assistant: { replies: number; kinds: Record<string, number>; helpful: number; not_helpful: number };
};
const KINDS: Record<string, string> = { answer: "Answered with sources", abstain: "No reliable source", restricted: "Refused (diagnosis or medicine)", emergency: "Emergency redirect", tool: "Own-record actions", unknown: "Other" };

/** Names patients, so it is shown to the administrator only. */
function RecentAppointments() {
  const appointments = useApi<Appointment[]>("/appointments");
  return (
    <section className="card">
      <h2 className="mb-2">Recent appointments</h2>
      <Load {...appointments}>{(items) => items.length === 0 ? <Empty>No appointments yet.</Empty> : (
        <div className="overflow-x-auto"><table className="stack">
          <thead><tr><th>When</th><th>Patient</th><th>Doctor</th><th>Status</th></tr></thead>
          <tbody>{items.slice(0, 10).map((a) => <tr key={a.id}><td>{when(a.starts_at)}</td><td>{a.patient}</td><td>{a.doctor}</td><td><Badge value={a.status} /></td></tr>)}</tbody>
        </table></div>
      )}</Load>
    </section>
  );
}

export default function IntelligenceCenter() {
  const [filters, setFilters] = useState({ from: "", to: "", department_id: "" });
  const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString();
  const report = useApi<Report>(`/admin/analytics?${query}`);
  const departments = useApi<{ id: number; name: string }[]>("/departments");
  const stats = useApi<Stats>("/admin/stats");
  const me = useApi<User>("/auth/me");
  const set = (key: keyof typeof filters, value: string) => setFilters((f) => ({ ...f, [key]: value }));

  function exportCsv(r: Report) {
    saveFile(`intelligence-${r.from}-to-${r.to}.csv`, toCsv([
      ["From", r.from], ["To", r.to], [],
      ["Doctor", "Department", "Appointments", "Cancelled", "Booked minutes", "Offered minutes", "Utilization"],
      ...r.doctors.map((d) => [d.doctor, d.department, d.appointments, d.cancelled, d.booked_minutes, d.offered_minutes, percent(d.utilization)]),
      [], ["Day", "Appointments"], ...r.daily.map((d) => [d.day, d.appointments]),
    ]), "text/csv");
  }

  return (
    <Page title="Intelligence Center" hint="Figures are calculated from stored records. Nothing is estimated or forecast.">
      <div className="flex flex-wrap items-end gap-3">
        <label className="text-sm">From<input type="date" className="input mt-1 block" value={filters.from || report.data?.from || ""} onChange={(e) => set("from", e.target.value)} /></label>
        <label className="text-sm">To<input type="date" className="input mt-1 block" value={filters.to || report.data?.to || ""} onChange={(e) => set("to", e.target.value)} /></label>
        <label className="text-sm">Department
          <select className="input mt-1 block" value={filters.department_id} onChange={(e) => set("department_id", e.target.value)}>
            <option value="">All departments</option>
            {departments.data?.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
        </label>
        <button className="btn-light" disabled={!report.data} onClick={() => report.data && exportCsv(report.data)}><Download className="size-4" />Export CSV</button>
      </div>

      <Load {...report}>{(r) => (<>
        <dl className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {([["Appointments", r.totals.appointments, `${r.totals.completed} completed, ${r.totals.booked} booked`],
            ["Utilization", percent(r.totals.utilization), "Booked time out of offered time"],
            ["Cancellation rate", percent(r.totals.cancellation_rate), `${r.totals.cancelled} cancelled`],
            ["Booked ahead", r.totals.median_days_booked_ahead === null ? "no data" : `${r.totals.median_days_booked_ahead} day${r.totals.median_days_booked_ahead === 1 ? "" : "s"}`, "Median, excluding cancelled"]] as const).map(([label, value, note]) => (
            <div key={label} className="card"><dt className="muted">{label}</dt><dd className="text-3xl font-semibold">{value}</dd><dd className="muted text-xs">{note}</dd></div>
          ))}
        </dl>

        <section className="card"><h2 className="mb-2">Appointments per day</h2><DailyColumns data={r.daily} /></section>

        <div className="grid items-start gap-4 lg:grid-cols-2">
          <section className="card min-w-0"><h2 className="mb-2">Demand by department</h2>
            {r.departments.length === 0 ? <Empty>No visits in this range.</Empty> : <Bars rows={r.departments.map((d) => ({ label: d.name, value: d.appointments }))} />}
          </section>
          <section className="card min-w-0"><h2 className="mb-2">Busiest times</h2>
            {r.hours.length === 0 ? <Empty>No visits in this range.</Empty> : <PeakHours data={r.hours} />}
          </section>
        </div>

        <section className="card">
          <h2 className="mb-2">Doctor utilization</h2>
          {r.doctors.length === 0 ? <Empty>No approved doctors here.</Empty> : (
            <div className="overflow-x-auto"><table className="stack">
              <thead><tr><th>Doctor</th><th>Department</th><th>Appointments</th><th>Cancelled</th><th>Booked / offered</th><th>Utilization</th></tr></thead>
              <tbody>{r.doctors.map((d, i) => (
                <tr key={i}><td>{d.doctor}</td><td>{d.department}</td><td data-label="Appointments">{d.appointments}</td><td data-label="Cancelled">{d.cancelled}</td>
                  <td data-label="Booked / offered">{d.booked_minutes} / {d.offered_minutes} min</td>
                  <td data-label="Utilization"><span className="inline-flex items-center gap-2 align-middle"><span className="h-2 w-24 rounded bg-subtle" aria-hidden><span className="block h-full rounded bg-accent" style={{ width: `${Math.min(1, d.utilization ?? 0) * 100}%` }} /></span>{percent(d.utilization)}</span></td></tr>
              ))}</tbody>
            </table></div>
          )}
          <p className="muted mt-2 text-xs">Offered time is worked out from each doctor&apos;s current weekly schedule; earlier schedules are not stored, and holidays are not known.</p>
        </section>

        <section className="card">
          <h2 className="mb-2">Care Concierge use</h2>
          {r.assistant.replies === 0 ? <Empty>No replies in this range.</Empty> : (<>
            <Bars rows={Object.entries(r.assistant.kinds).map(([kind, n]) => ({ label: KINDS[kind] ?? kind, value: n }))} />
            <p className="muted mt-2">{r.assistant.replies} replies. Rated helpful: {r.assistant.helpful}. Not helpful: {r.assistant.not_helpful}. Counts cover the whole hospital, whatever department is chosen. No message text is shown here.</p>
          </>)}
        </section>
      </>)}</Load>

      <Load {...stats}>{(s) => (
        <dl className="card grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
          {([["Patients", s.patients], ["Doctors", s.doctors], ["Awaiting approval", s.pending_doctors], ["Reports", s.records]] as const).map(([label, value]) => (
            <div key={label}><dt className="muted">{label}, all time</dt><dd className="text-lg font-semibold">{value}</dd></div>
          ))}
        </dl>
      )}</Load>

      {me.data?.role === "admin" && <RecentAppointments />}
    </Page>
  );
}
