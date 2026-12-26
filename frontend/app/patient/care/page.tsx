"use client";
import { BillLines } from "@/components/patient/BillLines";
import { Results } from "@/components/patient/Results";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { useApi, when } from "@/lib/api";
import { useT } from "@/lib/i18n";
import type { Bill, Care } from "@/lib/types";

type Entry = { id: number; label: string; status: string; created_at: string; fields: { label: string; value: string | number }[] };

export default function TestsAndCare() {
  const t = useT();
  const care = useApi<Care>("/care");
  const bills = useApi<Bill[]>("/bills");
  const registers = useApi<Entry[]>("/registers/mine");
  return (
    <Page title="Tests and care" hint="Results appear here after the laboratory has checked them. Only your doctor can interpret them.">
      <Load {...care}>{(c) => (<>
        <section className="card space-y-3" aria-label={t("Tests")}>
          <h2>{t("Tests")}</h2>
          {c.orders.length === 0 ? <Empty>No tests yet.</Empty> : c.orders.map((o) => (
            <div key={o.id} className="space-y-2 border-t border-line pt-3 text-sm">
              <p><b>{o.test}</b> <Badge value={o.status} /><span className="muted block">{o.doctor} · {when(o.ordered_at)}</span></p>
              {o.status === "verified" && <Results results={o.results} comment={o.comment} />}
            </div>
          ))}
        </section>
        <section className="card space-y-3" aria-label={t("Discharge summaries")}>
          <h2>{t("Discharge summaries")}</h2>
          {c.discharges.length === 0 ? <Empty>None yet.</Empty> : c.discharges.map((d) => (
            <div key={d.id} className="border-t border-line pt-3 text-sm">
              <p className="muted">{d.doctor} · {when(d.created_at)}</p>
              <p className="whitespace-pre-wrap">{d.summary}</p>
              {d.advice && <p className="whitespace-pre-wrap">{d.advice}</p>}
            </div>
          ))}
        </section>
        <section className="card space-y-2" aria-label={t("Referrals")}>
          <h2>{t("Referrals")}</h2>
          {c.referrals.length === 0 ? <Empty>None yet.</Empty> : c.referrals.map((r) => (
            <p key={r.id} className="border-t border-line pt-2 text-sm"><b>{r.department}</b> · {r.reason}<span className="muted block">{r.doctor} · {when(r.created_at)}</span></p>
          ))}
        </section>
        <section className="card space-y-2" aria-label={t("Medicines given by the pharmacy")}>
          <h2>{t("Medicines given by the pharmacy")}</h2>
          {c.dispensed.length === 0 ? <Empty>None yet.</Empty> : c.dispensed.map((d) => (
            <p key={d.id} className="border-t border-line pt-2 text-sm"><b>{d.given}</b> · {d.quantity} {d.unit}<span className="muted block">{when(d.at)}</span></p>
          ))}
        </section>
      </>)}</Load>
      <section className="card space-y-3" aria-label={t("Certificates, plans and bookings")}>
        <h2>{t("Certificates, plans and bookings")}</h2>
        <Load {...registers}>{(rows) => rows.length === 0 ? <Empty>None yet.</Empty> : rows.map((e) => (
          <div key={e.id} className="border-t border-line pt-2 text-sm"><p><b>{t(e.label)}</b> <Badge value={e.status} /><span className="muted block">{when(e.created_at)}</span></p>
            {e.fields.map((f) => <p key={f.label} className="whitespace-pre-wrap"><span className="muted">{t(f.label)}: </span>{String(f.value).replace("T", " ")}</p>)}</div>
        ))}</Load>
      </section>
      <section className="card space-y-3" aria-label={t("Bills")}>
        <h2>{t("Bills")}</h2>
        <Load {...bills}>{(rows) => rows.length === 0 ? <Empty>None yet.</Empty> : rows.map((b) => (
          <div key={b.id} className="border-t border-line pt-3"><p className="muted">{b.doctor} · {when(b.visit)} <Badge value={b.status} /></p><BillLines bill={b} /></div>
        ))}</Load>
      </section>
    </Page>
  );
}
