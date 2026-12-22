"use client";
import Link from "next/link";
import { Notifications } from "@/components/Notifications";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";
import type { Appointment } from "@/lib/types";

export default function DoctorHome() {
  const appointments = useApi<Appointment[]>("/appointments");
  return (
    <Page title="Appointments">
      <section className="card">
        <Load {...appointments}>{(items) => items.length === 0 ? <Empty>No appointments yet.</Empty> : (
          <div className="overflow-x-auto"><table>
            <thead><tr><th>When</th><th>Patient</th><th>Reason</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>{items.map((a) => (
              <tr key={a.id}><td>{when(a.starts_at)}</td><td>{a.patient}</td><td>{a.reason}</td><td><Badge value={a.status} /></td>
                <td><div className="flex gap-2">
                  <Link className="btn-light" href={`/doctor/patients/${a.patient_id}`}>Open</Link>
                  {a.status === "booked" && new Date(a.starts_at) > new Date() && <button className="btn-light" onClick={async () => { if (confirm("Cancel this appointment?")) { await api(`/appointments/${a.id}/cancel`, "POST"); await appointments.reload(); } }}>Cancel</button>}
                </div></td></tr>
            ))}</tbody>
          </table></div>
        )}</Load>
      </section>
      <Notifications />
    </Page>
  );
}
