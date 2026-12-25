"use client";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { Empty, Load, Note, Page } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";

type Saved = { id: number; name: string; created_at: string; engine: string };
type Table = { title: string; header: string[]; rows: string[][] };
type Run = Saved & { notice: string; assumptions: Record<string, number>; tables: Table[] };

const STAFF = [["clerks", "Registration clerks"], ["nurses", "Nurses"], ["doctors", "Doctors"], ["technicians", "Laboratory technicians"], ["pharmacists", "Pharmacists"], ["beds", "Beds"]] as const;
const DEMAND = [["hours", "Hours open", 8], ["arrivals_per_hour", "Arrivals per hour", 12], ["lab_share", "Share needing a test (0 to 1)", 0.3], ["pharmacy_share", "Share needing medicine (0 to 1)", 0.6], ["admit_share", "Share admitted (0 to 1)", 0.05]] as const;
const TIMES = [["register_minutes", "Registration minutes", 5], ["intake_minutes", "Intake minutes", 8], ["consult_minutes", "Consultation minutes", 12], ["lab_minutes", "Laboratory minutes", 15], ["pharmacy_minutes", "Pharmacy minutes", 5], ["bed_hours", "Hours in a bed", 24], ["runs", "Repeats (5 to 50)", 20], ["seed", "Seed", 1]] as const;
const DEFAULT_STAFF: Record<string, number> = { clerks: 2, nurses: 2, doctors: 3, technicians: 1, pharmacists: 1, beds: 6 };

function Tables({ run }: { run: Run }) {
  return (
    <section className="card min-w-0 space-y-4" aria-label={`Result: ${run.name}`}>
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="mr-auto">{run.name}</h2>
        <a className="btn-light" href={`/api/admin/twin/${run.id}/export.csv`}>CSV</a>
        <a className="btn-light" href={`/api/admin/twin/${run.id}/export.pdf`}>PDF</a>
      </div>
      <p className="muted">{run.notice}</p>
      {run.tables.map((table) => {
        const body = (
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={table.title}><table>
            <thead><tr>{table.header.map((h) => <th key={h}>{h}</th>)}</tr></thead>
            <tbody>{table.rows.map((row) => <tr key={row[0]}>{row.map((cell, i) => <td key={i}>{cell}</td>)}</tr>)}</tbody>
          </table></div>
        );
        return table.title === "Assumptions"
          ? <details key={table.title}><summary className="cursor-pointer font-medium">{table.title}</summary>{body}</details>
          : <div key={table.title}><h3 className="font-medium">{table.title}</h3>{body}</div>;
      })}
    </section>
  );
}

export default function Twin() {
  const saved = useApi<Saved[]>("/admin/twin");
  const [shown, setShown] = useState<Run[]>([]);  // the latest two, for comparison
  const [busy, setBusy] = useState(false);
  const { attempt, toast } = useFeedback();
  const show = (run: Run) => setShown((now) => [run, ...now.filter((r) => r.id !== run.id)].slice(0, 2));

  async function run(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const { name, ...rest } = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>;
    setBusy(true);
    await attempt(async () => show(await api<Run>("/admin/twin", "POST", { name, assumptions: Object.fromEntries(Object.entries(rest).map(([k, v]) => [k, Number(v)])) })), "Experiment saved.");
    setBusy(false);
    await saved.reload();
  }
  async function repeat(id: number) {
    await attempt(async () => {
      const again = await api<{ identical: boolean }>(`/admin/twin/${id}/repeat`, "POST");
      toast(again.identical ? "Repeated: the result is identical." : "Repeated: the result differs from the saved one.", !again.identical);
    });
  }

  return (
    <Page title="Digital twin" hint="A simulated hospital day, from registration to a bed.">
      <Note>Every figure here is simulated from the assumptions you type. It reads no patient records and does not predict a real hospital.</Note>
      <form onSubmit={run} className="card space-y-4" aria-label="New experiment">
        <label className="block text-sm">Name<input className="input mt-1 sm:!w-96" name="name" required maxLength={120} placeholder="For example: one more technician" /></label>
        {[["Staff and beds", STAFF.map(([k, l]) => [k, l, DEFAULT_STAFF[k]] as const)], ["Demand", DEMAND], ["Times and repeats", TIMES]].map(([legend, fields]) => (
          <fieldset key={legend as string} className="grid gap-3 sm:grid-cols-4"><legend className="label">{legend as string}</legend>
            {(fields as readonly (readonly [string, string, number])[]).map(([key, label, value]) => (
              <label key={key} className="text-sm">{label}<input className="input mt-1" name={key} type="number" step="any" min={0} defaultValue={value} required /></label>
            ))}
          </fieldset>
        ))}
        <button className="btn" disabled={busy}>{busy ? "Simulating…" : "Run and save"}</button>
      </form>
      <section className="card" aria-label="Saved experiments">
        <h2 className="mb-2">Saved experiments</h2>
        <Load {...saved}>{(rows) => rows.length === 0 ? <Empty>None yet.</Empty> : (
          <ul className="divide-y divide-line text-sm">{rows.map((r) => (
            <li key={r.id} className="flex flex-wrap items-center gap-2 py-2">
              <span className="font-medium">{r.name}</span><span className="muted">{when(r.created_at)}</span>
              <span className="ml-auto flex gap-2">
                <button className="btn-light" onClick={() => attempt(async () => show(await api<Run>(`/admin/twin/${r.id}`)))}>Open</button>
                <button className="btn-light" onClick={() => repeat(r.id)}>Repeat</button>
              </span>
            </li>
          ))}</ul>
        )}</Load>
      </section>
      {shown.length > 0 && <div className={shown.length > 1 ? "grid gap-4 xl:grid-cols-2" : ""}>{shown.map((r) => <Tables key={r.id} run={r} />)}</div>}
    </Page>
  );
}
