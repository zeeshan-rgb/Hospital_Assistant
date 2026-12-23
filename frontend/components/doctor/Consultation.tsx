"use client";
import { Sparkles } from "lucide-react";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { api, today, when } from "@/lib/api";
import type { Draft, Workspace } from "@/lib/types";

/** The note is the doctor's until they approve it; nothing is signed automatically. */
export function Consultation({ space, onSaved }: { space: Workspace; onSaved: () => Promise<unknown> }) {
  const { appointment, draft: stored, ai_blocker } = space;
  const [notes, setNotes] = useState(stored?.notes ?? "");
  const [summary, setSummary] = useState(stored?.patient_summary ?? "");
  const [origin, setOrigin] = useState(stored?.origin ?? "doctor");
  const [dirty, setDirty] = useState(false);
  const [reviewed, setReviewed] = useState(false);
  const [busy, setBusy] = useState("");
  const { confirm, attempt, toast } = useFeedback();
  const base = `/doctor/appointments/${appointment.id}`;

  if (appointment.status === "completed") {
    return (
      <section className="card space-y-2">
        <h2>Consultation saved</h2>
        <p className="muted">This visit is closed. The note below is the approved record.</p>
        <p className="whitespace-pre-wrap text-sm">{stored?.notes ?? "See History for the saved note."}</p>
      </section>
    );
  }

  async function start(use_ai: boolean) {
    if (notes.trim() && !(await confirm({ title: "Replace the current note?", body: "What is in the note now will be overwritten.", action: "Replace" }))) return;
    setBusy(use_ai ? "ai" : "template");
    await attempt(async () => {
      const next = await api<Draft>(`${base}/draft`, "POST", { use_ai });
      setNotes(next.notes); setSummary(next.patient_summary); setOrigin(next.origin); setDirty(false); setReviewed(false);
      if (next.warning) toast(next.warning, true);
    });
    setBusy("");
  }

  async function save() {
    if (await attempt(() => api(`${base}/draft`, "PUT", { notes, patient_summary: summary }), "Draft saved.")) setDirty(false);
  }

  async function approve(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>;
    const prescriptions = f.medication ? [{
      medication: f.medication, dosage: f.dosage, instructions: f.instructions, start_date: f.start_date,
      end_date: f.end_date, times: f.times.split(",").map((t) => t.trim()).filter(Boolean),
    }] : [];
    if (!(await confirm({ title: "Approve and save this consultation?", body: "It becomes part of the record and closes the appointment. The patient sees only the patient summary, follow-up date and prescription.", action: "Approve and save" }))) return;
    setBusy("save");
    if (await attempt(() => api(`${base}/consultation`, "POST", { notes, patient_summary: summary, prescriptions, reviewed, follow_up_on: f.follow_up_on || null }), "Consultation saved.")) await onSaved();
    setBusy("");
  }

  return (
    <form onSubmit={approve} className="card space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="mr-auto">Consultation · {when(appointment.starts_at)}</h2>
        <button type="button" className="btn-light" disabled={!!busy} onClick={() => start(false)}>{busy === "template" ? "Compiling…" : "Start from records"}</button>
        <button type="button" className="btn-light !text-ai" disabled={!!busy || !!ai_blocker} title={ai_blocker || undefined} onClick={() => start(true)}>
          <Sparkles className="size-4" />{busy === "ai" ? "Drafting…" : "Draft with AI"}
        </button>
      </div>
      {ai_blocker && <p className="text-xs text-muted">AI drafting is off: {ai_blocker}</p>}
      {origin === "ai" && <p className="rounded-lg bg-ai-soft px-3 py-2 text-sm text-ai">AI draft awaiting your approval. Check every statement against the records.</p>}
      <div><label className="label" htmlFor="notes">Clinical notes (only doctors see these)</label>
        <textarea id="notes" className="input font-mono !text-[13px]" rows={14} required maxLength={5000} value={notes} onChange={(e) => { setNotes(e.target.value); setDirty(true); }} /></div>
      <div><label className="label" htmlFor="summary">Summary for the patient</label>
        <textarea id="summary" className="input" rows={3} maxLength={2000} value={summary} onChange={(e) => { setSummary(e.target.value); setDirty(true); }} /></div>
      <div><label className="label" htmlFor="follow_up">Follow-up date (optional)</label><input id="follow_up" name="follow_up_on" type="date" min={today()} className="input sm:!w-56" /></div>
      <fieldset className="grid gap-2 sm:grid-cols-3">
        <legend className="label">Prescription (optional)</legend>
        <input name="medication" aria-label="Medication" className="input" placeholder="Medication" />
        <input name="dosage" aria-label="Dosage" className="input" placeholder="Dosage" />
        <input name="times" aria-label="Reminder times" className="input" placeholder="Times, e.g. 08:00, 20:00" />
        <label className="muted">From<input name="start_date" type="date" className="input" defaultValue={today()} /></label>
        <label className="muted">To<input name="end_date" type="date" className="input" defaultValue={today()} /></label>
        <input name="instructions" aria-label="Instructions" className="input self-end" placeholder="Instructions" />
      </fieldset>
      {origin === "ai" && (
        <label className="flex gap-2 text-sm"><input type="checkbox" required checked={reviewed} onChange={(e) => setReviewed(e.target.checked)} />
          I have reviewed this AI-started note and take responsibility for it.</label>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <button type="button" className="btn-light" disabled={!notes.trim() || !!busy} onClick={save}>Save draft</button>
        <button className="btn" disabled={!!busy}>Approve and save</button>
        {dirty && <span className="muted">Unsaved changes</span>}
      </div>
    </form>
  );
}
