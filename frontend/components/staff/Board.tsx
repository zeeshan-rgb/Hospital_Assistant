"use client";
import { Empty, Load, Page } from "@/components/ui";
import { useApi, useRefresh } from "@/lib/api";

type Row = { department: string; now: string[]; waiting: string[] };

/** For a screen in the waiting room: token numbers only. */
export function Board() {
  const board = useApi<Row[]>("/queue/board");
  useRefresh(board.reload, 5);
  return (
    <Page title="Waiting room" hint="Token numbers only, so this screen can face the waiting room.">
      <Load {...board}>{(rows) => rows.length === 0 ? <Empty>Nobody is waiting.</Empty> : (
        <div className="grid gap-4 md:grid-cols-2">{rows.map((d) => (
          <section key={d.department} className="card space-y-3" aria-label={d.department}>
            <h2>{d.department}</h2>
            <div><p className="muted">With the doctor</p><p className="text-4xl font-bold">{d.now.join("  ") || "–"}</p></div>
            <div><p className="muted">Waiting</p><p className="flex flex-wrap gap-3 text-2xl">{d.waiting.length ? d.waiting.map((n) => <span key={n}>{n}</span>) : "–"}</p></div>
          </section>
        ))}</div>
      )}</Load>
    </Page>
  );
}
