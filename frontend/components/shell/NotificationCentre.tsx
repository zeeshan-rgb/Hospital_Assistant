"use client";
import { Bell } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api, useApi, when } from "@/lib/api";
import { useFeedback } from "../feedback";

type Item = { id: number; message: string; is_read: boolean; created_at: string };

export function NotificationCentre() {
  const { data, reload } = useApi<Item[]>("/notifications");
  const { attempt } = useFeedback();
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const unread = data?.filter((n) => !n.is_read).length ?? 0;

  useEffect(() => {  // polled: a push channel is not justified for this volume
    const timer = setInterval(() => { if (!document.hidden) void reload(); }, 30_000);
    return () => clearInterval(timer);
  }, [reload]);
  useEffect(() => {
    if (!open) return;
    const away = (e: Event) => { if (e instanceof KeyboardEvent ? e.key === "Escape" : !box.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("pointerdown", away); document.addEventListener("keydown", away);
    return () => { document.removeEventListener("pointerdown", away); document.removeEventListener("keydown", away); };
  }, [open]);

  return (
    <div ref={box} className="relative">
      <button className="icon-btn relative" aria-expanded={open} aria-label={`Notifications, ${unread} unread`} onClick={() => { setOpen(!open); void reload(); }}>
        <Bell className="size-5" />
        {unread > 0 && <span className="absolute right-1 top-1 min-w-4 rounded-full bg-primary px-1 text-[10px] font-semibold leading-4 text-white">{unread}</span>}
      </button>
      {open && (
        <div className="page-enter fixed inset-x-3 top-14 z-40 rounded-2xl border border-line bg-surface p-3 shadow-card sm:absolute sm:inset-x-auto sm:right-0 sm:top-11 sm:w-96">
          <div className="mb-2 flex items-center justify-between">
            <h2>Notifications</h2>
            {unread > 0 && <button className="btn-light" onClick={() => attempt(async () => { await api("/notifications/read", "POST"); await reload(); })}>Mark all read</button>}
          </div>
          {!data?.length ? <p className="muted py-6 text-center">Nothing new.</p> : (
            <ul className="max-h-80 divide-y divide-line overflow-y-auto text-sm">
              {data.map((n) => <li key={n.id} className={`py-2 ${n.is_read ? "text-muted" : "font-medium"}`}>{n.message}<span className="block text-xs text-muted">{when(n.created_at)}</span></li>)}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
