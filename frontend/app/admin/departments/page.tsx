"use client";
import { FormEvent, useState } from "react";
import { Empty, ErrorNote, Load, Page } from "@/components/ui";
import { useFeedback } from "@/components/feedback";
import { api, useApi } from "@/lib/api";
import type { Department } from "@/lib/types";

export default function Departments() {
  const departments = useApi<Department[]>("/departments");
  const [error, setError] = useState("");
  const [editing, setEditing] = useState<number>();
  const { confirm, attempt } = useFeedback();
  async function change(e: FormEvent<HTMLFormElement>, id: number) {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.currentTarget));
    if (await attempt(() => api(`/admin/departments/${id}`, "PUT", body), "Department saved.")) { setEditing(undefined); await departments.reload(); }
  }
  async function remove(d: Department) {
    if (!(await confirm({ title: `Remove ${d.name}?`, body: "Only a department with no doctors or visits can be removed.", action: "Remove", danger: true }))) return;
    await attempt(() => api(`/admin/departments/${d.id}`, "DELETE"), "Department removed.");
    await departments.reload();
  }
  async function add(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    setError("");
    try { await api("/admin/departments", "POST", Object.fromEntries(new FormData(form))); form.reset(); await departments.reload(); }
    catch (err) { setError((err as Error).message); }
  }
  return (
    <Page title="Departments">
      <ErrorNote message={error} />
      <form onSubmit={add} className="card flex flex-wrap gap-2">
        <input name="name" aria-label="Name" className="input !w-56" placeholder="Name" required minLength={2} />
        <input name="description" aria-label="Description" className="input !w-80" placeholder="Description" />
        <button className="btn">Add department</button>
      </form>
      <section className="card">
        <Load {...departments}>{(items) => items.length === 0 ? <Empty>No departments.</Empty>
          : <ul className="divide-y divide-line text-sm">{items.map((d) => (
            <li key={d.id} className="flex flex-wrap items-center gap-2 py-2">{editing === d.id ? (
              <form onSubmit={(e) => change(e, d.id)} className="flex flex-wrap gap-2">
                <input name="name" aria-label="New name" className="input !w-56" defaultValue={d.name} required minLength={2} />
                <input name="description" aria-label="New description" className="input !w-80" defaultValue={d.description} />
                <button className="btn">Save</button><button type="button" className="btn-light" onClick={() => setEditing(undefined)}>Keep as it was</button>
              </form>
            ) : (<>
              <span className="mr-auto"><b>{d.name}</b><span className="muted block">{d.description}</span></span>
              <button className="btn-light" aria-label={`Edit ${d.name}`} onClick={() => setEditing(d.id)}>Edit</button>
              <button className="btn-light" aria-label={`Remove ${d.name}`} onClick={() => remove(d)}>Remove</button>
            </>)}</li>
          ))}</ul>}</Load>
      </section>
    </Page>
  );
}
