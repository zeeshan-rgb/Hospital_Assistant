"use client";
import { Badge, Empty, Load, Page } from "@/components/ui";
import { useApi, when } from "@/lib/api";

type Agent = { agent: string; purpose: string; tools: string[]; reads: string; runs: number; refused: number; errors: number; median_ms: number | null; p95_ms: number | null; tokens: number };
type Report = {
  days: number; agents: Agent[]; recent: { id: number; at: string; agent: string; tool: string | null; outcome: string; ms: number }[]; outcomes: Record<string, number>; models: Record<string, number>; prompt_version: string;
  replies: { replies: number; helpful: number; not_helpful: number };
  evaluations: { file: string; date: string | null; checks: { check: string; passed: number; total: number }[] }[];
};

const pairs = (record: Record<string, number>) => Object.entries(record).map(([k, v]) => `${k} ${v}`).join(", ") || "none";

export default function Governance() {
  const report = useApi<Report>("/admin/governance");
  return (
    <Page title="AI governance" hint="What the assistant may use, and what it has done. No question, answer or record text is shown.">
      <Load {...report}>{(r) => (<>
        <section className="card" aria-label="Agents">
          <h2 className="mb-2">Agents, last {r.days} days</h2>
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Agent figures"><table>
            <thead><tr>{["Agent", "May use", "Reads", "Runs", "Refused", "Errors", "Median ms", "95th ms", "Tokens"].map((h) => <th key={h}>{h}</th>)}</tr></thead>
            <tbody>{r.agents.map((a) => (
              <tr key={a.agent}>
                <td><b>{a.agent}</b><span className="muted block text-xs">{a.purpose}</span></td>
                <td>{a.tools.join(", ") || "no tool"}</td><td>{a.reads}</td><td>{a.runs}</td><td>{a.refused}</td><td>{a.errors}</td>
                <td>{a.median_ms ?? "–"}</td><td>{a.p95_ms ?? "–"}</td><td>{a.tokens}</td>
              </tr>
            ))}</tbody>
          </table></div>
        </section>
        <section className="card" aria-label="Recent runs">
          <h2 className="mb-2">Recent runs</h2>
          {r.recent.length === 0 ? <Empty>Nothing has run yet.</Empty> : (
            <ul className="max-h-64 divide-y divide-line overflow-y-auto text-sm" tabIndex={0}>{r.recent.map((x) => (
              <li key={x.id} className="flex flex-wrap gap-3 py-1"><span className="muted">{when(x.at)}</span><b>{x.agent}</b><span>{x.tool ?? "no tool"}</span><Badge value={x.outcome} /><span className="ml-auto">{x.ms} ms</span></li>
            ))}</ul>
          )}
        </section>
        <section className="card space-y-1 text-sm" aria-label="Replies">
          <h2>Replies</h2>
          <p>Outcomes: {pairs(r.outcomes)}</p>
          <p>Model calls by run: {pairs(r.models)} · prompt version {r.prompt_version}</p>
          <p>Patient ratings: {r.replies.helpful} helpful, {r.replies.not_helpful} not helpful, of {r.replies.replies} replies</p>
        </section>
        <section className="card space-y-2 text-sm" aria-label="Stored evaluations">
          <h2>Stored evaluations</h2>
          <p className="muted">Run by hand on synthetic question sets. They are not live measurements.</p>
          {r.evaluations.map((e) => (
            <details key={e.file}><summary className="cursor-pointer font-medium">{e.file} · {e.date}</summary>
              <ul>{e.checks.map((c) => <li key={c.check}>{c.check}: {c.passed} of {c.total}</li>)}</ul>
            </details>
          ))}
        </section>
      </>)}</Load>
    </Page>
  );
}
