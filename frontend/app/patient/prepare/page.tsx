"use client";
import { TriangleAlert } from "lucide-react";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { ErrorNote, Page } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import type { CareMember, Doctor } from "@/lib/types";

type Guidance = { emergency: boolean; message: string; questions_to_prepare: string[]; summary_for_doctor: string; notice: string };

export default function Prepare() {
  const doctors = useApi<Doctor[]>("/doctors");
  const team = useApi<CareMember[]>("/care-team");
  const { confirm, attempt } = useFeedback();
  const [guidance, setGuidance] = useState<Guidance>();
  const [summary, setSummary] = useState("");
  const [doctor, setDoctor] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function review(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget));
    setBusy(true); setError("");
    try {
      const result = await api<Guidance>("/assistant/symptom-guidance", "POST", { ...f, duration_days: Number(f.duration_days) });
      setGuidance(result); setSummary(result.summary_for_doctor);
    } catch (err) { setError((err as Error).message); }
    finally { setBusy(false); }
  }

  async function send(e: FormEvent) {
    e.preventDefault();
    const name = doctors.data?.find((d) => String(d.id) === doctor)?.name;
    if (!(await confirm({ title: `Send this summary to ${name}?`, body: "This doctor will be able to read it. You can withdraw access under Profile & privacy.", action: "Send summary" }))) return;
    if (await attempt(() => api("/handovers", "POST", { doctor_id: Number(doctor), summary }), "Summary sent.")) { setSummary(""); setDoctor(""); }
  }

  const mine = new Set(team.data?.map((m) => m.id));
  const ordered = [...(doctors.data ?? [])].sort((a, b) => Number(mine.has(b.id)) - Number(mine.has(a.id)));

  return (
    <Page title="Prepare for a visit" hint="Write down what you want the doctor to know. This does not diagnose or rate how serious it is. In an emergency call 112 or 108.">
      <ErrorNote message={error} />
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <form onSubmit={review} className="card space-y-3">
          <h2>1. Describe it in your own words</h2>
          <div><label className="label" htmlFor="description">What are you experiencing?</label>
            <textarea id="description" name="description" className="input" rows={4} minLength={3} maxLength={1000} required /></div>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label" htmlFor="duration">For how many days?</label><input id="duration" name="duration_days" type="number" className="input" min={0} max={3650} defaultValue={1} required /></div>
            <div><label className="label" htmlFor="severity">How bad does it feel?</label>
              <select id="severity" name="severity" className="input" defaultValue="mild"><option value="mild">Mild</option><option value="moderate">Moderate</option><option value="severe">Severe</option></select></div>
          </div>
          <div><label className="label" htmlFor="language">Guidance language</label>
            <select id="language" name="language" className="input" defaultValue="en"><option value="en">English</option><option value="hi">Hindi</option><option value="te">Telugu</option></select></div>
          <button className="btn" disabled={busy}>{busy ? "Preparing…" : "Prepare my notes"}</button>
        </form>

        <div className="space-y-4">
          {guidance && (
            <section aria-live="polite" className={`card space-y-2 ${guidance.emergency ? "!border-danger !bg-danger-soft" : ""}`}>
              {guidance.emergency && <h2 className="flex items-center gap-2 text-danger-ink"><TriangleAlert className="size-5" />Get help now</h2>}
              <p className="text-sm">{guidance.message}</p>
              {!guidance.emergency && (
                <>
                  <h2 className="pt-2">Questions to think about</h2>
                  <ul className="list-disc pl-5 text-sm">{guidance.questions_to_prepare.map((q) => <li key={q}>{q}</li>)}</ul>
                </>
              )}
              <p className="muted">{guidance.notice}</p>
            </section>
          )}
          <form onSubmit={send} className="card space-y-3">
            <h2>2. Review and send to a doctor</h2>
            <p className="muted">Edit freely. Nothing is shared until you confirm.</p>
            <textarea aria-label="Summary for the doctor" className="input" rows={7} minLength={5} maxLength={3000} required value={summary} onChange={(e) => setSummary(e.target.value)} />
            <select aria-label="Doctor" className="input" required value={doctor} onChange={(e) => setDoctor(e.target.value)}>
              <option value="" disabled>Choose a doctor</option>
              {ordered.map((d) => <option key={d.id} value={d.id}>{d.name}{mine.has(d.id) ? " (your care team)" : ""}</option>)}
            </select>
            <button className="btn">Send summary</button>
          </form>
        </div>
      </div>
    </Page>
  );
}
