"use client";
import { Mic, Plus, ThumbsDown, ThumbsUp, Trash2, Volume2 } from "lucide-react";
import Link from "next/link";
import { FormEvent, useEffect, useRef, useState } from "react";
import { ToolCards } from "@/components/concierge/ToolCards";
import { useFeedback } from "@/components/feedback";
import { ErrorNote, Page } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";
import type { Reply } from "@/lib/types";

type Message = { id: number; role: string; content: string; meta: Partial<Reply> };
type Session = { id: number; title: string; created_at: string };
const LOCALE = { en: "en-IN", hi: "hi-IN", te: "te-IN" } as const;
type Lang = keyof typeof LOCALE;
const EXAMPLES = ["What is HbA1c?", "Show my appointments", "Book an appointment with a cardiologist", "Show my reports", "Show my medicines"];

/* The Web Speech API has no TypeScript types in the standard library. */
type Recognition = { lang: string; onresult: (e: { results: { 0: { transcript: string } }[] }) => void; onerror: () => void; onend: () => void; start: () => void };

export default function Assistant() {
  const [search, setSearch] = useState("");
  const sessions = useApi<Session[]>(`/assistant/sessions?q=${encodeURIComponent(search.trim())}`);
  const tools = useApi<{ name: string; description: string }[]>("/assistant/tools");
  const [active, setActive] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [text, setText] = useState("");
  const [language, setLanguage] = useState<Lang>("en");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const { confirm, attempt } = useFeedback();

  useEffect(() => { if (messages.length) end.current?.scrollIntoView({ block: "nearest" }); }, [messages, busy]);

  async function open(id: number | null) {
    setActive(id); setError("");
    setMessages([]);
    if (id) await attempt(async () => setMessages(await api<Message[]>(`/assistant/sessions/${id}/messages`)));
  }

  async function send(e: FormEvent) {
    e.preventDefault();
    const question = text.trim();
    if (!question || busy) return;
    setBusy(true); setError("");
    try {
      const id = active ?? (await api<Session>("/assistant/sessions", "POST")).id;
      setActive(id);
      await api(`/assistant/sessions/${id}/messages`, "POST", { message: question, language });
      setText("");
      setMessages(await api<Message[]>(`/assistant/sessions/${id}/messages`));
      await sessions.reload();
    } catch (err) { setError((err as Error).message); }
    setBusy(false);
  }

  async function remove(s: Session) {
    if (!(await confirm({ title: "Delete this conversation?", body: `“${s.title}” cannot be recovered.`, action: "Delete", danger: true }))) return;
    if (await attempt(() => api(`/assistant/sessions/${s.id}`, "DELETE"), "Conversation deleted.") && s.id === active) await open(null);
    await sessions.reload();
  }

  async function rate(m: Message, rating: "up" | "down") {
    const next = m.meta.feedback === rating ? "none" : rating;
    if (await attempt(() => api(`/assistant/sessions/${active}/messages/${m.id}/feedback`, "PUT", { rating: next }))) {
      setMessages((all) => all.map((x) => (x.id === m.id ? { ...x, meta: { ...x.meta, feedback: next } } : x)));
    }
  }

  function listen() {
    const w = window as unknown as Record<string, (new () => Recognition) | undefined>;
    const Recognizer = w.SpeechRecognition ?? w.webkitSpeechRecognition;
    if (!Recognizer) return setError("Voice input is not supported in this browser. Please type your question.");
    const r = new Recognizer();
    r.lang = LOCALE[language];
    r.onresult = (e) => setText(e.results[0][0].transcript);  // the user reviews it before sending
    r.onerror = () => setError("I couldn't hear that. Please try again or type your question.");
    r.onend = () => setListening(false);
    setListening(true); r.start();
  }

  function speak(content: string) {
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(content);
    u.lang = LOCALE[language];
    speechSynthesis.speak(u);
  }

  const history = (
    <div className="space-y-2">
      <button className="btn w-full" onClick={() => void open(null)}><Plus className="size-4" />New conversation</button>
      <input type="search" aria-label="Search conversations" placeholder="Search conversations" className="input" value={search} onChange={(e) => setSearch(e.target.value)} />
      {sessions.data?.length === 0 && <p className="muted">{search.trim() ? "No conversations match." : "No conversations yet."}</p>}
      <ul className="max-h-[50vh] space-y-1 overflow-y-auto">
        {sessions.data?.map((s) => (
          <li key={s.id} className={`flex items-center gap-1 rounded-lg ${s.id === active ? "bg-accent-soft" : "hover:bg-subtle"}`}>
            <button className="min-w-0 flex-1 cursor-pointer px-3 py-2 text-left text-sm" aria-current={s.id === active || undefined} onClick={() => void open(s.id)}>
              <span className="block truncate font-medium">{s.title}</span><span className="muted text-xs">{when(s.created_at)}</span>
            </button>
            <button className="icon-btn" aria-label={`Delete conversation: ${s.title}`} onClick={() => void remove(s)}><Trash2 className="size-4" /></button>
          </li>
        ))}
      </ul>
    </div>
  );

  return (
    <Page title="Care Concierge" hint="General education with sources, and help with your own records. It does not diagnose or prescribe. In an emergency call 112.">
      <div className="grid items-start gap-4 lg:grid-cols-[15rem_minmax(0,1fr)] xl:grid-cols-[15rem_minmax(0,1fr)_15rem]">
        <aside aria-label="Conversations" className="card !p-3">
          <div className="hidden lg:block">{history}</div>
          <details className="lg:hidden"><summary className="cursor-pointer text-sm font-semibold">Conversations</summary><div className="mt-2">{history}</div></details>
        </aside>

        <section aria-label="Chat" className="card flex min-w-0 flex-col gap-3 !p-3">
          <div className="max-h-[60vh] min-h-64 space-y-3 overflow-y-auto" aria-live="polite" tabIndex={0}>
            {messages.length === 0 && !busy && <p className="muted p-2">Ask about a medical term, or about your appointments, reports and medicines.</p>}
            {messages.map((m) => m.role === "user" ? (
              <p key={m.id} className="ml-auto w-fit max-w-[85%] rounded-xl bg-primary px-4 py-2 text-sm text-white">{m.content}</p>
            ) : (
              <article key={m.id} className={`max-w-[95%] rounded-xl px-4 py-3 text-sm ${m.meta.kind === "emergency" ? "border-2 border-danger bg-danger-soft font-medium" : "bg-subtle"}`}>
                <p className="whitespace-pre-wrap">{m.content}</p>
                <ToolCards items={m.meta.items} proposals={m.meta.proposals} />
                {m.meta.kind === "restricted" && <Link className="btn-light mt-2" href="/patient/appointments">Book an appointment</Link>}
                {!!m.meta.references?.length && (
                  <details className="mt-2"><summary className="cursor-pointer text-accent-ink">Sources ({m.meta.references.length})</summary>
                    {m.meta.references.map((r) => (
                      <blockquote key={r.chunk_id} className="mt-2 border-l-2 border-accent pl-3">
                        <b>{r.title}</b>, page {r.page}<span className="muted block">{r.publisher} · {r.published_on} · v{r.version}</span>
                        {/^https?:\/\//.test(r.source_url) && <a className="underline" href={r.source_url} target="_blank" rel="noreferrer">Open source</a>}
                        <p className="mt-1">{r.text}</p>
                      </blockquote>
                    ))}
                  </details>
                )}
                <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                  <span className="muted">{m.meta.notice}</span>
                  <span className="flex gap-1">
                    <button className="icon-btn" aria-label="Read aloud" onClick={() => speak(m.content)}><Volume2 className="size-4" /></button>
                    <button className={`icon-btn ${m.meta.feedback === "up" ? "!bg-accent-soft !text-accent-ink" : ""}`} aria-label="Helpful" aria-pressed={m.meta.feedback === "up"} onClick={() => void rate(m, "up")}><ThumbsUp className="size-4" /></button>
                    <button className={`icon-btn ${m.meta.feedback === "down" ? "!bg-accent-soft !text-accent-ink" : ""}`} aria-label="Not helpful" aria-pressed={m.meta.feedback === "down"} onClick={() => void rate(m, "down")}><ThumbsDown className="size-4" /></button>
                  </span>
                </div>
              </article>
            ))}
            {busy && <p role="status" className="muted animate-pulse px-2">Checking the approved sources and your records…</p>}
            <div ref={end} />
          </div>
          <ErrorNote message={error} />
          <form onSubmit={send} className="flex flex-wrap gap-2">
            <input ref={input} aria-label="Your question" className="input !w-full sm:!w-auto sm:flex-1" value={text} maxLength={2000} onChange={(e) => setText(e.target.value)} placeholder="Ask a question" />
            <select aria-label="Language" className="input !w-28" value={language} onChange={(e) => setLanguage(e.target.value as Lang)}>
              <option value="en">English</option><option value="hi">हिन्दी</option><option value="te">తెలుగు</option>
            </select>
            <button type="button" className="btn-light" onClick={listen} disabled={listening}><Mic className="size-4" />{listening ? "Listening…" : "Speak"}</button>
            <button className="btn" disabled={busy || !text.trim()}>{busy ? "Thinking…" : "Send"}</button>
          </form>
        </section>

        <aside aria-label="What the concierge can do" className="card space-y-3 !p-3 text-sm lg:col-start-2 xl:col-start-auto">
          <h2>Try asking</h2>
          <div className="flex flex-wrap gap-2 xl:flex-col">
            {EXAMPLES.map((q) => <button key={q} className="btn-light !justify-start text-left" onClick={() => { setText(q); input.current?.focus(); }}>{q}</button>)}
          </div>
          <h2 className="pt-2">It can</h2>
          <ul className="muted list-disc space-y-1 pl-4">
            <li>Explain medical terms from approved documents</li>
            {tools.data?.map((t) => <li key={t.name}>{t.description}</li>)}
          </ul>
          <p className="rounded-lg bg-danger-soft p-2 font-medium text-danger-ink">Emergency: call 112 or 108.</p>
        </aside>
      </div>
    </Page>
  );
}
