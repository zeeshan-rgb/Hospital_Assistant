"use client";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { BillLines } from "@/components/patient/BillLines";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";
import type { Bill } from "@/lib/types";

type Row = { appointment_id: number; patient: string; number: string; doctor: string; visit: string; invoice_id: number | null; status: string | null };
type Full = Bill & { patient: string; number: string; checklist: { item: string; done: boolean }[] };

export function Billing() {
  const visits = useApi<Row[]>("/billing/visits");
  const prices = useApi<{ code: string; description: string; unit_price: number }[]>("/billing/prices");
  const [bill, setBill] = useState<Full>();
  const { confirm, attempt } = useFeedback();

  async function act(run: () => Promise<Full>, success?: string) {
    await attempt(async () => setBill(await run()), success);
    await visits.reload();
  }
  async function add(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    await act(() => api<Full>(`/billing/invoices/${bill!.id}/lines`, "POST", { code: f.get("code"), quantity: Number(f.get("quantity")) }));
  }
  async function issue() {
    if (await confirm({ title: `Issue the bill for ${bill!.patient}?`, body: "The patient will see it and it can no longer change.", action: "Issue" }))
      await act(() => api<Full>(`/billing/invoices/${bill!.id}/issue`, "POST"), "Bill issued.");
  }

  return (
    <Page title="Billing" hint="Bills are built from the visit record. No money moves through this system.">
      <section className="card" aria-label="Visits">
        <Load {...visits}>{(rows) => rows.length === 0 ? <Empty>No visit has been recorded yet.</Empty> : (
          <ul className="max-h-80 divide-y divide-line overflow-y-auto text-sm">{rows.map((v) => (
            <li key={v.appointment_id} className="flex flex-wrap items-center gap-3 py-2">
              <span className="font-medium">{v.patient}</span><span className="muted">{v.number} · {v.doctor} · {when(v.visit)}</span>
              {v.status && <Badge value={v.status} />}
              <button className="btn-light ml-auto" onClick={() => act(() => api<Full>(`/billing/visits/${v.appointment_id}/invoice`, "POST"))}>{v.invoice_id ? "Open bill" : "Make bill"}</button>
            </li>
          ))}</ul>
        )}</Load>
      </section>
      {bill && (
        <section className="card space-y-3" aria-label="Bill">
          <h2>Bill · {bill.patient} <Badge value={bill.status} /></h2>
          <BillLines bill={bill} onRemove={bill.status === "draft" ? (id) => act(() => api<Full>(`/billing/invoices/${bill.id}/lines/${id}`, "DELETE")) : undefined} />
          {bill.status === "draft" && (
            <form onSubmit={add} className="flex flex-wrap items-end gap-3" aria-label="Add a line">
              <label className="text-sm">Item<select className="input mt-1 block" name="code">{prices.data?.filter((p) => p.code !== "medicine").map((p) => <option key={p.code} value={p.code}>{p.description} · ₹{p.unit_price}</option>)}</select></label>
              <label className="text-sm">Quantity<input className="input mt-1 block !w-28" name="quantity" type="number" min={1} max={1000} defaultValue={1} required /></label>
              <button className="btn-light">Add</button>
              <button type="button" className="btn ml-auto" onClick={issue}>Issue bill</button>
            </form>
          )}
          {bill.status === "issued" && <button className="btn" onClick={() => act(() => api<Full>(`/billing/invoices/${bill.id}/paid`, "POST"), "Marked as paid.")}>Mark as paid</button>}
          <div>
            <h3 className="font-medium">Claim paperwork</h3>
            <p className="muted text-xs">A checklist only. It does not say whether an insurer will accept a claim.</p>
            <ul className="text-sm">{bill.checklist.map((c) => <li key={c.item}>{c.done ? "✓" : "✗ missing:"} {c.item}</li>)}</ul>
          </div>
        </section>
      )}
    </Page>
  );
}
