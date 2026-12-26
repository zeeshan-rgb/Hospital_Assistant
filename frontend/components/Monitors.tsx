"use client";
import { useFeedback } from "@/components/feedback";
import { api, useApi, useRefresh } from "@/lib/api";

type Monitor = { id: number; device: string; label: string; unit: string; stopped_at: string | null; readings: { minute: number; value: number | null }[] };

/** A line that breaks where readings are missing. No limits, colours or alarms. */
function Trace({ monitor }: { monitor: Monitor }) {
  const values = monitor.readings.flatMap((r) => (r.value === null ? [] : [r.value]));
  if (!values.length) return <p className="muted">No readings yet. One arrives each minute.</p>;
  const low = Math.min(...values), span = Math.max(...values) - low || 1;
  const step = 300 / Math.max(monitor.readings.length - 1, 1);
  const points = monitor.readings.map((r, i) => (r.value === null ? null : `${(i * step).toFixed(1)},${(36 - ((r.value - low) / span) * 32).toFixed(1)}`));
  const runs = points.reduce<string[][]>((all, p) => (p === null ? [...all, []] : [...all.slice(0, -1), [...all[all.length - 1], p]]), [[]]);
  const gaps = monitor.readings.length - values.length;
  return (<>
    <svg viewBox="0 0 300 40" className="h-10 w-full max-w-md text-accent" role="img" aria-label={`${monitor.label} trace`}>
      {runs.filter((r) => r.length).map((r, i) => r.length === 1
        ? <circle key={i} cx={r[0].split(",")[0]} cy={r[0].split(",")[1]} r="1.5" fill="currentColor" />
        : <polyline key={i} points={r.join(" ")} fill="none" stroke="currentColor" strokeWidth="1.5" />)}
    </svg>
    <p className="muted">Latest {values.at(-1)} {monitor.unit} · lowest {low}, highest {Math.max(...values)} · {gaps} missing of {monitor.readings.length} minutes</p>
  </>);
}

export function Monitors({ admissionId, nurse }: { admissionId: number; nurse?: boolean }) {
  const base = `/${nurse ? "nursing" : "doctor"}/admissions/${admissionId}/monitors`;
  const list = useApi<Monitor[]>(base);
  const { attempt } = useFeedback();
  useRefresh(list.reload, 30);
  async function run(path: string, body?: unknown) {
    await attempt(() => api(path, "POST", body));
    await list.reload();
  }
  return (
    <div className="space-y-2" role="group" aria-label="Monitors">
      <p className="text-xs font-semibold text-warning-ink">Simulated monitors. These are not real readings.</p>
      {list.data?.map((m) => (
        <div key={m.id} className="text-sm">
          <p><b>{m.label}</b>{m.stopped_at ? <span className="muted"> · stopped</span>
            : nurse && <button className="btn-light ml-2 !py-0.5" onClick={() => run(`/nursing/monitors/${m.id}/stop`)}>Stop</button>}</p>
          <Trace monitor={m} />
        </div>
      ))}
      {nurse && (
        <div className="flex flex-wrap gap-2">
          {[["pulse", "Pulse"], ["oxygen", "Oxygen"], ["temperature", "Temperature"]]
            .filter(([device]) => !list.data?.some((m) => m.device === device && !m.stopped_at))
            .map(([device, label]) => <button key={device} className="btn-light !py-1" onClick={() => run(base, { device })}>Connect {label.toLowerCase()}</button>)}
        </div>
      )}
    </div>
  );
}
