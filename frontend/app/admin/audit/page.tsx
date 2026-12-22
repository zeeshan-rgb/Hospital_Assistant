"use client";
import { Empty, Load, Page } from "@/components/ui";
import { useApi, when } from "@/lib/api";

type Entry = { id: number; at: string; actor: string | null; action: string; entity: string; entity_id: number | null; ip: string };

export default function Audit() {
  const log = useApi<Entry[]>("/admin/audit?limit=200");
  return (
    <Page title="Audit log" hint="Latest 200 security-relevant events. No clinical content is recorded here.">
      <section className="card overflow-x-auto">
        <Load {...log}>{(rows) => rows.length === 0 ? <Empty>No events.</Empty> : (
          <table className="stack">
            <thead><tr><th>When</th><th>Who</th><th>Action</th><th>Item</th><th>Address</th></tr></thead>
            <tbody>{rows.map((r) => <tr key={r.id}><td>{when(r.at)}</td><td>{r.actor ?? "—"}</td><td>{r.action}</td><td>{r.entity} {r.entity_id}</td><td>{r.ip}</td></tr>)}</tbody>
          </table>
        )}</Load>
      </section>
    </Page>
  );
}
