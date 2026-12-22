"use client";
import { CornerDownLeft, Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { Doctor, Role } from "@/lib/types";
import type { NavItem } from "./nav";

type Command = { group: string; label: string; hint?: string; run: () => void };

/** Ctrl+K: navigate, run actions, and search the records this role is allowed to list. */
export function CommandPalette({ open, onClose, role, items, actions }:
  { open: boolean; onClose: () => void; role: Role; items: NavItem[]; actions: Command[] }) {
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const [records, setRecords] = useState<Command[]>([]);

  useEffect(() => {
    if (!open) { dialog.current?.close(); return; }
    dialog.current?.showModal(); setQuery(""); setActive(0);
  }, [open]);
  const serverQuery = role === "admin" ? query : "";
  useEffect(() => {
    if (!open) return;
    const go = (href: string) => () => router.push(href);
    const load = async () => {
      const found: Command[] = [];
      if (role === "patient") for (const d of await api<Doctor[]>("/doctors"))
        found.push({ group: "Doctors", label: d.name, hint: [d.specialization, d.department].filter(Boolean).join(" · "), run: go(`/patient/appointments?doctor=${d.id}`) });
      if (role === "doctor") for (const p of await api<{ id: number; name: string }[]>("/doctor/patients"))
        found.push({ group: "Patients", label: p.name, run: go(`/doctor/patients/${p.id}`) });
      if (role === "admin" && serverQuery.trim()) for (const u of await api<{ name: string; email: string; role: string }[]>(`/admin/users?limit=12&q=${encodeURIComponent(serverQuery.trim().split(/\s+/)[0])}`))
        found.push({ group: "People", label: u.name, hint: `${u.role} · ${u.email}`, run: go(`/admin/users?q=${encodeURIComponent(u.email)}`) });
      return found;
    };
    let stale = false;
    load().then((found) => { if (!stale) setRecords(found); }).catch(() => { if (!stale) setRecords([]); });
    return () => { stale = true; };
  }, [open, role, router, serverQuery]);

  const results = useMemo(() => {
    const words = query.toLowerCase().split(/\s+/).filter(Boolean);
    const pages = items.map((i) => ({ group: "Go to", label: i.label, run: () => router.push(i.href) }));
    const all: Command[] = [...pages, ...actions, ...(words.length ? records : [])];
    return all.filter((c) => words.every((w) => `${c.label} ${c.hint ?? ""}`.toLowerCase().includes(w))).slice(0, 12);
  }, [query, items, actions, records, router]);

  function choose(command?: Command) { if (command) { onClose(); command.run(); } }

  return (
    <dialog ref={dialog} onClose={onClose} onClick={(e) => e.target === dialog.current && onClose()} aria-label="Search and commands" className="mt-[12vh] w-[min(36rem,94vw)]">
      <div className="flex items-center gap-2 border-b border-line px-4">
        <Search className="size-4 text-muted" />
        <input className="w-full bg-transparent py-3 text-sm outline-none" placeholder="Search pages, people and actions" autoFocus
          role="combobox" aria-expanded="true" aria-controls="palette-list" aria-activedescendant={results[active] ? `palette-${active}` : undefined} aria-label="Search"
          value={query} onChange={(e) => { setQuery(e.target.value); setActive(0); }}
          onKeyDown={(e) => {
            if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, results.length - 1)); }
            if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
            if (e.key === "Enter") { e.preventDefault(); choose(results[active]); }
          }} />
      </div>
      <ul id="palette-list" role="listbox" aria-label="Results" className="max-h-80 overflow-y-auto p-2">
        {results.length === 0 && <li className="muted px-3 py-6 text-center">No matches.</li>}
        {results.map((c, i) => (
          <li key={`${c.group}-${c.label}-${i}`} id={`palette-${i}`} role="option" aria-selected={i === active}
            onMouseEnter={() => setActive(i)} onClick={() => choose(c)}
            className={`flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2 text-sm ${i === active ? "bg-accent-soft" : ""}`}>
            <span className="w-16 shrink-0 text-xs text-muted">{c.group}</span>
            <span className="min-w-0 flex-1 truncate">{c.label}{c.hint && <span className="text-muted"> · {c.hint}</span>}</span>
            {i === active && <CornerDownLeft className="size-4 text-muted" />}
          </li>
        ))}
      </ul>
    </dialog>
  );
}
