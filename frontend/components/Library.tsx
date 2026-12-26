"use client";
import { FormEvent, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { Badge, Empty, ErrorNote, Load, Page } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import type { User } from "@/lib/types";

type Source = { id: number; title: string; publisher: string; url: string; licence: string; status: string; paragraphs: number };
type Hit = { source_id: number; title: string; publisher: string; url: string; licence: string; paragraph: number; text: string };

export function Library() {
  const me = useApi<User>("/auth/me");
  const sources = useApi<Source[]>("/library");
  const [hits, setHits] = useState<Hit[]>();
  const [error, setError] = useState("");
  const { attempt } = useFeedback();
  const admin = me.data?.role === "admin";

  async function search(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const q = String(new FormData(e.currentTarget).get("q"));
    setError("");
    try { setHits(await api<Hit[]>(`/library/search?q=${encodeURIComponent(q)}`)); }
    catch (err) { setError((err as Error).message); }
  }
  async function add(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    if (await attempt(() => api("/library", "POST", Object.fromEntries(new FormData(form))), "Added. Approve it before it can be searched.")) {
      form.reset();
      await sources.reload();
    }
  }
  async function decide(source: Source, action: "approve" | "withdraw") {
    await attempt(() => api(`/library/${source.id}/${action}`, "POST"), action === "approve" ? "Approved." : "Withdrawn.");
    await sources.reload();
  }

  return (
    <Page title="Research library" hint="Searches only sources an administrator has approved, and quotes them as written.">
      <form onSubmit={search} className="card flex gap-2" role="search">
        <input name="q" aria-label="Search the library" className="input" minLength={3} maxLength={200} required placeholder="Words to look for" />
        <button className="btn">Search</button>
      </form>
      <ErrorNote message={error} />
      {hits && (
        <section className="card space-y-3" aria-label="Results">
          <h2>Results</h2>
          {hits.length === 0 ? <Empty>No approved source covers this.</Empty> : hits.map((h) => (
            <blockquote key={`${h.source_id}-${h.paragraph}`} className="border-t border-line pt-2 text-sm">
              <p className="whitespace-pre-wrap">{h.text}</p>
              <footer className="muted">{h.title}, {h.publisher}, paragraph {h.paragraph}. Licence: {h.licence}. {h.url && <a className="link" href={h.url} target="_blank" rel="noreferrer">Source</a>}</footer>
            </blockquote>
          ))}
        </section>
      )}
      <section className="card" aria-label="Sources">
        <h2 className="mb-2">Sources</h2>
        <Load {...sources}>{(rows) => rows.length === 0 ? <Empty>No sources yet.</Empty> : (
          <ul className="divide-y divide-line text-sm">{rows.map((s) => (
            <li key={s.id} className="flex flex-wrap items-center gap-2 py-2">
              <span className="mr-auto"><b>{s.title}</b><span className="muted block">{s.publisher} · {s.paragraphs} paragraphs</span></span>
              <Badge value={s.status} />
              {admin && s.status === "pending" && <button className="btn-light" onClick={() => decide(s, "approve")}>Approve</button>}
              {admin && s.status === "approved" && <button className="btn-light" onClick={() => decide(s, "withdraw")}>Withdraw</button>}
            </li>
          ))}</ul>
        )}</Load>
      </section>
      {admin && (
        <form onSubmit={add} className="card grid gap-3 sm:grid-cols-2" aria-label="Add a source">
          <h2 className="sm:col-span-2">Add a source</h2>
          <input name="title" aria-label="Title" className="input" placeholder="Title" required minLength={3} />
          <input name="publisher" aria-label="Publisher" className="input" placeholder="Publisher" required minLength={2} />
          <input name="url" aria-label="Link" className="input" type="url" placeholder="Link (optional)" />
          <input name="licence" aria-label="Licence or permission" className="input" placeholder="Licence or permission to use it" required minLength={2} />
          <textarea name="body" aria-label="Text" className="input sm:col-span-2" rows={6} placeholder="Paste the text. Leave a blank line between paragraphs." required minLength={40} maxLength={60000} />
          <div className="sm:col-span-2"><button className="btn">Add source</button></div>
        </form>
      )}
    </Page>
  );
}
