import { ReactNode } from "react";
import { Badge } from "@/components/ui";
import type { Brief as BriefData } from "@/lib/types";

function Section({ title, source, children }: { title: string; source: string; children: ReactNode }) {
  return (
    <section className="card">
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2"><h2>{title}</h2><span className="text-xs text-muted">Source: {source}</span></div>
      {children}
    </section>
  );
}

/** Copied from records the doctor may read. Nothing on this panel is written by a model. */
export function Brief({ brief }: { brief: BriefData }) {
  return (
    <div className="space-y-4">
      <p className="muted">Compiled from records, not AI-written.{brief.not_shared.length > 0 && ` Not shared with you: ${brief.not_shared.join(" and ")}.`}</p>
      <Section title="Reason for this visit" source="booking">
        <p className="text-sm">{brief.reason || "Not given."}</p>
      </Section>
      {brief.summaries.length > 0 && (
        <Section title="Written by the patient" source="visit summaries sent to you">
          {brief.summaries.map((s, i) => <p key={i} className="whitespace-pre-wrap text-sm">{s.text}<span className="muted block">{s.date}</span></p>)}
        </Section>
      )}
      <Section title="Your earlier consultations" source="your notes">
        {brief.consultations.length === 0 ? <p className="muted">None.</p> : brief.consultations.map((c) => (
          <p key={c.date + c.notes} className="whitespace-pre-wrap text-sm"><b>{c.date}</b> {c.notes}{c.follow_up_on && <span className="muted block">Follow-up was due {c.follow_up_on}</span>}</p>
        ))}
      </Section>
      <Section title="Current medicines you prescribed" source="your prescriptions">
        {brief.medicines.length === 0 ? <p className="muted">None on record from you. This is not a full medication history.</p>
          : brief.medicines.map((m, i) => <p key={i} className="text-sm">{m.medication}, {m.dosage} <span className="muted">until {m.until}</span></p>)}
      </Section>
      {brief.reports.map((r) => (
        <Section key={r.id} title={r.title} source={`uploaded ${r.uploaded}${r.report_date ? `, report dated ${r.report_date}` : ""}`}>
          <div className="overflow-x-auto"><table>
            <thead><tr><th>Test</th><th>Result</th><th>Printed range</th><th>Extraction</th></tr></thead>
            <tbody>{r.tests.map((t, i) => <tr key={i}><td>{t.name}</td><td>{t.value} {t.unit}{t.review?.status === "corrected" && <span className="block text-warning-ink">Patient says the report reads {t.review.value}</span>}</td><td>{t.reference_range || "not found"}</td><td><Badge value={t.confidence} /></td></tr>)}</tbody>
          </table></div>
          <a className="link mt-2 inline-block text-sm" href={`/api/records/${r.id}/file`} target="_blank" rel="noreferrer">Check against the original</a>
        </Section>
      ))}
    </div>
  );
}
