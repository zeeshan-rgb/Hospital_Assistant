"use client";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { Empty, ErrorNote, Note, Page } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import type { Doctor } from "@/lib/types";
import { Arrived, arrivedMessage } from "./FrontDesk";

type Person = { id: number; number: string; name: string; date_of_birth: string | null; phone: string | null };
type Registered = { created: true; patient: Person } | { created: false; matches: Person[] };

const describe = (p: Person) => [p.number, p.name, p.date_of_birth, p.phone].filter(Boolean).join(" · ");

export function Register() {
  const doctors = useApi<Doctor[]>("/doctors");
  const { attempt } = useFeedback();
  const [found, setFound] = useState<Person[]>();
  const [chosen, setChosen] = useState<Person>();
  const [duplicates, setDuplicates] = useState<{ matches: Person[]; body: object; form: HTMLFormElement }>();
  const [done, setDone] = useState("");
  const [error, setError] = useState("");

  async function run(action: () => Promise<void>) {
    setError(""); setDone("");
    try { await action(); } catch (e) { setError((e as Error).message); }
  }
  async function search(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const q = String(new FormData(e.currentTarget).get("q"));
    await attempt(async () => setFound(await api<Person[]>(`/reception/patients?q=${encodeURIComponent(q)}`)));
  }
  async function save(body: object, form: HTMLFormElement) {
    await run(async () => {
      const reply = await api<Registered>("/reception/patients", "POST", body);
      if (!reply.created) return setDuplicates({ matches: reply.matches, body, form });
      setDuplicates(undefined);
      setChosen(reply.patient);
      setDone(`Registered ${reply.patient.name} as ${reply.patient.number}.`);
      form.reset();
    });
  }
  async function register(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    await save(Object.fromEntries([...new FormData(form)].filter(([, v]) => v !== "")), form);
  }
  async function walkIn(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const doctor = Number(new FormData(e.currentTarget).get("doctor"));
    await run(async () => {
      setDone(arrivedMessage(await api<Arrived>("/reception/walk-ins", "POST", { patient_id: chosen?.id, doctor_id: doctor })));
      setChosen(undefined);
      setFound(undefined);
    });
  }

  return (
    <Page title="Register and walk-in" hint="Search first: the person may already be registered.">
      <ErrorNote message={error} />{done && <Note>{done}</Note>}
      <section className="card space-y-3">
        <h2>Find a patient</h2>
        <form onSubmit={search} className="flex flex-wrap items-end gap-3" role="search">
          <label className="text-sm">Name, phone or patient number<input className="input mt-1 block" name="q" required minLength={2} maxLength={80} /></label>
          <button className="btn-light">Search</button>
        </form>
        {found && (found.length === 0 ? <Empty>No patient matches.</Empty> : (
          <ul className="divide-y divide-line text-sm">{found.map((p) => (
            <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 py-2"><span>{describe(p)}</span><button className="btn-light" onClick={() => setChosen(p)}>Choose</button></li>
          ))}</ul>
        ))}
      </section>

      {chosen && (
        <form onSubmit={walkIn} className="card flex flex-wrap items-end gap-3" aria-label="Walk-in">
          <p className="w-full"><b>Walk-in:</b> {describe(chosen)}</p>
          <label className="text-sm">Doctor
            <select className="input mt-1 block" name="doctor" required>{doctors.data?.map((d) => <option key={d.id} value={d.id}>{d.name} · {d.department}</option>)}</select>
          </label>
          <button className="btn">Add to the queue</button>
        </form>
      )}

      <form onSubmit={register} className="card flex flex-wrap items-end gap-3" aria-label="Register a new patient">
        <h2 className="w-full">Register a new patient</h2>
        <label className="text-sm">Full name<input className="input mt-1 block" name="full_name" required minLength={2} maxLength={120} /></label>
        <label className="text-sm">Phone<input className="input mt-1 block" name="phone" type="tel" required pattern="\+?[0-9 \-]{7,20}" /></label>
        <label className="text-sm">Date of birth<input className="input mt-1 block" name="date_of_birth" type="date" /></label>
        <label className="text-sm">Gender<select className="input mt-1 block" name="gender"><option value="">Not stated</option><option value="female">Female</option><option value="male">Male</option><option value="other">Other</option></select></label>
        <label className="text-sm">Email (optional)<input className="input mt-1 block" name="email" type="email" /></label>
        <button className="btn">Register</button>
      </form>

      {duplicates && (
        <section className="card space-y-2 border-warning" aria-label="Possible duplicates">
          <h2>Possibly already registered</h2>
          <ul className="divide-y divide-line text-sm">{duplicates.matches.map((p) => (
            <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 py-2"><span>{describe(p)}</span>
              <button className="btn" onClick={() => { setChosen(p); setDuplicates(undefined); }}>Use this record</button></li>
          ))}</ul>
          <button className="btn-light" onClick={() => save({ ...duplicates.body, confirm_new: true }, duplicates.form)}>This is someone else, register anyway</button>
        </section>
      )}
    </Page>
  );
}
