"use client";
import { useFeedback } from "@/components/feedback";
import { Monitors } from "@/components/Monitors";
import { Load, Page } from "@/components/ui";
import { api, useApi, useRefresh, when } from "@/lib/api";

type Row = { bed_id: number; ward: string; bed: string; admission_id: number | null; patient: string | null; doctor: string | null; since: string | null };

export function Wards() {
  const beds = useApi<Row[]>("/nursing/wards");
  const { attempt } = useFeedback();
  useRefresh(beds.reload, 15);
  async function move(row: Row, bed_id: number) {
    await attempt(() => api(`/nursing/admissions/${row.admission_id}/transfer`, "POST", { bed_id }), `${row.patient} moved.`);
    await beds.reload();
  }
  return (
    <Page title="Wards" hint="Who is in which bed. A doctor admits and discharges.">
      <Load {...beds}>{(rows) => [...new Set(rows.map((r) => r.ward))].map((ward) => (
        <section key={ward} className="card" aria-label={ward}>
          <h2 className="mb-2">{ward}</h2>
          <ul className="divide-y divide-line text-sm">{rows.filter((r) => r.ward === ward).map((r) => (
            <li key={r.bed_id} className="flex flex-wrap items-center gap-3 py-2">
              <b className="w-12">{r.bed}</b>
              {r.patient ? (<>
                <span className="font-medium">{r.patient}</span><span className="muted">{r.doctor} · since {when(r.since!)}</span>
                <select aria-label={`Move ${r.patient}`} className="input ml-auto !w-48" value="" onChange={(e) => move(r, Number(e.target.value))}>
                  <option value="" disabled>Move to…</option>
                  {rows.filter((x) => !x.patient).map((x) => <option key={x.bed_id} value={x.bed_id}>{x.ward} · {x.bed}</option>)}
                </select>
              <details className="w-full"><summary className="cursor-pointer text-sm link">Monitors for {r.patient}</summary><Monitors admissionId={r.admission_id!} nurse /></details>
              </>) : <span className="muted">Free</span>}
            </li>
          ))}</ul>
        </section>
      ))}</Load>
    </Page>
  );
}
