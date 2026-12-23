"use client";
import { useT } from "@/lib/i18n";
import { FileUp } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { Badge, Empty, ErrorNote, Load, Page } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";
import type { MedicalRecord } from "@/lib/types";

export default function Records() {
  const t = useT();
  const records = useApi<MedicalRecord[]>("/records");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { confirm, attempt } = useFeedback();
  const router = useRouter();

  async function upload(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      const record = await api<MedicalRecord>("/records", "POST", new FormData(e.currentTarget));
      router.push(`/patient/records/${record.id}`);
    } catch (err) { setError((err as Error).message); setBusy(false); }
  }

  async function remove(r: MedicalRecord) {
    if (!(await confirm({ title: t("Delete {title}?", { title: r.title }), body: t("The file and its extracted values are removed permanently."), action: t("Delete report"), danger: true }))) return;
    await attempt(() => api(`/records/${r.id}`, "DELETE"), t("Report deleted."));
    await records.reload();
  }

  return (
    <Page title="Document Lab" hint="Upload a PDF, then check each value against the original. Use synthetic reports only.">
      <form onSubmit={upload} className="card flex flex-col items-center gap-3 border-dashed py-8 text-center">
        <FileUp className="size-8 text-accent" aria-hidden />
        <input aria-label={t("PDF report")} type="file" name="file" accept="application/pdf" required className="max-w-full text-sm" />
        <button className="btn" disabled={busy}>{t(busy ? "Uploading and reading…" : "Upload")}</button>
        {busy && <div role="progressbar" aria-label={t("Processing report")} className="h-1.5 w-56 animate-pulse rounded-full bg-accent" />}
        <p className="muted">{t("PDF only, up to 10 MB and 30 pages. A doctor sees it only if you allow access under Profile & privacy.")}</p>
      </form>
      <ErrorNote message={error} />
      <section className="card">
        <Load {...records}>{(items) => items.length === 0 ? <Empty>No reports uploaded.</Empty> : (
          <ul className="divide-y divide-line text-sm">{items.map((r) => (
            <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <span className="min-w-0"><Link className="font-medium hover:underline" href={`/patient/records/${r.id}`}>{r.title}</Link>
                <span className="muted block">{when(r.uploaded_at)} · {t("{pages} page(s) · {values} values", { pages: r.pages, values: r.extracted.tests.length })}</span></span>
              <span className="flex items-center gap-2">
                <Badge value={r.status} />
                <Link className="btn-light" href={`/patient/records/${r.id}`}>{t("Open")}</Link>
                <button className="btn-light" onClick={() => remove(r)}>{t("Delete")}</button>
              </span>
            </li>
          ))}</ul>
        )}</Load>
      </section>
    </Page>
  );
}
