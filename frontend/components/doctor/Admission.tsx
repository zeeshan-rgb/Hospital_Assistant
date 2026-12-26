"use client";
import { FormEvent } from "react";
import { useFeedback } from "@/components/feedback";
import { Monitors } from "@/components/Monitors";
import { api, useApi, when } from "@/lib/api";
import type { Workspace } from "@/lib/types";

export function Admission({ space, onSaved }: { space: Workspace; onSaved: () => Promise<unknown> }) {
  const stay = space.admission;
  const beds = useApi<{ id: number; label: string; ward: string }[]>(stay ? null : "/doctor/beds");
  const { confirm, attempt } = useFeedback();

  async function admit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const bed_id = Number(new FormData(e.currentTarget).get("bed"));
    await attempt(() => api(`/doctor/appointments/${space.appointment.id}/admission`, "POST", { bed_id }), "Patient admitted.");
    await onSaved();
  }
  async function discharge() {
    if (!(await confirm({ title: "Discharge this patient from the bed?", body: "The bed becomes free.", action: "Discharge" }))) return;
    await attempt(() => api(`/doctor/admissions/${stay!.id}/discharge`, "POST"), "Patient discharged.");
    await onSaved();
  }

  return (
    <section className="card space-y-2" aria-label="Admission">
      <h2>Admission</h2>
      {stay ? (<>
        <p className="text-sm">{stay.ward}, bed {stay.bed} · admitted {when(stay.admitted_at)}{stay.discharged_at && ` · discharged ${when(stay.discharged_at)}`}</p>
        {!stay.discharged_at && (space.discharge
          ? <button className="btn" onClick={discharge}>Discharge from bed</button>
          : <p className="muted">Sign the discharge summary below before discharging.</p>)}
        <Monitors admissionId={stay.id} />
      </>) : (
        <form onSubmit={admit} className="flex flex-wrap items-end gap-3" aria-label="Admit">
          <label className="text-sm">Free bed<select className="input mt-1 block" name="bed" required>{beds.data?.map((b) => <option key={b.id} value={b.id}>{b.ward} · {b.label}</option>)}</select></label>
          <button className="btn-light" disabled={!beds.data?.length}>Admit</button>
        </form>
      )}
    </section>
  );
}
