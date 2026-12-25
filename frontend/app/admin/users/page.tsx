"use client";
import { Pager } from "@/components/Pager";
import { FormEvent, useEffect, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { ErrorNote, Load, Page } from "@/components/ui";
import { api, PAGE_SIZE, usePaged } from "@/lib/api";
import { roleName, STAFF_ROLES } from "@/lib/types";

type Row = { id: number; name: string; email: string; role: string; is_active: boolean; doctor_id: number | null; approved: boolean | null; registration_no: string | null };

export default function Users() {
  const [query, setQuery] = useState("");
  const users = usePaged<Row>("/admin/users", query.trim() ? `q=${encodeURIComponent(query.trim())}` : "");
  const [error, setError] = useState("");
  const { confirm, attempt } = useFeedback();
  const [link, setLink] = useState<{ name: string; url: string; minutes: number }>();
  async function reset(u: Row) {
    if (!(await confirm({ title: `Create a password reset link for ${u.name}?`, body: "Check who is asking first. Anyone with the link can set this account's password.", action: "Create link" }))) return;
    await act(async () => {
      const { code, minutes } = await api<{ code: string; minutes: number }>(`/admin/users/${u.id}/reset-code`, "POST");
      setLink({ name: u.name, url: `${location.origin}/reset#${code}`, minutes });
    });
  }
  useEffect(() => { setQuery(new URLSearchParams(location.search).get("q") ?? ""); }, []);
  async function addStaff(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    await act(async () => {
      const { name, code, minutes } = await api<{ name: string; code: string; minutes: number }>("/admin/users", "POST", Object.fromEntries(new FormData(form)));
      setLink({ name, url: `${location.origin}/reset#${code}`, minutes });
      form.reset();
    });
  }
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
      {link && (
        <section className="card space-y-2" aria-label="Password reset link">
          <p className="text-sm">Reset link for <b>{link.name}</b>. It works once, for {link.minutes} minutes, and is not shown again.</p>
          <input readOnly aria-label="Reset link" className="input" value={link.url} onFocus={(e) => e.target.select()} />
          <div className="flex gap-2">
            <button className="btn" onClick={() => attempt(() => navigator.clipboard.writeText(link.url), "Link copied.")}>Copy link</button>
            <button className="btn-light" onClick={() => setLink(undefined)}>Done</button>
          </div>
        </section>
      )}
      <form onSubmit={addStaff} className="card flex flex-wrap items-end gap-3" aria-label="Add a staff account">
        <label className="text-sm">Full name<input className="input mt-1 block" name="full_name" required minLength={2} maxLength={120} /></label>
        <label className="text-sm">Email address<input className="input mt-1 block" name="email" type="email" required /></label>
        <label className="text-sm">Job
          <select className="input mt-1 block capitalize" name="role">{STAFF_ROLES.map((r) => <option key={r} value={r}>{roleName(r)}</option>)}</select>
        </label>
        <button className="btn">Add staff account</button>
        <p className="muted w-full text-xs">You get a one-time link to give them; they choose their own password.</p>
      </form>
      <input type="search" aria-label="Filter users" className="input max-w-sm" placeholder="Filter by name, email or role" value={query} onChange={(e) => setQuery(e.target.value)} />
      <section className="card overflow-x-auto">
        <Load {...users}>{(rows) => rows.length === 0 ? <p className="muted py-4 text-center">No matching users.</p> : (
          <table className="stack">
            <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>{rows.map((u) => (
              <tr key={u.id}><td>{u.name}</td><td>{u.email}</td><td>{roleName(u.role)}{u.registration_no && <span className="muted block">{u.registration_no}</span>}</td>
                <td>{!u.is_active ? "Deactivated" : u.approved === false ? "Awaiting approval" : "Active"}</td>
                <td><div className="flex gap-2">
                  {u.approved === false && <button className="btn" onClick={() => act(() => api(`/admin/doctors/${u.doctor_id}/approve`, "POST"))}>Approve</button>}
                  {u.role !== "admin" && <button className="btn-light" onClick={() => toggle(u)}>{u.is_active ? "Deactivate" : "Activate"}</button>}
                  {u.role !== "admin" && u.is_active && <button className="btn-light" onClick={() => reset(u)}>Reset password</button>}
                </div></td></tr>
            ))}</tbody>
          </table>
        )}</Load>
        <Pager page={users.page} size={PAGE_SIZE} total={users.total} onPage={users.setPage} />
      </section>
    </Page>
  );
}
