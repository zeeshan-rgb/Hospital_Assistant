"use client";
import { useT } from "@/lib/i18n";
import { Check, Download, RefreshCw } from "lucide-react";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { Badge, Empty } from "@/components/ui";
import { api, when } from "@/lib/api";
import type { MedicalRecord, Reference, Test } from "@/lib/types";
import { download } from "./export";
import { PageViewer } from "./PageViewer";

type Explanation = { items: { name: string; explanation: string | null; reference: Reference | null }[]; notice: string };

/** Original on the left, extracted values on the right, extraction quality below. */
export function DocumentLab({ record: initial, canReview }: { record: MedicalRecord; canReview: boolean }) {
  const t = useT();
  const [record, setRecord] = useState(initial);
  const [page, setPage] = useState(1);
  const [active, setActive] = useState<number>();
  const [correcting, setCorrecting] = useState<number>();
  const [explanation, setExplanation] = useState<Explanation>();
  const [busy, setBusy] = useState(false);
  const { attempt } = useFeedback();
  const { tests, warnings, report_date } = record.extracted;
  const chosen = active === undefined ? undefined : tests[active];
  const count = (check: (row: Test) => boolean) => tests.filter(check).length;

  function select(index: number) {
    setActive(index); setCorrecting(undefined); setPage(tests[index].page);
  }
  async function review(index: number, status: "confirmed" | "corrected" | "clear", value = "") {
    await attempt(async () => { setRecord(await api<MedicalRecord>(`/records/${record.id}/tests/${index}/review`, "PUT", { status, value })); setCorrecting(undefined); });
  }
  function correct(e: FormEvent<HTMLFormElement>, index: number) {
    e.preventDefault();
    void review(index, "corrected", String(new FormData(e.currentTarget).get("value")));
  }
  async function explain() {
    await attempt(async () => setExplanation(await api<Explanation>(`/records/${record.id}/explain`)));
  }
  async function reprocess() {
    setBusy(true);
    await attempt(async () => { setRecord(await api<MedicalRecord>(`/records/${record.id}/reprocess`, "POST")); setActive(undefined); setExplanation(undefined); }, t("The report was read again."));
    setBusy(false);
  }

  return (
    <div className="space-y-4">
      <div className="grid items-start gap-4 xl:grid-cols-2">
        <PageViewer recordId={record.id} pages={record.pages} page={page} onPage={setPage}
          selected={chosen?.box ? { page: chosen.page, box: chosen.box } : undefined} />
        <section aria-label={t("Extracted values")} className="card min-w-0 !p-3">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <h2>{t("Extracted values")}</h2>
            <button className="btn-light" disabled={tests.length === 0} onClick={explain}>{t("Explain the terms")}</button>
          </div>
          {explanation && <p className="muted mb-2">{explanation.notice}</p>}
          {tests.length === 0 ? <Empty>No values extracted. Please read the original.</Empty> : (
            <ul className="max-h-[70vh] space-y-2 overflow-y-auto">
              {tests.map((row, i) => {
                const about = explanation?.items[i];
                return (
                  <li key={`${row.page}-${row.source_line}-${i}`} className={`rounded-xl border p-3 text-sm ${active === i ? "border-accent bg-accent-soft" : "border-line"}`}>
                    <button className="flex w-full cursor-pointer items-start justify-between gap-3 text-left" aria-pressed={active === i} onClick={() => select(i)}>
                      <span className="min-w-0"><span className="block font-semibold">{row.name}</span>
                        <span className="muted">{t("Range: {range} · page {page}", { range: row.reference_range || t("not found"), page: row.page })}</span></span>
                      <span className="text-right"><span className="block text-base font-semibold">{row.value} <span className="text-sm font-normal">{row.unit || t("(no unit)")}</span></span>
                        <Badge value={row.confidence} /></span>
                    </button>
                    {row.review?.status === "corrected" && <p className="mt-1 font-medium text-warning-ink">{t("Corrected by the patient: the report reads {value}", { value: row.review.value })}</p>}
                    {row.review?.status === "confirmed" && <p className="mt-1 flex items-center gap-1 text-success-ink"><Check className="size-4" />{t("Checked against the original")}</p>}
                    {about && <p className="mt-2">{about.explanation ?? t("No explanation for this term in the approved documents.")}
                      {about.reference && <span className="muted block">{t("Source: {source}", { source: about.reference.title })}, {t("page {n}", { n: about.reference.page })}</span>}</p>}
                    {active === i && (
                      <div className="mt-2 space-y-2">
                        <p className="muted">{t("Line as read:")} <span className="font-mono text-xs">{row.source_line}</span></p>
                        {!row.box && <p className="muted">{t("Position unknown.")} {canReview && t("Use “Read again” below to add it.")}</p>}
                        {canReview && (correcting === i ? (
                          <form onSubmit={(e) => correct(e, i)} className="flex flex-wrap gap-2">
                            <input name="value" aria-label={t("Value printed on the report")} className="input !w-40" required maxLength={40} autoFocus defaultValue={row.review?.value || row.value} />
                            <button className="btn">{t("Save correction")}</button>
                          </form>
                        ) : (
                          <div className="flex flex-wrap gap-2">
                            <button className="btn-light" onClick={() => review(i, "confirmed")}>{t("Matches the original")}</button>
                            <button className="btn-light" onClick={() => setCorrecting(i)}>{t("Does not match")}</button>
                            {row.review && <button className="btn-light" onClick={() => review(i, "clear")}>{t("Undo")}</button>}
                          </div>
                        ))}
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      </div>

      <section className="card space-y-3" aria-label={t("Extraction quality")}>
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="mr-auto">{t("Extraction quality")}</h2>
          <button className="btn-light" disabled={tests.length === 0} onClick={() => download(record, "csv")}><Download className="size-4" />CSV</button>
          <button className="btn-light" onClick={() => download(record, "json")}><Download className="size-4" />JSON</button>
          <a className="btn-light" href={`/api/records/${record.id}/file`} target="_blank" rel="noreferrer">{t("Open original PDF")}</a>
          {canReview && <button className="btn-light" disabled={busy} onClick={reprocess}><RefreshCw className="size-4" />{t(busy ? "Reading…" : "Read again")}</button>}
        </div>
        <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-5">
          {[["Values found", tests.length], ["High confidence", count((row) => row.confidence === "high")], ["With a missing field", count((row) => row.missing.length > 0)],
            ["Checked", count((row) => !!row.review)], ["Report date", report_date || t("not found")]].map(([label, value]) => (
            <div key={label}><dt className="muted">{t(String(label))}</dt><dd className="text-lg font-semibold">{value}</dd></div>
          ))}
        </dl>
        {warnings.map((w) => <p key={w} className="rounded-lg bg-warning-soft px-3 py-2 text-sm text-warning-ink">{w}</p>)}
        <p className="muted">{t("Uploaded {when}. Confidence describes how completely a line was read, not whether a result is normal. Only your doctor can interpret values.", { when: when(record.uploaded_at) })}</p>
      </section>
    </div>
  );
}
