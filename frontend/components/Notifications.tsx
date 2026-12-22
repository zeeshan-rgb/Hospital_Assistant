"use client";
import { api, useApi, when } from "@/lib/api";
import { Empty, Load } from "./ui";

type Item = { id: number; message: string; is_read: boolean; created_at: string };

export function Notifications() {
  const { data, error, reload } = useApi<Item[]>("/notifications");
  return (
    <section className="card">
      <div className="mb-2 flex items-center justify-between">
        <h2>Notifications</h2>
        {data?.some((n) => !n.is_read) && (
          <button className="btn-light" onClick={async () => { await api("/notifications/read", "POST"); await reload(); }}>Mark all read</button>
        )}
      </div>
      <Load data={data} error={error}>{(items) => items.length === 0 ? <Empty>Nothing new.</Empty> : (
        <ul className="divide-y divide-slate-100 text-sm">
          {items.slice(0, 8).map((n) => (
            <li key={n.id} className={`py-2 ${n.is_read ? "text-slate-500" : "font-medium"}`}>{n.message}<span className="muted block">{when(n.created_at)}</span></li>
          ))}
        </ul>
      )}</Load>
    </section>
  );
}
