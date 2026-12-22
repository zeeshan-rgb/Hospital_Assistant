"use client";
import { useParams } from "next/navigation";
import { FormEvent, useState } from "react";
import { ResultsTable } from "@/components/ResultsTable";
import { Badge, Empty, ErrorNote, Load, Note, Page } from "@/components/ui";
import { api, today, useApi, when } from "@/lib/api";
import type { Appointment, Consultation, MedicalRecord } from "@/lib/types";

type History = { name: string; date_of_birth: string | null; gender: string | null; appointments: Appointment[]; consultations: Consultation[]; records_shared: boolean; records: MedicalRecord[]; handovers: { id: number; summary: string; created_at: string }[] };

export default function PatientHistory() {
  const { id } = useParams<{ id: string }>();
  const history = useApi<History>(`/doctor/patients/${id}`);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");

  async function consult(e: FormEvent<HTMLFormElement>, appointment: number) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>;
    const prescriptions = f.medication ? [{
      medication: f.medication, dosage: f.dosage, instructions: f.instructions, start_date: f.start_date,
      end_date: f.end_date, times: f.times.split(",").map((t) => t.trim()).filter(Boolean),
    }] : [];
    setError("");
    try {
      await api(`/doctor/appointments/${appointment}/consultation`, "POST", { notes: f.notes, patient_summary: f.patient_summary, prescriptions });
      setDone("Consultation saved."); await history.reload();
    } catch (err) { setError((err as Error).message); }
  }

  return (
    <Load {...history}>{(h) => {
      const open = h.appointments.filter((a) => a.status === "booked");
      return (
        <Page title={h.name} hint={[h.gender, h.date_of_birth && `born ${h.date_of_birth}`].filter(Boolean).join(" · ")}>
          <ErrorNote message={error} />{done && <Note>{done}</Note>}
          {h.handovers.length > 0 && <section className="card"><h2 className="mb-2">Shared by the patient</h2>{h.handovers.map((x) => <p key={x.id} className="whitespace-pre-wrap text-sm">{x.summary}<span className="muted block">{when(x.created_at)}</span></p>)}</section>}
          {open.map((a) => (
            <form key={a.id} onSubmit={(e) => consult(e, a.id)} className="card space-y-3">
              <h2>Consultation · {when(a.starts_at)}</h2>
              <p className="muted">Reason: {a.reason || "not given"}</p>
              <textarea name="notes" aria-label="Clinical notes" className="input" rows={3} required placeholder="Clinical notes (only doctors see these)" />
              <textarea name="patient_summary" aria-label="Summary for the patient" className="input" rows={2} placeholder="Summary for the patient" />
              <fieldset className="grid gap-2 sm:grid-cols-3">
                <legend className="label">Prescription (optional)</legend>
                <input name="medication" aria-label="Medication" className="input" placeholder="Medication" />
                <input name="dosage" aria-label="Dosage" className="input" placeholder="Dosage" />
                <input name="times" aria-label="Reminder times" className="input" placeholder="Times, e.g. 08:00, 20:00" />
                <label className="muted">From<input name="start_date" type="date" className="input" defaultValue={today()} /></label>
                <label className="muted">To<input name="end_date" type="date" className="input" defaultValue={today()} /></label>
                <input name="instructions" aria-label="Instructions" className="input self-end" placeholder="Instructions" />
              </fieldset>
              <button className="btn">Save consultation</button>
            </form>
          ))}
          <section className="card space-y-2">
            <h2>Appointments</h2>
            {h.appointments.map((a) => <p key={a.id} className="text-sm">{when(a.starts_at)} <Badge value={a.status} /></p>)}
          </section>
          <section className="card space-y-3">
            <h2>Previous consultations</h2>
            {h.consultations.length === 0 ? <Empty>None.</Empty> : h.consultations.map((c) => <div key={c.id} className="text-sm"><b>{when(c.date)}</b><p>{c.notes}</p>{c.prescriptions.map((p) => <p key={p.id} className="muted">{p.medication}, {p.dosage}</p>)}</div>)}
          </section>
          <section className="card space-y-4">
            <h2>Medical reports</h2>
            {!h.records_shared ? <Empty>The patient has not shared reports with you.</Empty> : h.records.length === 0 ? <Empty>No reports.</Empty>
              : h.records.map((r) => <div key={r.id}><a className="text-accent-ink underline" href={`/api/records/${r.id}/file`} target="_blank" rel="noreferrer">{r.title}</a><ResultsTable record={r} /></div>)}
          </section>
        </Page>
      );
    }}</Load>
  );
}
