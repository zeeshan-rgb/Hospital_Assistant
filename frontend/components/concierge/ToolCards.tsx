"use client";
import { useT } from "@/lib/i18n";
import Link from "next/link";
import { useState } from "react";
import { useFeedback } from "@/components/feedback";
import { api, when } from "@/lib/api";
import type { Proposal, ToolItem } from "@/lib/types";

/** Records and free times returned by the assistant's tools. Nothing changes without the confirm dialog. */
export function ToolCards({ items = [], proposals = [] }: { items?: ToolItem[]; proposals?: Proposal[] }) {
  const t = useT();
  const [done, setDone] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const { confirm, attempt } = useFeedback();

  async function book(p: Proposal, slot: string) {
    const body = t("{doctor}, {department}, on {when}. You and the doctor will be notified.", { doctor: p.doctor, department: p.department, when: when(slot) });
    if (!(await confirm({ title: t("Book this appointment?"), body, action: t("Confirm booking") }))) return;
    setBusy(true);
    const ok = await attempt(() => api("/appointments", "POST", { doctor_id: p.doctor_id, starts_at: slot, reason: "", confirm: true }), t("Appointment booked."));
    if (ok) setDone((d) => [...d, `${p.doctor_id}|${slot}`]);
    setBusy(false);
  }
  async function cancel(item: ToolItem) {
    if (!(await confirm({ title: t("Cancel this appointment?"), body: `${item.title}, ${when(item.starts_at!)}.`, action: t("Cancel appointment"), danger: true }))) return;
    if (await attempt(() => api(`/appointments/${item.cancel_id}/cancel`, "POST"), t("Appointment cancelled."))) setDone((d) => [...d, `cancel|${item.cancel_id}`]);
  }

  return (
    <div className="mt-2 space-y-2">
      {items.map((item, n) => (
        <div key={n} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-line bg-surface p-3">
          <span className="min-w-0"><span className="block font-semibold">{item.title}</span>
            <span className="muted">{item.starts_at && `${when(item.starts_at)} · `}{item.detail}</span></span>
          {done.includes(`cancel|${item.cancel_id}`) ? <span className="muted">{t("Cancelled")}</span> : (
            <span className="flex gap-2">
              <Link className="btn-light" href={item.href}>{t("Open")}</Link>
              {item.cancel_id && <button className="btn-light" onClick={() => cancel(item)}>{t("Cancel")}</button>}
            </span>
          )}
        </div>
      ))}
      {proposals.map((p) => (
        <div key={p.doctor_id} className="rounded-lg border border-line bg-surface p-3">
          <p className="font-semibold">{p.doctor} <span className="muted font-normal">· {p.department}</span></p>
          <div className="mt-2 flex flex-wrap gap-2">
            {p.slots.map((slot) => done.includes(`${p.doctor_id}|${slot}`)
              ? <span key={slot} className="rounded-lg bg-success-soft px-3 py-2 text-success-ink">{t("Booked {when}", { when: when(slot) })}</span>
              : <button key={slot} className="btn-light" disabled={busy} onClick={() => book(p, slot)}>{when(slot)}</button>)}
          </div>
        </div>
      ))}
    </div>
  );
}
