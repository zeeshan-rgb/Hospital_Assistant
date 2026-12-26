"use client";
import { Empty, Load } from "@/components/ui";
import { useApi, when } from "@/lib/api";
import { useT } from "@/lib/i18n";

type Series = { name: string; unit: string; values: { record_id: number; title: string; uploaded_at: string; page: number; value: string; reference_range: string; checked: string | null }[] };

/** Values as printed, oldest first. No arrows, colours or verdicts: that is the doctor's job. */
export function Comparison({ path }: { path: string }) {
  const t = useT();
  const data = useApi<Series[]>(path);
  return (
    <Load {...data}>{(rows) => rows.length === 0 ? <section className="card"><Empty>A test must appear in two reports before it can be compared.</Empty></section> : (<>
      {rows.map((s) => (
        <section key={`${s.name}-${s.unit}`} className="card" aria-label={s.name}>
          <h2 className="mb-2">{s.name} {s.unit && <span className="muted">({s.unit})</span>}</h2>
          <div className="overflow-x-auto"><table className="stack">
            <thead><tr><th>{t("Report")}</th><th>{t("Value")}</th><th>{t("Range printed on it")}</th><th>{t("Source")}</th></tr></thead>
            <tbody>{s.values.map((v) => (
              <tr key={`${v.record_id}-${v.page}-${v.value}`}>
                <td>{v.title}<span className="muted block">{when(v.uploaded_at)}</span></td>
                <td><b>{v.value}</b>{v.checked && <span className="muted block">{t(v.checked)}</span>}</td>
                <td>{v.reference_range || "—"}</td>
                <td><a className="link" href={`/api/records/${v.record_id}/pages/${v.page}`} target="_blank" rel="noreferrer">{t("Page {page}", { page: v.page })}</a></td>
              </tr>
            ))}</tbody>
          </table></div>
        </section>
      ))}
    </>)}</Load>
  );
}
