"use client";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Brief } from "@/components/doctor/Brief";
import { Consultation } from "@/components/doctor/Consultation";
import { Scribe } from "@/components/doctor/Scribe";
import { Comparison } from "@/components/Comparison";
import { Orders } from "@/components/doctor/Orders";
import { Observations } from "@/components/Observations";
import { DocumentLab } from "@/components/lab/DocumentLab";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { useApi, when } from "@/lib/api";
import type { Appointment, Consultation as Past, MedicalRecord, Workspace } from "@/lib/types";

type History = { name: string; date_of_birth: string | null; gender: string | null; appointments: Appointment[]; consultations: Past[]; records_shared: boolean; records: MedicalRecord[] };
const TABS = ["Pre-visit summary", "Consultation", "Orders", "Reports", "History"] as const;

function Reports({ records }: { records: MedicalRecord[] }) {
  const [id, setId] = useState(records[0].id);
  const record = records.find((r) => r.id === id) ?? records[0];
  return (
    <div className="space-y-3">
      <select aria-label="Report" className="input sm:!w-96" value={record.id} onChange={(e) => setId(Number(e.target.value))}>
        {records.map((r) => <option key={r.id} value={r.id}>{r.title} · uploaded {when(r.uploaded_at)}</option>)}
      </select>
      <DocumentLab key={record.id} record={record} canReview={false} />
    </div>
  );
}

export default function PatientWorkspace() {
  const { id } = useParams<{ id: string }>();
  const history = useApi<History>(`/doctor/patients/${id}`);
  const [tab, setTab] = useState<(typeof TABS)[number]>("Pre-visit summary");
  const [chosen, setChosen] = useState<number>();
  // Default to the open visit now or next, then the latest unfinished one, then the latest of any.
  const visits = history.data?.appointments.filter((a) => a.status !== "cancelled") ?? [];  // newest first
  const open = visits.filter((a) => a.status === "booked");
  const fallback = [...open].reverse().find((a) => new Date(a.ends_at) > new Date()) ?? open[0] ?? visits[0];
  const visit = visits.some((a) => a.id === chosen) ? chosen : fallback?.id;  // a cancelled visit has no workspace
  const space = useApi<Workspace>(visit ? `/doctor/appointments/${visit}/workspace` : null);
  useEffect(() => { const q = Number(new URLSearchParams(location.search).get("visit")); if (q) setChosen(q); }, []);

  return (
    <Load {...history}>{(h) => (
      <Page title={h.name} hint={[h.gender, h.date_of_birth && `born ${h.date_of_birth}`].filter(Boolean).join(" · ")}>
        <div className="flex flex-wrap items-center gap-2">
          <div role="tablist" aria-label="Patient record" className="flex flex-wrap gap-2">
            {TABS.map((t) => <button key={t} role="tab" aria-selected={tab === t} className={tab === t ? "btn !py-1.5" : "btn-light"} onClick={() => setTab(t)}>{t}</button>)}
          </div>
          {visits.length > 0 && (
            <select aria-label="Visit" className="input sm:ml-auto sm:!w-72" value={visit} onChange={(e) => setChosen(Number(e.target.value))}>
              {visits.map((a) => <option key={a.id} value={a.id}>{when(a.starts_at)} · {a.status}</option>)}
            </select>
          )}
        </div>
        <div role="tabpanel" aria-label={tab}>
          {tab === "Pre-visit summary" && (visit ? <Load {...space}>{(s) => <><Observations entries={s.observations} /><Brief brief={s.brief} /></>}</Load> : <Empty>No visit to prepare for.</Empty>)}
          {tab === "Consultation" && (visit ? <Load {...space}>{(s) => (<div className="space-y-3">
            {s.appointment.status === "booked" && <Scribe key={`scribe-${s.appointment.id}`} appointmentId={s.appointment.id} onApproved={space.reload} />}
            <Consultation key={`${s.appointment.id}-${s.draft?.updated_at ?? ""}`} space={s} onSaved={async () => { await history.reload(); await space.reload(); }} />
          </div>)}</Load> : <Empty>No visit.</Empty>)}
          {tab === "Orders" && (visit ? <Load {...space}>{(s) => <Orders key={s.appointment.id} space={s} onSaved={space.reload} />}</Load> : <Empty>No visit.</Empty>)}
          {tab === "Reports" && (
            !h.records_shared ? <section className="card"><Empty>The patient has not shared reports with you.</Empty></section>
              : h.records.length === 0 ? <section className="card"><Empty>No reports.</Empty></section>
              : <div className="space-y-4"><Reports records={h.records} /><h2>The same test across reports</h2><Comparison path={`/doctor/patients/${id}/comparison`} /></div>
          )}
          {tab === "History" && (
            <section className="card space-y-4">
              <h2>Consultations</h2>
              {h.consultations.length === 0 ? <Empty>None.</Empty> : h.consultations.map((c) => (
                <div key={c.id} className="text-sm"><b>{when(c.date)}</b><p className="whitespace-pre-wrap">{c.notes}</p>
                  {c.follow_up_on && <p className="muted">Follow-up: {c.follow_up_on}</p>}
                  {c.prescriptions.map((p) => <p key={p.id} className="muted">{p.medication}, {p.dosage}</p>)}</div>
              ))}
              <h2>Appointments</h2>
              {h.appointments.map((a) => <p key={a.id} className="text-sm">{when(a.starts_at)} <Badge value={a.status} /></p>)}
            </section>
          )}
        </div>
      </Page>
    )}</Load>
  );
}
