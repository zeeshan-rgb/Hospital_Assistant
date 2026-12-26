"use client";
import Link from "next/link";
import { Queue } from "@/components/doctor/Queue";
import { Pager } from "@/components/Pager";
import { useFeedback } from "@/components/feedback";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { api, PAGE_SIZE, usePaged, when } from "@/lib/api";
import type { Appointment } from "@/lib/types";

export default function DoctorHome() {
  const appointments = usePaged<Appointment>("/appointments");
  const { confirm, attempt } = useFeedback();
  async function cancel(id: number) {
    if (!(await confirm({ title: "Cancel this appointment?", body: "The patient will be notified.", action: "Cancel appointment", danger: true }))) return;
    await attempt(() => api(`/appointments/${id}/cancel`, "POST"), "Appointment cancelled.");
    await appointments.reload();
  }
  return (
    <Page title="Appointments">
      <Queue />
      <section className="card">
        <h2 className="mb-2">All appointments</h2>
        <Load {...appointments}>{(items) => items.length === 0 ? <Empty>No appointments yet.</Empty> : (
          <div className="overflow-x-auto"><table className="stack">
            <thead><tr><th>When</th><th>Patient</th><th>Reason</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>{items.map((a) => (
              <tr key={a.id}><td>{when(a.starts_at)}</td><td>{a.patient}</td><td>{a.reason}</td><td><Badge value={a.status} /></td>
                <td><div className="flex gap-2">
                  <Link className="btn-light" href={`/doctor/patients/${a.patient_id}?visit=${a.id}`}>Open</Link>
                  {a.status === "booked" && <Link className="btn-light" href={`/doctor/call/${a.id}`}>Video</Link>}
                  {a.status === "booked" && new Date(a.starts_at) > new Date() && <button className="btn-light" onClick={() => cancel(a.id)}>Cancel</button>}
                </div></td></tr>
            ))}</tbody>
          </table></div>
        )}</Load>
        <Pager page={appointments.page} size={PAGE_SIZE} total={appointments.total} onPage={appointments.setPage} />
      </section>
          </Page>
  );
}
