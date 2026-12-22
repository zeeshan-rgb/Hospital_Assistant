"use client";
import { useEffect, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { ErrorNote, Load, Page } from "@/components/ui";
import { api, useApi } from "@/lib/api";

type Row = { id: number; name: string; email: string; role: string; is_active: boolean; doctor_id: number | null; approved: boolean | null; registration_no: string | null };

export default function Users() {
  const users = useApi<Row[]>("/admin/users");
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const { confirm } = useFeedback();
  useEffect(() => { setQuery(new URLSearchParams(location.search).get("q") ?? ""); }, []);
  async function toggle(u: Row) {
    const verb = u.is_active ? "Deactivate" : "Activate";
    if (await confirm({ title: `${verb} ${u.name}?`, body: u.is_active ? "They are signed out immediately." : undefined, action: verb, danger: u.is_active }))
      await act(() => api(`/admin/users/${u.id}/active`, "POST", { is_active: !u.is_active }));
  }
  async function act(run: () => Promise<unknown>) {
    setError("");
    try { await run(); await users.reload(); } catch (e) { setError((e as Error).message); }
  }
  return (
    <Page title="Users" hint="Check a doctor's registration number with the medical council before approving.">
      <ErrorNote message={error} />
      <input type="search" aria-label="Filter users" className="input max-w-sm" placeholder="Filter by name, email or role" value={query} onChange={(e) => setQuery(e.target.value)} />
      <section className="card overflow-x-auto">
        <Load {...users}>{(rows) => (
          <table className="stack">
            <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>{rows.filter((u) => `${u.name} ${u.email} ${u.role}`.toLowerCase().includes(query.toLowerCase())).map((u) => (
              <tr key={u.id}><td>{u.name}</td><td>{u.email}</td><td>{u.role}{u.registration_no && <span className="muted block">{u.registration_no}</span>}</td>
                <td>{!u.is_active ? "Deactivated" : u.approved === false ? "Awaiting approval" : "Active"}</td>
                <td><div className="flex gap-2">
                  {u.approved === false && <button className="btn" onClick={() => act(() => api(`/admin/doctors/${u.doctor_id}/approve`, "POST"))}>Approve</button>}
                  {u.role !== "admin" && <button className="btn-light" onClick={() => toggle(u)}>{u.is_active ? "Deactivate" : "Activate"}</button>}
                </div></td></tr>
            ))}</tbody>
          </table>
        )}</Load>
      </section>
    </Page>
  );
}
