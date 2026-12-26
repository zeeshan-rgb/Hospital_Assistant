"use client";
import Link from "next/link";
import { useT } from "@/lib/i18n";
import { Pager } from "@/components/Pager";
import { CheckInCard } from "@/components/patient/CheckInCard";
import { useEffect, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { Badge, Empty, ErrorNote, Load, Note, Page } from "@/components/ui";
import { api, clock, today, PAGE_SIZE, useApi, usePaged, when } from "@/lib/api";
import type { Appointment, Department, Doctor } from "@/lib/types";

export default function Appointments() {
  const t = useT();
  const departments = useApi<Department[]>("/departments");
  const [department, setDepartment] = useState("");
  const doctors = useApi<Doctor[]>(`/doctors${department ? `?department_id=${department}` : ""}`);
  const mine = usePaged<Appointment>("/appointments");
  const [doctor, setDoctor] = useState("");
  const [day, setDay] = useState(today());
  const slots = useApi<{ starts_at: string }[]>(doctor && day ? `/doctors/${doctor}/slots?day=${day}` : null);
  const [slot, setSlot] = useState("");
  // The command palette links here with ?doctor=ID.
  useEffect(() => { const id = new URLSearchParams(location.search).get("doctor"); if (id) setDoctor(id); }, []);
  const [reason, setReason] = useState("");
  const [moving, setMoving] = useState<Appointment | null>(null);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const { confirm } = useFeedback();
  async function cancel(id: number) {
    if (await confirm({ title: t("Cancel this appointment?"), body: t("The time becomes available to others."), action: t("Cancel appointment"), danger: true }))
      await act(() => api(`/appointments/${id}/cancel`, "POST"), t("Appointment cancelled."));
  }

  async function act(run: () => Promise<unknown>, message: string) {
    setError(""); setDone("");
    try { await run(); setDone(message); setSlot(""); setMoving(null); }
    catch (e) { setError((e as Error).message); }
    await Promise.all([mine.reload(), slots.reload()]);
  }

  const confirmSlot = () => moving
    ? act(() => api(`/appointments/${moving.id}/reschedule`, "POST", { starts_at: slot, confirm: true }), t("Appointment moved."))
    : act(() => api("/appointments", "POST", { doctor_id: Number(doctor), starts_at: slot, reason, confirm: true }), t("Appointment booked."));

  return (
    <Page title="Appointments" hint="Times are shown in India Standard Time.">
      <ErrorNote message={error} />{done && <Note>{done}</Note>}
      <CheckInCard />
      <section className="card space-y-3">
        <div className="flex items-center justify-between">
          <h2>{moving ? t("Move your appointment with {doctor}", { doctor: moving.doctor }) : t("Book an appointment")}</h2>
          {moving && <button className="btn-light" onClick={() => { setMoving(null); setSlot(""); }}>{t("Keep the current time")}</button>}
        </div>
        <div className="grid gap-3 sm:grid-cols-3">
          <div><label className="label" htmlFor="department">{t("Department")}</label>
            <select id="department" className="input" disabled={!!moving} value={department} onChange={(e) => { setDepartment(e.target.value); setDoctor(""); setSlot(""); }}>
              <option value="">{t("All")}</option>{departments.data?.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select></div>
          <div><label className="label" htmlFor="doctor">{t("Doctor")}</label>
            <select id="doctor" className="input" disabled={!!moving} value={doctor} onChange={(e) => { setDoctor(e.target.value); setSlot(""); }}>
              <option value="">{t("Choose a doctor")}</option>{doctors.data?.map((d) => <option key={d.id} value={d.id}>{d.name} · {d.specialization}</option>)}
            </select></div>
          <div><label className="label" htmlFor="day">{t("Date")}</label><input id="day" type="date" className="input" min={today()} value={day} onChange={(e) => { setDay(e.target.value); setSlot(""); }} /></div>
        </div>
        {doctor && <Load {...slots}>{(free) => free.length === 0 ? <Empty>No free times on this day.</Empty> : (
          <div className="flex flex-wrap gap-2" role="group" aria-label={t("Free times")}>
            {free.map((s) => <button key={s.starts_at} aria-pressed={slot === s.starts_at} className={slot === s.starts_at ? "btn" : "btn-light"} onClick={() => setSlot(s.starts_at)}>{clock(s.starts_at)}</button>)}
          </div>
        )}</Load>}
        {slot && (<div className="space-y-2">
          {!moving && <input aria-label={t("Reason for visit")} className="input" placeholder={t("Reason for visit (optional)")} maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} />}
          <button className="btn" onClick={confirmSlot}>{t("Confirm {when}", { when: when(slot) })}</button>
        </div>)}
      </section>
      <section className="card">
        <h2 className="mb-2">{t("Your appointments")}</h2>
        <Load {...mine}>{(items) => items.length === 0 ? <Empty>No appointments yet.</Empty> : (
          <div className="overflow-x-auto"><table className="stack">
            <thead><tr><th>{t("When")}</th><th>{t("Doctor")}</th><th>{t("Status")}</th><th>{t("Actions")}</th></tr></thead>
            <tbody>{items.map((a) => (
              <tr key={a.id}><td>{when(a.starts_at)}</td><td>{a.doctor}</td><td><Badge value={a.status} /></td>
                <td>{a.status === "booked" && <Link className="btn-light mb-1 mr-2" href={`/patient/call/${a.id}`}>{t("Video visit")}</Link>}{a.status === "booked" && new Date(a.starts_at) > new Date() && (<div className="inline-flex gap-2">
                  <button className="btn-light" onClick={() => { setMoving(a); setDoctor(String(a.doctor_id)); setSlot(""); }}>{t("Reschedule")}</button>
                  <button className="btn-light" onClick={() => cancel(a.id)}>{t("Cancel")}</button>
                </div>)}</td></tr>
            ))}</tbody>
          </table></div>
        )}</Load>
        <Pager page={mine.page} size={PAGE_SIZE} total={mine.total} onPage={mine.setPage} />
      </section>
    </Page>
  );
}
