"use client";
import { FormEvent } from "react";
import { useFeedback } from "@/components/feedback";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { api, useApi, useRefresh } from "@/lib/api";

type Order = { id: number; test: string; status: string; note: string; sample_code: string | null; doctor: string; patient: string; number: string; age: number | null; gender: string | null; measures: { name: string; unit: string; range: string; value: string }[]; comment: string; entered_by: string | null; verified_by: string | null };

export function Laboratory() {
  const orders = useApi<Order[]>("/lab/orders");
  const { confirm, attempt } = useFeedback();
  useRefresh(orders.reload, 15);

  async function act(id: number, step: string, success: string, body?: unknown) {
    await attempt(() => api(`/lab/orders/${id}/${step}`, "POST", body), success);
    await orders.reload();
  }
  async function enter(e: FormEvent<HTMLFormElement>, o: Order) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const values = Object.fromEntries(o.measures.map((m) => [m.name, String(data.get(m.name) ?? "")]));
    await act(o.id, "results", "Values saved. They still need verification.", { values, comment: data.get("comment") });
  }
  async function verify(o: Order) {
    if (await confirm({ title: `Verify ${o.test} for ${o.patient}?`, body: "The patient and the doctor will see it. It cannot be changed afterwards.", action: "Verify" }))
      await act(o.id, "verify", "Verified and released.");
  }

  return (
    <Page title="Laboratory" hint="Collect the sample, enter the values, then check them before release.">
      <Load {...orders}>{(rows) => rows.length === 0 ? <section className="card"><Empty>No tests to work on.</Empty></section> : rows.map((o) => (
        <section key={o.id} className="card space-y-3" aria-label={`${o.test} for ${o.patient}`}>
          <p className="flex flex-wrap items-center gap-2"><b>{o.test}</b><Badge value={o.status} />
            <span className="muted">{[o.patient, o.number, o.age !== null && `${o.age} years`, o.gender, o.doctor, o.sample_code].filter(Boolean).join(" · ")}</span></p>
          {o.note && <p className="text-sm">Doctor&apos;s note: {o.note}</p>}
          {o.status === "ordered" && <button className="btn" onClick={() => act(o.id, "collect", "Sample collected.")}>Collect sample</button>}
          {o.status === "collected" && (
            <form onSubmit={(e) => enter(e, o)} className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-3">{o.measures.map((m) => (
                <label key={m.name} className="text-sm">{m.name} ({m.unit})<input className="input mt-1" name={m.name} defaultValue={m.value} maxLength={40} /></label>
              ))}</div>
              <label className="block text-sm">Comment (optional)<input className="input mt-1" name="comment" defaultValue={o.comment} maxLength={500} /></label>
              <button className="btn">Save values</button>
            </form>
          )}
          {(o.status === "entered" || o.status === "verified") && (
            <ul className="text-sm">{o.measures.filter((m) => m.value).map((m) => <li key={m.name}>{m.name}: <b>{m.value}</b> {m.unit} <span className="muted">(range {m.range})</span></li>)}</ul>
          )}
          {o.status === "entered" && (
            <div className="flex flex-wrap items-center gap-2">
              <button className="btn" onClick={() => verify(o)}>Verify and release</button>
              <button className="btn-light" onClick={() => act(o.id, "return", "Sent back for entry.")}>Send back</button>
              <span className="muted">Entered by {o.entered_by}</span>
            </div>
          )}
          {o.status === "verified" && <p className="muted">Verified by {o.verified_by}</p>}
        </section>
      ))}</Load>
    </Page>
  );
}
