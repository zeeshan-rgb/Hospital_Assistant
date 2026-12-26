"use client";
import { useState } from "react";
import { useFeedback } from "@/components/feedback";
import { api, useApi } from "@/lib/api";
import { recognizer } from "@/lib/voice";

type Note = { transcript: string; notes: string; patient_summary: string; origin: string; status: string; warning?: string };

/** Transcript, then a proposed note, then the doctor's approval into the unsigned draft. */
export function Scribe({ appointmentId, onApproved }: { appointmentId: number; onApproved: () => Promise<unknown> }) {
  const base = `/doctor/appointments/${appointmentId}/scribe`;
  const state = useApi<{ consent: boolean; note: Note | null; sample: string }>(base);
  const [transcript, setTranscript] = useState<string>();
  const [edited, setEdited] = useState<Note>();
  const [busy, setBusy] = useState(false);
  const { attempt, toast, confirm } = useFeedback();
  if (!state.data) return null;
  const { consent, sample } = state.data;
  const note = edited ?? state.data.note;
  const text = transcript ?? state.data.note?.transcript ?? "";

  async function make(use_ai: boolean) {
    setBusy(true);
    await attempt(async () => {
      const next = await api<Note>(base, "POST", { transcript: text, use_ai });
      setEdited(next);
      if (next.warning) toast(next.warning, true);
    });
    setBusy(false);
  }
  async function approve() {
    if (!(await confirm({ title: "Put this into the consultation draft?", body: "It replaces the draft note. Nothing is signed until you approve the consultation.", action: "Use as draft" }))) return;
    if (await attempt(() => api(`${base}/approve`, "POST", { notes: note!.notes, patient_summary: note!.patient_summary }), "Copied to the draft.")) {
      setEdited(undefined);
      await state.reload();
      await onApproved();
    }
  }
  function dictate() {
    const mic = recognizer();
    if (!mic) return toast("Dictation is not available in this browser. Type the words instead.", true);
    mic.lang = "en-IN";
    mic.onresult = (e) => setTranscript(`${text}${text ? "\n" : ""}${e.results[0][0].transcript}`);
    mic.onerror = () => toast("Nothing was heard.", true);
    mic.onend = () => undefined;
    mic.start();
  }

  return (
    <details className="card">
      <summary className="cursor-pointer font-semibold">Scribe: from transcript to note</summary>
      {!consent ? <p className="muted mt-3">The patient has not agreed to transcription. They can allow it under Profile &amp; privacy.</p> : (
        <div className="mt-3 space-y-3">
          <label className="block text-sm">Transcript (start each line with Doctor: or Patient:)
            <textarea className="input mt-1" rows={7} maxLength={8000} value={text} onChange={(e) => setTranscript(e.target.value)} /></label>
          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn-light" onClick={() => setTranscript(sample)}>Use the made-up sample</button>
            <button type="button" className="btn-light" onClick={dictate}>Dictate a line</button>
            <button type="button" className="btn-light" disabled={busy || text.trim().length < 10} onClick={() => make(false)}>Sort into a note</button>
            <button type="button" className="btn-light !text-ai" disabled={busy || text.trim().length < 10} onClick={() => make(true)}>Draft with AI</button>
          </div>
          {note && note.status === "draft" && (
            <div className="space-y-2 rounded-xl border border-line p-3">
              <p className="text-sm font-medium">Proposed note — not in the record</p>
              <textarea aria-label="Proposed note" className="input font-mono !text-[13px]" rows={10} maxLength={5000} value={note.notes} onChange={(e) => setEdited({ ...note, notes: e.target.value })} />
              <textarea aria-label="Proposed patient summary" className="input" rows={2} maxLength={2000} placeholder="Summary for the patient" value={note.patient_summary} onChange={(e) => setEdited({ ...note, patient_summary: e.target.value })} />
              <div className="flex gap-2">
                <button type="button" className="btn" disabled={!note.notes.trim()} onClick={approve}>Approve into draft</button>
                <button type="button" className="btn-light" onClick={async () => { await attempt(() => api(base, "DELETE"), "Discarded."); setEdited(undefined); setTranscript(""); await state.reload(); }}>Discard</button>
              </div>
            </div>
          )}
          {note?.status === "approved" && <p className="muted">Approved into the consultation draft.</p>}
        </div>
      )}
    </details>
  );
}
