import { when } from "@/lib/api";
import type { Observation } from "@/lib/types";

const show = (o: Observation) => [
  o.systolic !== null || o.diastolic !== null ? `Blood pressure ${o.systolic ?? "–"}/${o.diastolic ?? "–"} mmHg` : "",
  o.pulse !== null ? `Pulse ${o.pulse} /min` : "",
  o.temperature_c !== null ? `Temperature ${o.temperature_c} °C` : "",
  o.spo2 !== null ? `SpO₂ ${o.spo2}%` : "",
  o.weight_kg !== null ? `Weight ${o.weight_kg} kg` : "",
  o.height_cm !== null ? `Height ${o.height_cm} cm` : "",
  o.note,
].filter(Boolean).join(" · ");

/** As recorded. Nothing here says whether a value is normal. */
export function Observations({ entries, onCorrect }: { entries: Observation[]; onCorrect?: (entry: Observation) => void }) {
  if (entries.length === 0) return null;
  return (
    <section className="card mb-4" aria-label="Nursing observations">
      <h2 className="mb-2">Nursing observations</h2>
      <ul className="divide-y divide-line text-sm">{entries.map((o) => (
        <li key={o.id} className="flex flex-wrap items-center gap-2 py-2">
          <div className="min-w-0 flex-1">
            <p className={o.replaced ? "text-muted line-through" : ""}>{show(o)}</p>
            <p className="muted text-xs">{o.author} · {when(o.at)}{o.replaced && " · replaced"}{o.replaces_id && " · correction"}</p>
          </div>
          {onCorrect && !o.replaced && <button className="btn-light" onClick={() => onCorrect(o)}>Correct</button>}
        </li>
      ))}</ul>
    </section>
  );
}
