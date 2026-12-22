"use client";
import { FormEvent, useEffect, useState } from "react";
import { ErrorNote, Load, Note, Page } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import type { Department, Doctor } from "@/lib/types";

type Window = { weekday: number; start_time: string; end_time: string; slot_minutes: number };
const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export default function Schedule() {
  const profile = useApi<Doctor>("/doctor/profile");
  const departments = useApi<Department[]>("/departments");
  const saved = useApi<Window[]>("/doctor/availability");
  const [windows, setWindows] = useState<Window[]>([]);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");

  useEffect(() => { if (saved.data) setWindows(saved.data.map((w) => ({ ...w, start_time: w.start_time.slice(0, 5), end_time: w.end_time.slice(0, 5) }))); }, [saved.data]);

  async function act(run: () => Promise<unknown>, message: string) {
    setError(""); setDone("");
    try { await run(); setDone(message); } catch (e) { setError((e as Error).message); }
  }
  const change = (i: number, patch: Partial<Window>) => setWindows(windows.map((w, n) => (n === i ? { ...w, ...patch } : w)));

  function saveProfile(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget));
    void act(() => api("/doctor/profile", "PUT", { ...f, department_id: f.department_id ? Number(f.department_id) : null }), "Profile saved.");
  }

  return (
    <Page title="Schedule & profile">
      <ErrorNote message={error} />{done && <Note>{done}</Note>}
      <section className="card space-y-3">
        <h2>Weekly availability</h2>
        {windows.map((w, i) => (
          <div key={i} className="flex flex-wrap items-center gap-2">
            <select aria-label="Day" className="input !w-36" value={w.weekday} onChange={(e) => change(i, { weekday: Number(e.target.value) })}>{DAYS.map((d, n) => <option key={d} value={n}>{d}</option>)}</select>
            <input aria-label="Start" type="time" className="input !w-32" value={w.start_time} onChange={(e) => change(i, { start_time: e.target.value })} />
            <input aria-label="End" type="time" className="input !w-32" value={w.end_time} onChange={(e) => change(i, { end_time: e.target.value })} />
            <input aria-label="Minutes per appointment" type="number" min={5} max={120} className="input !w-20" value={w.slot_minutes} onChange={(e) => change(i, { slot_minutes: Number(e.target.value) })} />
            <button className="btn-light" onClick={() => setWindows(windows.filter((_, n) => n !== i))}>Remove</button>
          </div>
        ))}
        <div className="flex gap-2">
          <button className="btn-light" onClick={() => setWindows([...windows, { weekday: 0, start_time: "09:00", end_time: "13:00", slot_minutes: 20 }])}>Add time window</button>
          <button className="btn" onClick={() => act(() => api("/doctor/availability", "PUT", windows), "Schedule saved.")}>Save schedule</button>
        </div>
      </section>
      <section className="card">
        <Load {...profile}>{(p) => departments.data && (
          <form onSubmit={saveProfile} className="space-y-3">
            <h2>Profile</h2>
            <input aria-label="Specialization" name="specialization" className="input" defaultValue={p.specialization} placeholder="Specialization" />
            <select aria-label="Department" name="department_id" className="input" defaultValue={p.department_id ?? ""}><option value="">No department</option>{departments.data.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select>
            <textarea aria-label="About you" name="bio" className="input" rows={3} maxLength={600} defaultValue={p.bio} placeholder="About you" />
            <button className="btn">Save profile</button>
          </form>
        )}</Load>
      </section>
    </Page>
  );
}
