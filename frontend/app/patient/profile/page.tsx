"use client";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { Empty, ErrorNote, Load, Note, Page } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";
import type { Doctor } from "@/lib/types";

type Profile = { full_name: string; email: string; date_of_birth: string | null; gender: string | null; phone: string | null; preferred_language: string };
type Consent = { id: number; doctor: string; purpose: string; granted_at: string; revoked_at: string | null };

export default function ProfilePage() {
  const profile = useApi<Profile>("/profile");
  const consents = useApi<Consent[]>("/consents");
  const doctors = useApi<Doctor[]>("/doctors");
  const router = useRouter();
  const { confirm, attempt } = useFeedback();
  const [error, setError] = useState("");
  const [done, setDone] = useState("");

  async function act(run: () => Promise<unknown>, message: string) {
    setError(""); setDone("");
    try { await run(); setDone(message); await consents.reload(); }
    catch (e) { setError((e as Error).message); }
  }

  function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget));
    void act(() => api("/profile", "PUT", { ...f, date_of_birth: f.date_of_birth || null, gender: f.gender || null, phone: f.phone || null }), "Profile saved.");
  }

  function share(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget));
    const doctor_id = Number(f.doctor_id);
    void act(() => f.summary
      ? api("/handovers", "POST", { doctor_id, summary: f.summary })
      : api("/consents", "POST", { doctor_id, purpose: "records" }), f.summary ? "Summary sent." : "Access granted.");
  }

  async function exportData() {
    await attempt(async () => {
      const blob = new Blob([JSON.stringify(await api("/export"), null, 2)], { type: "application/json" });
      const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "my-data.json" });
      a.click(); URL.revokeObjectURL(a.href);
    }, "Your data was downloaded.");
  }

  async function deleteAccount() {
    if (!(await confirm({ title: "Delete your account?", body: "This permanently deletes your account, reports and history.", action: "Delete account", danger: true, typeToConfirm: "DELETE" }))) return;
    await act(async () => { await api("/account", "DELETE"); router.replace("/"); }, "Deleted.");
  }

  const doctorSelect = <select name="doctor_id" aria-label="Doctor" className="input !w-64" required defaultValue="">
    <option value="" disabled>Choose a doctor</option>{doctors.data?.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
  </select>;

  return (
    <Page title="Profile & privacy">
      <ErrorNote message={error} />{done && <Note>{done}</Note>}
      <section className="card">
        <Load {...profile}>{(p) => (
          <form onSubmit={save} className="grid gap-3 sm:grid-cols-2">
            <div><label className="label" htmlFor="full_name">Full name</label><input id="full_name" name="full_name" className="input" defaultValue={p.full_name} required /></div>
            <div><label className="label" htmlFor="dob">Date of birth</label><input id="dob" name="date_of_birth" type="date" className="input" defaultValue={p.date_of_birth ?? ""} /></div>
            <div><label className="label" htmlFor="gender">Gender</label><input id="gender" name="gender" className="input" defaultValue={p.gender ?? ""} /></div>
            <div><label className="label" htmlFor="phone">Phone</label><input id="phone" name="phone" className="input" defaultValue={p.phone ?? ""} /></div>
            <div><label className="label" htmlFor="lang">Preferred language</label><select id="lang" name="preferred_language" className="input" defaultValue={p.preferred_language}><option value="en">English</option><option value="hi">Hindi</option><option value="te">Telugu</option></select></div>
            <div className="self-end"><button className="btn">Save profile</button></div>
          </form>
        )}</Load>
      </section>
      <section className="card space-y-3">
        <h2>Who can see your information</h2>
        <p className="muted">A doctor needs an appointment with you and your permission to read your reports.</p>
        <form onSubmit={share} className="flex flex-wrap gap-2">{doctorSelect}<button className="btn">Allow access to reports</button></form>
        <Load {...consents}>{(items) => items.length === 0 ? <Empty>You have not shared anything.</Empty> : (
          <ul className="divide-y divide-line text-sm">{items.map((c) => (
            <li key={c.id} className="flex items-center justify-between py-2">
              <span>{c.doctor} · {c.purpose === "records" ? "medical reports" : "handover summaries"}<span className="muted block">Granted {when(c.granted_at)}{c.revoked_at && ` · withdrawn ${when(c.revoked_at)}`}</span></span>
              {!c.revoked_at && <button className="btn-light" onClick={() => act(() => api(`/consents/${c.id}/revoke`, "POST"), "Access withdrawn.")}>Withdraw</button>}
            </li>
          ))}</ul>
        )}</Load>
      </section>
      <section className="card">
        <form onSubmit={share} className="space-y-2">
          <h2>Send a summary to a doctor</h2>
          <textarea name="summary" aria-label="Summary for the doctor" className="input" rows={4} minLength={5} maxLength={3000} required placeholder="What you want the doctor to know before the visit" />
          <div className="flex flex-wrap gap-2">{doctorSelect}<button className="btn">Send summary</button></div>
        </form>
      </section>
      <section className="card flex flex-wrap gap-2">
        <button className="btn-light" onClick={exportData}>Download my data</button>
        <button className="btn-light !text-danger-ink" onClick={deleteAccount}>Delete my account</button>
      </section>
    </Page>
  );
}
