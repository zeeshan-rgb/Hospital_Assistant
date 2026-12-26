"use client";
import { useFeedback } from "@/components/feedback";
import { Empty, Load, Page } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";

type Row = { id: number; starts_at: string; patient: string; doctor: string };

export default function Appointments() {
  const rows = useApi<Row[]>("/admin/appointments");
  const { confirm, attempt } = useFeedback();
  async function cancel(row: Row) {
    if (!(await confirm({ title: "Cancel this appointment?", body: `${row.patient} with ${row.doctor}. Both are told.`, action: "Cancel appointment", danger: true }))) return;
    await attempt(() => api(`/appointments/${row.id}/cancel`, "POST"), "Appointment cancelled.");
    await rows.reload();
  }
  return (
    <Page title="Appointment oversight" hint="Booked appointments from today. Reasons for visits are not shown here.">
      <section className="card">
        <Load {...rows}>{(items) => items.length === 0 ? <Empty>No booked appointments.</Empty> : (
          <ul className="divide-y divide-line text-sm">{items.map((a) => (
            <li key={a.id} className="flex flex-wrap items-center gap-3 py-2"><span className="mr-auto">{when(a.starts_at)} · <b>{a.patient}</b> with {a.doctor}</span>
              <button className="btn-light" onClick={() => cancel(a)}>Cancel</button></li>
          ))}</ul>
        )}</Load>
      </section>
    </Page>
  );
}
