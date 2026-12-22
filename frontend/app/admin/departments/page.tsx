"use client";
import { FormEvent, useState } from "react";
import { Empty, ErrorNote, Load, Page } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import type { Department } from "@/lib/types";

export default function Departments() {
  const departments = useApi<Department[]>("/departments");
  const [error, setError] = useState("");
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
          : <ul className="divide-y divide-slate-100 text-sm">{items.map((d) => <li key={d.id} className="py-2"><b>{d.name}</b><span className="muted block">{d.description}</span></li>)}</ul>}</Load>
      </section>
    </Page>
  );
}
