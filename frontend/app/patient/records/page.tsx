"use client";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { ResultsTable } from "@/components/ResultsTable";
import { Empty, ErrorNote, Load, Page } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";
import type { MedicalRecord, Reference } from "@/lib/types";

type Explanation = { items: { name: string; value: string; unit: string; explanation: string | null; reference: Reference | null }[]; notice: string };

export default function Records() {
  const records = useApi<MedicalRecord[]>("/records");
  const [selected, setSelected] = useState<MedicalRecord | null>(null);
  const [explanation, setExplanation] = useState<Explanation | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { confirm, attempt } = useFeedback();

  async function upload(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    setBusy(true); setError("");
    try {
      setSelected(await api<MedicalRecord>("/records", "POST", new FormData(form)));
      setExplanation(null); form.reset(); await records.reload();
    } catch (err) { setError((err as Error).message); }
    setBusy(false);
  }

  async function remove(r: MedicalRecord) {
    if (!(await confirm({ title: `Delete ${r.title}?`, body: "The file and its extracted values are removed permanently.", action: "Delete report", danger: true }))) return;
    if (await attempt(() => api(`/records/${r.id}`, "DELETE"), "Report deleted.")) { setSelected(null); setExplanation(null); }
    await records.reload();
  }

  return (
    <Page title="Document Lab" hint="Upload a PDF. Values are copied as printed, without judging them. Use synthetic reports only.">
      <form onSubmit={upload} className="card flex flex-wrap items-center gap-3">
        <input aria-label="PDF report" type="file" name="file" accept="application/pdf" required className="text-sm" />
        <button className="btn" disabled={busy}>{busy ? "Reading…" : "Upload"}</button>
        <span className="muted">To let a doctor see reports, grant access under Profile &amp; privacy.</span>
      </form>
      <ErrorNote message={error} />
      <section className="card">
        <Load {...records}>{(items) => items.length === 0 ? <Empty>No reports uploaded.</Empty> : (
          <ul className="divide-y divide-line text-sm">{items.map((r) => (
            <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <span>{r.title}<span className="muted block">{when(r.uploaded_at)} · {r.pages} page(s)</span></span>
              <span className="flex gap-2">
                <button className="btn-light" onClick={() => { setSelected(r); setExplanation(null); }}>View</button>
                <button className="btn-light" onClick={() => remove(r)}>Delete</button>
              </span>
            </li>
          ))}</ul>
        )}</Load>
      </section>
      {selected && (
        <section className="card space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2>{selected.title}</h2>
            <button className="btn" onClick={async () => { try { setExplanation(await api<Explanation>(`/records/${selected.id}/explain`)); } catch (e) { setError((e as Error).message); } }}>Explain the terms</button>
          </div>
          <ResultsTable record={selected} />
          <iframe title="Original report" src={`/api/records/${selected.id}/file`} className="h-[32rem] w-full rounded-lg border" />
          {explanation && (
            <div className="space-y-3">
              <p className="muted">{explanation.notice}</p>
              {explanation.items.map((i, n) => (
                <div key={n} className="text-sm"><b>{i.name}</b>: {i.value} {i.unit}
                  <p>{i.explanation ?? "No explanation for this term in the approved documents."}</p>
                  {i.reference && <p className="muted">Source: {i.reference.title}, page {i.reference.page}</p>}
                </div>
              ))}
            </div>
          )}
        </section>
      )}
    </Page>
  );
}
