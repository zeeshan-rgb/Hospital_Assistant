"use client";
import { FormEvent } from "react";
import { useFeedback } from "@/components/feedback";
import { Empty, Load, Page } from "@/components/ui";
import { api, today, useApi } from "@/lib/api";

type Stock = { batch_id: number; medicine: string; unit: string; batch_no: string; expires_on: string; quantity: number; expired: boolean; expiring: boolean };
type Rx = { id: number; patient: string; number: string; doctor: string; medication: string; dosage: string; instructions: string; until: string; given: string[] };

const same = (a: string, b: string) => a.toLowerCase().trim().replace(/\s+/g, " ") === b.toLowerCase().trim().replace(/\s+/g, " ");

export function Pharmacy() {
  const stock = useApi<Stock[]>("/pharmacy/stock");
  const waiting = useApi<Rx[]>("/pharmacy/prescriptions");
  const { confirm, attempt } = useFeedback();
  const reload = () => Promise.all([stock.reload(), waiting.reload()]);
  const usable = stock.data?.filter((b) => !b.expired && b.quantity > 0) ?? [];

  async function dispense(e: FormEvent<HTMLFormElement>, rx: Rx) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const batch = usable.find((b) => b.batch_id === Number(data.get("batch")));
    if (!batch) return;
    const quantity = Number(data.get("quantity"));
    const differs = !same(batch.medicine, rx.medication);
    if (!(await confirm({
      title: `Give ${quantity} ${batch.unit} of ${batch.medicine} to ${rx.patient}?`,
      body: differs ? `The prescription says "${rx.medication}", which is not the same name. Confirm only if this is what was prescribed.` : `Prescribed: ${rx.medication}, ${rx.dosage}.`,
      action: "Dispense", danger: differs,
    }))) return;
    await attempt(() => api("/pharmacy/dispense", "POST", { prescription_id: rx.id, batch_id: batch.batch_id, quantity, completes: data.get("completes") === "on", confirm_name_differs: differs }), "Dispensed.");
    await reload();
  }
  async function receive(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const body = Object.fromEntries(new FormData(form));
    if (await attempt(() => api("/pharmacy/stock", "POST", { ...body, quantity: Number(body.quantity) }), "Stock received.")) form.reset();
    await reload();
  }

  return (
    <Page title="Pharmacy" hint="Dispense against a doctor's prescription. You choose the stock and the quantity.">
      <section className="card space-y-3" aria-label="Prescriptions">
        <h2>Prescriptions</h2>
        <Load {...waiting}>{(rows) => rows.length === 0 ? <Empty>Nothing to dispense.</Empty> : rows.map((rx) => (
          <form key={rx.id} onSubmit={(e) => dispense(e, rx)} className="space-y-2 border-t border-line pt-3 text-sm" aria-label={`Prescription for ${rx.patient}: ${rx.medication}`}>
            <p><b>{rx.medication}</b> · {rx.dosage}{rx.instructions && ` · ${rx.instructions}`}
              <span className="muted block">{rx.patient} · {rx.number} · {rx.doctor} · until {rx.until}{rx.given.length > 0 && ` · already given: ${rx.given.join("; ")}`}</span></p>
            <div className="flex flex-wrap items-end gap-3">
              <label>Stock<select className="input mt-1 block" name="batch" required defaultValue={usable.find((b) => same(b.medicine, rx.medication))?.batch_id ?? ""} key={usable.length}>
                <option value="" disabled>Choose a batch</option>
                {usable.map((b) => <option key={b.batch_id} value={b.batch_id}>{b.medicine} · {b.batch_no} · {b.quantity} left · expires {b.expires_on}</option>)}
              </select></label>
              <label>Quantity<input className="input mt-1 block !w-28" name="quantity" type="number" min={1} max={10000} required /></label>
              <label className="flex items-center gap-2 pb-2"><input type="checkbox" name="completes" defaultChecked />Nothing more is due</label>
              <button className="btn">Dispense</button>
            </div>
          </form>
        ))}</Load>
      </section>
      <section className="card space-y-3" aria-label="Stock">
        <h2>Stock</h2>
        <form onSubmit={receive} className="flex flex-wrap items-end gap-3" aria-label="Receive stock">
          <label className="text-sm">Medicine<input className="input mt-1 block" name="medicine" required minLength={2} maxLength={160} /></label>
          <label className="text-sm">Unit<input className="input mt-1 block !w-28" name="unit" required maxLength={20} placeholder="tablet" /></label>
          <label className="text-sm">Batch<input className="input mt-1 block !w-32" name="batch_no" required maxLength={40} /></label>
          <label className="text-sm">Expires<input className="input mt-1 block" name="expires_on" type="date" required min={today()} /></label>
          <label className="text-sm">Quantity<input className="input mt-1 block !w-28" name="quantity" type="number" min={1} max={100000} required /></label>
          <button className="btn-light">Receive</button>
        </form>
        <Load {...stock}>{(rows) => rows.length === 0 ? <Empty>No stock recorded.</Empty> : (
          <div className="overflow-x-auto"><table className="stack">
            <thead><tr><th>Medicine</th><th>Batch</th><th>Expires</th><th>Quantity</th></tr></thead>
            <tbody>{rows.map((b) => (
              <tr key={b.batch_id}><td>{b.medicine}</td><td data-label="Batch">{b.batch_no}</td>
                <td data-label="Expires">{b.expires_on} {b.expired ? <span className="rounded-full bg-danger-soft px-2 py-0.5 text-xs font-medium text-danger-ink">expired</span> : b.expiring && <span className="rounded-full bg-warning-soft px-2 py-0.5 text-xs font-medium text-warning-ink">expires soon</span>}</td>
                <td data-label="Quantity">{b.quantity} {b.unit}</td></tr>
            ))}</tbody>
          </table></div>
        )}</Load>
      </section>
    </Page>
  );
}
