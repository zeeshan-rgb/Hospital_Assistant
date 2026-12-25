"use client";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { Observations } from "@/components/Observations";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { api, useApi, useRefresh } from "@/lib/api";
import type { Observation } from "@/lib/types";

type Visit = { visit_id: number; token: string; stage: string; patient: string; age: number | null; gender: string | null; doctor: string; reason: string };
type Detail = Visit & { observations: Observation[] };

const FIELDS = [["systolic", "Systolic (mmHg)", 1], ["diastolic", "Diastolic (mmHg)", 1], ["pulse", "Pulse (/min)", 1],
  ["temperature_c", "Temperature (°C)", 0.1], ["spo2", "SpO₂ (%)", 1], ["weight_kg", "Weight (kg)", 0.1], ["height_cm", "Height (cm)", 0.1]] as const;

export function Intake() {
  const queue = useApi<Visit[]>("/nursing/queue");
  const [chosen, setChosen] = useState<number>();
  const detail = useApi<Detail>(chosen ? `/nursing/visits/${chosen}` : null);
  const [correcting, setCorrecting] = useState<Observation>();
  const { attempt } = useFeedback();
  useRefresh(queue.reload);

  const act = async (run: () => Promise<unknown>, success?: string) => {
    const ok = await attempt(run, success);
    await Promise.all([queue.reload(), detail.reload()]);
    return ok;
  };
  async function record(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const filled = Object.fromEntries([...new FormData(form)].filter(([, v]) => v !== "").map(([k, v]) => [k, k === "note" ? v : Number(v)]));
    if (await act(() => api(`/nursing/visits/${chosen}/observations`, "POST", { ...filled, replaces_id: correcting?.id ?? null }), "Recorded.")) {
      form.reset();
      setCorrecting(undefined);
    }
  }

  return (
    <Page title="Intake" hint="Patients who have checked in today, in token order.">
      <section className="card" aria-label="Intake queue">
        <Load {...queue}>{(rows) => rows.length === 0 ? <Empty>Nobody is waiting for intake.</Empty> : (
          <ul className="divide-y divide-line text-sm">{rows.map((v) => (
            <li key={v.visit_id} className="flex flex-wrap items-center gap-3 py-2">
              <b>{v.token}</b><span className="font-medium">{v.patient}</span>
              <span className="muted">{[v.age !== null && `${v.age} years`, v.gender, v.doctor].filter(Boolean).join(" · ")}</span>
              <Badge value={v.stage} />
              <span className="ml-auto">{v.stage === "checked_in"
                ? <button className="btn" onClick={async () => { if (await act(() => api(`/nursing/visits/${v.visit_id}/start`, "POST"))) setChosen(v.visit_id); }}>Start intake</button>
                : <button className="btn-light" aria-pressed={chosen === v.visit_id} onClick={() => { setChosen(v.visit_id); setCorrecting(undefined); }}>Open</button>}</span>
            </li>
          ))}</ul>
        )}</Load>
      </section>
      {chosen && detail.data?.stage === "intake" && (
        <div>
          <form onSubmit={record} key={correcting?.id ?? "new"} className="card mb-4 space-y-3" aria-label="Record observations">
            <h2>{correcting ? "Correct an entry" : "Observations"} · {detail.data.token} {detail.data.patient}</h2>
            <p className="muted">Reason for visit: {detail.data.reason || "not given"}</p>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {FIELDS.map(([name, label, step]) => (
                <label key={name} className="text-sm">{label}<input className="input mt-1" name={name} type="number" step={step} inputMode="decimal" defaultValue={correcting?.[name] ?? ""} /></label>
              ))}
            </div>
            <label className="block text-sm">Note<textarea className="input mt-1" name="note" maxLength={500} rows={2} defaultValue={correcting?.note ?? ""} /></label>
            <div className="flex flex-wrap gap-2">
              <button className="btn">{correcting ? "Save correction" : "Record"}</button>
              {correcting && <button type="button" className="btn-light" onClick={() => setCorrecting(undefined)}>Cancel correction</button>}
              <button type="button" className="btn-light ml-auto" onClick={async () => { if (await act(() => api(`/nursing/visits/${chosen}/ready`, "POST"), "Sent to the waiting room.")) setChosen(undefined); }}>Send to waiting room</button>
            </div>
          </form>
          <Observations entries={detail.data.observations} onCorrect={setCorrecting} />
        </div>
      )}
    </Page>
  );
}
