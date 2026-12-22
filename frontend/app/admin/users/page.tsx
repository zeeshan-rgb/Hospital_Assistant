"use client";
import { useState } from "react";
import { ErrorNote, Load, Page } from "@/components/ui";
import { api, useApi } from "@/lib/api";

type Row = { id: number; name: string; email: string; role: string; is_active: boolean; doctor_id: number | null; approved: boolean | null; registration_no: string | null };

export default function Users() {
  const users = useApi<Row[]>("/admin/users");
  const [error, setError] = useState("");
  async function act(run: () => Promise<unknown>) {
    setError("");
    try { await run(); await users.reload(); } catch (e) { setError((e as Error).message); }
  }
  return (
    <Page title="Users" hint="Check a doctor's registration number with the medical council before approving.">
      <ErrorNote message={error} />
      <section className="card overflow-x-auto">
        <Load {...users}>{(rows) => (
          <table>
            <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>{rows.map((u) => (
              <tr key={u.id}><td>{u.name}</td><td>{u.email}</td><td>{u.role}{u.registration_no && <span className="muted block">{u.registration_no}</span>}</td>
                <td>{!u.is_active ? "Deactivated" : u.approved === false ? "Awaiting approval" : "Active"}</td>
                <td><div className="flex gap-2">
                  {u.approved === false && <button className="btn" onClick={() => act(() => api(`/admin/doctors/${u.doctor_id}/approve`, "POST"))}>Approve</button>}
                  {u.role !== "admin" && <button className="btn-light" onClick={() => confirm(`${u.is_active ? "Deactivate" : "Activate"} ${u.name}?`) && act(() => api(`/admin/users/${u.id}/active`, "POST", { is_active: !u.is_active }))}>{u.is_active ? "Deactivate" : "Activate"}</button>}
                </div></td></tr>
            ))}</tbody>
          </table>
        )}</Load>
      </section>
    </Page>
  );
}
