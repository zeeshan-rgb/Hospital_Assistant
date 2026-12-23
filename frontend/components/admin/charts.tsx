/* One measure per chart, so one hue throughout. Every figure is also available as text or a table. */
export type Daily = { day: string; appointments: number };
export type Hour = { weekday: number; hour: number; appointments: number };

export const percent = (value: number | null) => (value === null ? "no data" : `${Math.round(value * 100)}%`);
export const shortDay = (iso: string) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function DailyColumns({ data }: { data: Daily[] }) {
  const max = Math.max(1, ...data.map((d) => d.appointments));
  const busy = data.filter((d) => d.appointments > 0);
  return (
    <figure>
      <p className="muted">Highest: {max === 1 && busy.length === 0 ? 0 : max} in a day</p>
      <div className="overflow-x-auto">
        <div className="flex h-40 min-w-full items-end gap-0.5 border-b border-line" role="img" aria-label={`Appointments per day, ${busy.length} days with visits. The table below lists them.`}>
          {data.map((d) => (
            <span key={d.day} title={`${shortDay(d.day)}: ${d.appointments}`} className="flex h-full min-w-[3px] flex-1 items-end hover:bg-subtle">
              <span className="w-full rounded-t bg-accent" style={{ height: `${(d.appointments / max) * 100}%` }} />
            </span>
          ))}
        </div>
      </div>
      <figcaption className="muted mt-1 flex justify-between"><span>{shortDay(data[0].day)}</span><span>{shortDay(data[data.length - 1].day)}</span></figcaption>
      <details className="mt-2 text-sm">
        <summary className="cursor-pointer text-accent-ink">Show as table</summary>
        {busy.length === 0 ? <p className="muted">No visits in this range.</p> : (
          <table className="mt-2"><thead><tr><th>Day</th><th>Appointments</th></tr></thead>
            <tbody>{busy.map((d) => <tr key={d.day}><td>{shortDay(d.day)}</td><td>{d.appointments}</td></tr>)}</tbody></table>
        )}
      </details>
    </figure>
  );
}

export function Bars({ rows }: { rows: { label: string; value: number }[] }) {
  const max = Math.max(1, ...rows.map((r) => r.value));
  return (
    <ul className="space-y-2 text-sm">{rows.map((r) => (
      <li key={r.label} className="grid grid-cols-[9rem_1fr_2.5rem] sm:grid-cols-[14rem_1fr_2.5rem] items-center gap-2">
        <span>{r.label}</span>
        <span className="h-3" aria-hidden><span className="block h-full rounded-r bg-accent" style={{ width: `${(r.value / max) * 100}%` }} /></span>
        <span className="text-right font-medium">{r.value}</span>
      </li>
    ))}</ul>
  );
}

/** Weekday by hour. Darker means busier; the number is written in each cell as well. */
export function PeakHours({ data }: { data: Hour[] }) {
  const hours = data.map((d) => d.hour);
  const columns = Array.from({ length: Math.max(...hours) - Math.min(...hours) + 1 }, (_, i) => Math.min(...hours) + i);
  const max = Math.max(...data.map((d) => d.appointments));
  return (
    <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Appointments by weekday and hour">
      <table className="w-full border-separate border-spacing-0.5 text-center text-xs">
        <thead><tr><th scope="col"><span className="sr-only">Day</span></th>{columns.map((h) => <th key={h} scope="col" className="!text-center">{h}:00</th>)}</tr></thead>
        <tbody>{WEEKDAYS.map((name, weekday) => (
          <tr key={name}><th scope="row">{name}</th>
            {columns.map((h) => {
              const n = data.find((d) => d.weekday === weekday && d.hour === h)?.appointments ?? 0;
              // capped at 45% of the hue so the number stays readable in both themes
              return <td key={h} className="!border-0 !p-1 rounded" title={`${name} ${h}:00: ${n}`}
                style={{ background: n ? `color-mix(in srgb, var(--color-accent) ${15 + (30 * n) / max}%, transparent)` : "var(--color-subtle)" }}>{n || ""}</td>;
            })}
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
}
