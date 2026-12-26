"use client";
import { Lang, setLanguage, useT } from "@/lib/i18n";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { Caregivers } from "@/components/patient/Caregivers";
import { Empty, ErrorNote, Load, Note, Page } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";
import { saveFile } from "@/lib/download";
import type { Doctor } from "@/lib/types";

type Profile = { full_name: string; email: string; date_of_birth: string | null; gender: string | null; phone: string | null; preferred_language: string };
type Consent = { id: number; doctor: string; purpose: string; granted_at: string; revoked_at: string | null };

export default function ProfilePage() {
  const t = useT();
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
    setLanguage(String(f.preferred_language) as Lang, true);
    void act(() => api("/profile", "PUT", { ...f, date_of_birth: f.date_of_birth || null, gender: f.gender || null, phone: f.phone || null }), t("Profile saved."));
  }

  function share(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const doctor_id = Number(f.get("doctor_id"));
    const purpose = (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") ?? "records";
    void act(() => api("/consents", "POST", { doctor_id, purpose }), t(purpose === "ai" ? "AI assistance allowed." : "Access granted."));
  }

  async function exportFhir() {
    await attempt(async () => {
      saveFile("my-data.fhir.json", JSON.stringify(await api("/export/fhir"), null, 2), "application/fhir+json");
    }, t("Your data was downloaded."));
  }

  async function exportData() {
    await attempt(async () => {
      const blob = new Blob([JSON.stringify(await api("/export"), null, 2)], { type: "application/json" });
      const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "my-data.json" });
      a.click(); URL.revokeObjectURL(a.href);
    }, t("Your data was downloaded."));
  }

  async function deleteAccount() {
    if (!(await confirm({ title: t("Delete your account?"), body: t("This permanently deletes your account, reports and history."), action: t("Delete account"), danger: true, typeToConfirm: "DELETE" }))) return;
    await act(async () => { await api("/account", "DELETE"); router.replace("/"); }, t("Deleted."));
  }

  const doctorSelect = <select name="doctor_id" aria-label={t("Doctor")} className="input !w-64" required defaultValue="">
    <option value="" disabled>{t("Choose a doctor")}</option>{doctors.data?.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
  </select>;

  return (
    <Page title="Profile & privacy">
      <ErrorNote message={error} />{done && <Note>{done}</Note>}
      <section className="card">
        <Load {...profile}>{(p) => (
          <form onSubmit={save} className="grid gap-3 sm:grid-cols-2">
            <div><label className="label" htmlFor="full_name">{t("Full name")}</label><input id="full_name" name="full_name" className="input" defaultValue={p.full_name} required /></div>
            <div><label className="label" htmlFor="dob">{t("Date of birth")}</label><input id="dob" name="date_of_birth" type="date" className="input" defaultValue={p.date_of_birth ?? ""} /></div>
            <div><label className="label" htmlFor="gender">{t("Gender")}</label><input id="gender" name="gender" className="input" defaultValue={p.gender ?? ""} /></div>
            <div><label className="label" htmlFor="phone">{t("Phone")}</label><input id="phone" name="phone" className="input" defaultValue={p.phone ?? ""} /></div>
            <div><label className="label" htmlFor="lang">{t("Preferred language")}</label><select id="lang" name="preferred_language" className="input" defaultValue={p.preferred_language}><option value="en">English</option><option value="hi">Hindi</option><option value="te">Telugu</option></select></div>
            <div className="self-end"><button className="btn">{t("Save profile")}</button></div>
          </form>
        )}</Load>
      </section>
      <section className="card space-y-3">
        <h2>{t("Who can see your information")}</h2>
        <p className="muted">{t("A doctor needs an appointment with you and your permission to read your reports.")}</p>
        <form onSubmit={share} className="flex flex-wrap gap-2">{doctorSelect}<button className="btn" name="purpose" value="records">{t("Allow access to reports")}</button><button className="btn-light" name="purpose" value="ai">{t("Allow AI-assisted summaries")}</button><button className="btn-light" name="purpose" value="scribe">{t("Allow transcription")}</button></form>
        <p className="muted">{t("AI-assisted summaries let this doctor send your visit reason, the summaries you wrote, their own notes and shared report values to an external AI provider to draft a note. Your name, email and phone number are removed first, but free text may still identify you.")}</p>
        <Load {...consents}>{(items) => items.length === 0 ? <Empty>You have not shared anything.</Empty> : (
          <ul className="divide-y divide-line text-sm">{items.map((c) => (
            <li key={c.id} className="flex items-center justify-between py-2">
              <span>{c.doctor} · {t({ records: "medical reports", handover: "visit summaries", ai: "AI-assisted summaries", scribe: "consultation transcription" }[c.purpose] ?? c.purpose)}<span className="muted block">{t("Granted {when}", { when: when(c.granted_at) })}{c.revoked_at && ` · ${t("withdrawn {when}", { when: when(c.revoked_at) })}`}</span></span>
              {!c.revoked_at && <button className="btn-light" onClick={() => act(() => api(`/consents/${c.id}/revoke`, "POST"), t("Access withdrawn."))}>{t("Withdraw")}</button>}
            </li>
          ))}</ul>
        )}</Load>
      </section>
      <Caregivers />
      <section className="card flex flex-wrap gap-2">
        <button className="btn-light" onClick={exportData}>{t("Download my data")}</button>
        <button className="btn-light" onClick={exportFhir}>{t("Download in FHIR format")}</button>
        <button className="btn-light !text-danger-ink" onClick={deleteAccount}>{t("Delete my account")}</button>
      </section>
    </Page>
  );
}
