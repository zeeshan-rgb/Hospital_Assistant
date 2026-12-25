"use client";
import { FormEvent } from "react";
import { useFeedback } from "@/components/feedback";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { api, useApi, useRefresh, when } from "@/lib/api";

type Row = { id: number; starts_at: string; status: string; patient: string; number: string; doctor: string; department: string | null; visit_id: number | null; token: string | null; stage: string | null };
export type Arrived = { token: string; patient: string; doctor: string; department: string };
export const arrivedMessage = (a: Arrived) => `Token ${a.token}: ${a.patient}, ${a.doctor}, ${a.department}.`;

export function FrontDesk() {
  const visits = useApi<Row[]>("/reception/today");
  const { confirm, toast, attempt } = useFeedback();
  useRefresh(visits.reload, 15);

  async function checkIn(body: { code: string } | { appointment_id: number }) {
    const ok = await attempt(async () => toast(arrivedMessage(await api<Arrived>("/reception/check-ins", "POST", body))));
    await visits.reload();
    return ok;
  }
  async function byCode(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    if (await checkIn({ code: String(new FormData(form).get("code")) })) form.reset();
  }
  async function leave(r: Row) {
    if (!(await confirm({ title: `Mark ${r.patient} as left?`, body: "The token is closed and the appointment is cancelled.", action: "Mark as left", danger: true }))) return;
    await attempt(() => api(`/reception/visits/${r.visit_id}/leave`, "POST"));
    await visits.reload();
  }

  return (
    <Page title="Today" hint="Appointments for today. The reason for a visit is not shown at the front desk.">
      <form onSubmit={byCode} className="card flex flex-wrap items-end gap-3" aria-label="Check in with a code">
        <label className="text-sm">Check-in code<input className="input mt-1 block" name="code" required maxLength={40} autoComplete="off" placeholder="Scan or type" /></label>
        <button className="btn">Check in</button>
      </form>
      <section className="card overflow-x-auto">
        <Load {...visits}>{(rows) => rows.length === 0 ? <Empty>No appointments today.</Empty> : (
          <table className="stack">
            <thead><tr><th>Time</th><th>Patient</th><th>Doctor</th><th>Department</th><th>Token</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>{rows.map((v) => (
              <tr key={v.id}><td>{when(v.starts_at)}</td><td>{v.patient}<span className="muted block">{v.number}</span></td><td>{v.doctor}</td><td>{v.department}</td>
                <td data-label="Token">{v.token}</td><td><Badge value={v.stage ?? v.status} /></td>
                <td>
                  {!v.visit_id && v.status === "booked" && <button className="btn" onClick={() => checkIn({ appointment_id: v.id })}>Check in</button>}
                  {v.stage && ["checked_in", "intake", "waiting"].includes(v.stage) && <button className="btn-light" onClick={() => leave(v)}>Left</button>}
                </td></tr>
            ))}</tbody>
          </table>
        )}</Load>
      </section>
    </Page>
  );
}
