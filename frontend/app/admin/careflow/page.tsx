"use client";
import { Download, Play } from "lucide-react";
import Link from "next/link";
import { FormEvent, useState } from "react";
import { ErrorNote, Page } from "@/components/ui";
import { api } from "@/lib/api";
import { saveFile, toCsv } from "@/lib/download";

const FIELDS = [
  ["doctors", "Doctors", 1, 20, 1], ["session_hours", "Session length (hours)", 1, 12, 1], ["slot_minutes", "Booking slot (minutes)", 5, 60, 1],
  ["consult_minutes", "Average consultation (minutes)", 3, 90, 1], ["no_show_rate", "No-shows (%)", 0, 60, 1],
  ["walk_ins_per_hour", "Walk-ins per hour", 0, 30, 0.5], ["arrival_spread_minutes", "Arrival early or late (minutes)", 0, 30, 1],
] as const;
type Key = (typeof FIELDS)[number][0];
type Scenario = Record<Key, number>;
type Figure = { mean: number; low: number; high: number };
type Result = { figures: Record<string, Figure>; queue: { minute: number; waiting: number }[] };
type Run = { runs: number; seed: number; results: Result[]; inputs: Scenario[] };

const START: Scenario = { doctors: 2, session_hours: 4, slot_minutes: 15, consult_minutes: 12, no_show_rate: 10, walk_ins_per_hour: 2, arrival_spread_minutes: 8 };
const OUTPUTS = [
  ["seen", "Patients seen", ""], ["wait_mean", "Average wait", " min"], ["wait_p90", "Wait that 9 in 10 are within", " min"],
  ["queue_max", "Longest queue", ""], ["utilization", "Doctor time in consultation", "%"], ["overtime", "Overtime", " min"],
] as const;
const NAMES = ["Scenario A", "Scenario B"];
const show = (key: string, value: number) => Math.round((key === "utilization" ? value * 100 : value) * 10) / 10;

export default function CareFlow() {
  const [inputs, setInputs] = useState<Scenario[]>([START, { ...START, doctors: 3 }]);
  const [runs, setRuns] = useState(100);
  const [seed, setSeed] = useState(1);
  const [done, setDone] = useState<Run>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      const scenarios = inputs.map((s) => ({ ...s, no_show_rate: s.no_show_rate / 100 }));
      const reply = await api<Omit<Run, "inputs">>("/admin/careflow/simulate", "POST", { scenarios, runs, seed });
      setDone({ ...reply, inputs });
    } catch (err) { setError((err as Error).message); }
    setBusy(false);
  }

  function exportCsv(r: Run) {
    saveFile("careflow-simulation.csv", toCsv([
      ["SIMULATION with invented patients, not a prediction"], ["Runs", r.runs], ["Seed", r.seed], [],
      ["Input", ...NAMES], ...FIELDS.map(([key, label]) => [label, ...r.inputs.map((s) => s[key])]), [],
      ["Result", ...NAMES.flatMap((n) => [`${n} average`, `${n} low`, `${n} high`])],
      ...OUTPUTS.map(([key, label]) => [label, ...r.results.flatMap((x) => [show(key, x.figures[key].mean), show(key, x.figures[key].low), show(key, x.figures[key].high)])]),
    ]), "text/csv");
  }

  const peak = Math.max(1, ...(done?.results.flatMap((r) => r.queue.map((q) => q.waiting)) ?? []));

  return (
    <Page title="CareFlow Simulation Lab" hint="Compare two ways of running a clinic session. Each doctor brings their own booked patients, so adding a doctor also adds patients.">
      <p className="rounded-lg bg-warning-soft px-4 py-3 text-sm font-medium text-warning-ink">
        Simulation only. Every patient here is invented, no hospital records are used, and the results are not a prediction.{" "}
        <Link className="underline" href="/admin/careflow/method">How the model works</Link>
      </p>
      <form onSubmit={run} className="space-y-4">
        <div className="grid gap-4 md:grid-cols-2">
          {inputs.map((scenario, i) => (
            <fieldset key={i} className="card min-w-0">
              <legend className="sr-only">{NAMES[i]}</legend>
              <h2 className="mb-3" aria-hidden>{NAMES[i]}</h2>
              <div className="grid gap-3 sm:grid-cols-2">
                {FIELDS.map(([key, label, min, max, step]) => (
                  <label key={key} className="text-sm">{label}
                    <input type="number" className="input mt-1" required min={min} max={max} step={step} value={Number.isNaN(scenario[key]) ? "" : scenario[key]}
                      onChange={(e) => setInputs((all) => all.map((s, n) => (n === i ? { ...s, [key]: e.target.valueAsNumber } : s)))} />
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
        </div>
        <div className="flex flex-wrap items-end gap-3">
          <label className="text-sm">Repeats<input type="number" className="input mt-1 block !w-28" required min={10} max={200} value={Number.isNaN(runs) ? "" : runs} onChange={(e) => setRuns(e.target.valueAsNumber)} /></label>
          <label className="text-sm">Random seed<input type="number" className="input mt-1 block !w-28" required min={0} max={1000000} value={Number.isNaN(seed) ? "" : seed} onChange={(e) => setSeed(e.target.valueAsNumber)} /></label>
          <button className="btn" disabled={busy}><Play className="size-4" />{busy ? "Simulating…" : "Run simulation"}</button>
          {done && <button type="button" className="btn-light" onClick={() => exportCsv(done)}><Download className="size-4" />Export CSV</button>}
        </div>
      </form>
      <ErrorNote message={error} />

      {done && (<div className="space-y-4" aria-live="polite">
        <section className="card">
          <h2 className="mb-2">Results</h2>
          <p className="muted mb-2">Average of {done.runs} simulated sessions, seed {done.seed}. In brackets: the middle 80% of sessions.</p>
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Simulation results">
            <table><thead><tr><th scope="col">Measure</th>{NAMES.map((n) => <th key={n} scope="col">{n}</th>)}</tr></thead>
              <tbody>{OUTPUTS.map(([key, label, unit]) => (
                <tr key={key}><th scope="row">{label}</th>
                  {done.results.map((r, i) => { const f = r.figures[key]; return (
                    <td key={i}><b>{show(key, f.mean)}{unit}</b> <span className="muted">({show(key, f.low)}–{show(key, f.high)})</span></td>
                  ); })}
                </tr>
              ))}</tbody>
            </table>
          </div>
        </section>
        <div className="grid gap-4 md:grid-cols-2">
          {done.results.map((r, i) => (
            <figure key={i} className="card min-w-0">
              <h2>{NAMES[i]}: people waiting</h2>
              <p className="muted mb-2">Average at each quarter hour. Top of chart: {Math.ceil(peak * 10) / 10} people, same for both.</p>
              <div className="flex h-32 items-end gap-0.5 border-b border-line" role="img" aria-label={`Queue length over the session in ${NAMES[i]}, highest average ${Math.max(...r.queue.map((q) => q.waiting))}`}>
                {r.queue.map((q) => (
                  <span key={q.minute} title={`Minute ${q.minute}: ${q.waiting} waiting`} className="flex h-full flex-1 items-end hover:bg-subtle">
                    <span className="w-full rounded-t bg-accent" style={{ height: `${(q.waiting / peak) * 100}%` }} />
                  </span>
                ))}
              </div>
              <figcaption className="muted mt-1 flex justify-between"><span>Start</span><span>{r.queue[r.queue.length - 1].minute} min</span></figcaption>
            </figure>
          ))}
        </div>
      </div>)}
    </Page>
  );
}
