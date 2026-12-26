"use client";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";

type Field = { name: string; label: string; type: string; options: string[] };
type Register = { kind: string; label: string; group: string; patient: boolean; can_create: boolean; fields: Field[] };
type Entry = { id: number; status: string; created_at: string; patient: string | null; fields: { label: string; value: string | number }[]; moves: string[]; history: { status: string; note: string; at: string; by: string }[] };

const VERB: Record<string, string> = { issued: "Issue", revoked: "Revoke", contacted: "Mark contacted", closed: "Close", active: "Record a review", in_progress: "Start", completed: "Complete", cancelled: "Cancel", discarded: "Discard", dispatched: "Dispatch", under_review: "Start review", out_of_service: "Take out of service", in_service: "Return to service", retired: "Retire", approved: "Approve", rejected: "Reject", received: "Mark received", destroyed: "Mark destroyed", acknowledged: "Acknowledge", reviewed: "Mark reviewed", open: "Open" };

function Entries({ register }: { register: Register }) {
  const entries = useApi<Entry[]>(`/registers/${register.kind}`);
  const patients = useApi<{ id: number; name: string }[]>(register.patient && register.can_create ? "/registers/patients" : null);
  const { attempt, confirm } = useFeedback();

  async function add(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const { patient_id, ...data } = Object.fromEntries(new FormData(form)) as Record<string, string>;
    if (await attempt(() => api(`/registers/${register.kind}`, "POST", { patient_id: patient_id ? Number(patient_id) : null, data }), "Recorded.")) {
      form.reset();
      await entries.reload();
    }
  }
  async function move(entry: Entry, status: string, note: string) {
    if (!(await confirm({ title: `${VERB[status] ?? status}?`, body: "This is kept in the history of the entry.", action: "Confirm" }))) return;
    await attempt(() => api(`/registers/items/${entry.id}/move`, "POST", { status, note }), "Updated.");
    await entries.reload();
  }

  return (
    <div className="space-y-4">
      {register.can_create && (
        <form onSubmit={add} className="card grid gap-3 sm:grid-cols-2" aria-label={`New ${register.label}`}>
          <h2 className="sm:col-span-2">New entry</h2>
          {register.patient && (
            <label className="text-sm">Patient<select name="patient_id" className="input mt-1" required defaultValue="">
              <option value="" disabled>Choose</option>{patients.data?.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
          )}
          {register.fields.map((f) => (
            <label key={f.name} className={`text-sm ${f.type === "textarea" ? "sm:col-span-2" : ""}`}>{f.label}
              {f.type === "textarea" ? <textarea name={f.name} className="input mt-1" rows={3} maxLength={2000} required />
                : f.type === "select" ? <select name={f.name} className="input mt-1" required>{f.options.map((o) => <option key={o}>{o}</option>)}</select>
                  : <input name={f.name} type={f.type} className="input mt-1" required maxLength={200} min={f.type === "number" ? 1 : undefined} />}
            </label>
          ))}
          <div className="sm:col-span-2"><button className="btn">Add</button></div>
        </form>
      )}
      <section className="card" aria-label={register.label}>
        <h2 className="mb-2">{register.label}</h2>
        <Load {...entries}>{(rows) => rows.length === 0 ? <Empty>Nothing recorded yet.</Empty> : (
          <ul className="divide-y divide-line text-sm">{rows.map((r) => (
            <li key={r.id} className="space-y-1 py-3">
              <p><Badge value={r.status} />{r.patient && <b className="ml-2">{r.patient}</b>}<span className="muted ml-2">{when(r.created_at)}</span></p>
              <dl className="grid gap-x-3 sm:grid-cols-[auto_1fr]">{r.fields.map((f) => (
                <div key={f.label} className="contents"><dt className="muted">{f.label}</dt><dd className="whitespace-pre-wrap">{String(f.value).replace("T", " ")}</dd></div>
              ))}</dl>
              {r.history.length > 1 && <p className="muted">{r.history.map((h) => `${h.status.replace("_", " ")} by ${h.by ?? "removed account"}${h.note ? `: ${h.note}` : ""}`).join(" → ")}</p>}
              {r.moves.length > 0 && (
                <form className="flex flex-wrap items-center gap-2" onSubmit={(e) => {
                  e.preventDefault();
                  const status = (e.nativeEvent as SubmitEvent).submitter!.getAttribute("value")!;
                  void move(r, status, String(new FormData(e.currentTarget).get("note") ?? ""));
                }}>
                  <input name="note" aria-label="Note" className="input !w-64" placeholder="Note (needed to close an incident)" maxLength={500} />
                  {r.moves.map((m) => <button key={m} value={m} className="btn-light">{VERB[m] ?? m}</button>)}
                </form>
              )}
            </li>
          ))}</ul>
        )}</Load>
      </section>
    </div>
  );
}

export function Registers() {
  const registers = useApi<Register[]>("/registers");
  const [kind, setKind] = useState("");
  return (
    <Page title="Registers" hint="Smaller hospital records. Every step is kept with who took it.">
      <Load {...registers}>{(list) => {
        const chosen = list.find((r) => r.kind === kind) ?? list[0];
        if (!chosen) return <Empty>No registers for your role.</Empty>;
        return (<>
          <label className="block text-sm">Register
            <select aria-label="Register" className="input mt-1 sm:!w-80" value={chosen.kind} onChange={(e) => setKind(e.target.value)}>
              {[...new Set(list.map((r) => r.group))].map((group) => (
                <optgroup key={group} label={group}>{list.filter((r) => r.group === group).map((r) => <option key={r.kind} value={r.kind}>{r.label}</option>)}</optgroup>
              ))}
            </select></label>
          <Entries key={chosen.kind} register={chosen} />
        </>);
      }}</Load>
    </Page>
  );
}
