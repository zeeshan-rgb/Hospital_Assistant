"use client";
import Link from "next/link";
import { FormEvent, useEffect, useRef, useState } from "react";
import { useFeedback } from "@/components/feedback";
import { ErrorNote, Page } from "@/components/ui";
import { api, useApi } from "@/lib/api";
import type { Reply } from "@/lib/types";

type Message = { id: number; role: string; content: string; meta: Partial<Reply> };
type Session = { id: number; title: string };
const LOCALE = { en: "en-IN", hi: "hi-IN", te: "te-IN" } as const;
type Lang = keyof typeof LOCALE;

/* The Web Speech API has no TypeScript types in the standard library. */
type Recognition = { lang: string; onresult: (e: { results: { 0: { transcript: string } }[] }) => void; onerror: () => void; onend: () => void; start: () => void };

export default function Assistant() {
  const sessions = useApi<Session[]>("/assistant/sessions");
  const [active, setActive] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [text, setText] = useState("");
  const [language, setLanguage] = useState<Lang>("en");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const { confirm, attempt } = useFeedback();

  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [messages]);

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

  async function remove() {
    if (!active || !(await confirm({ title: "Delete this conversation?", body: "This cannot be undone.", action: "Delete", danger: true }))) return;
    if (await attempt(() => api(`/assistant/sessions/${active}`, "DELETE"), "Conversation deleted.")) await open(null);
    await sessions.reload();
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

  return (
    <Page title="Care Concierge" hint="General education with sources. It does not diagnose or prescribe. In an emergency call 112.">
      <div className="flex flex-wrap items-center gap-2">
        <select aria-label="Conversation" className="input !w-64" value={active ?? ""} onChange={(e) => void open(e.target.value ? Number(e.target.value) : null)}>
          <option value="">New conversation</option>
          {sessions.data?.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
        </select>
        <select aria-label="Language" className="input !w-36" value={language} onChange={(e) => setLanguage(e.target.value as Lang)}>
          <option value="en">English</option><option value="hi">हिन्दी</option><option value="te">తెలుగు</option>
        </select>
        {active && <button className="btn-light" onClick={remove}>Delete conversation</button>}
        <Link className="btn-light" href="/patient/appointments">Book an appointment</Link>
      </div>
      <div className="card space-y-3" aria-live="polite">
        {messages.length === 0 && <p className="muted">Try: “What is HbA1c?” or “What does hypertension mean?”</p>}
        {messages.map((m) => m.role === "user" ? (
          <p key={m.id} className="ml-auto w-fit max-w-[80%] rounded-xl bg-primary px-4 py-2 text-sm text-white">{m.content}</p>
        ) : (
          <article key={m.id} className={`max-w-[90%] rounded-xl px-4 py-3 text-sm ${m.meta.kind === "emergency" ? "border-2 border-danger bg-danger-soft font-medium" : "bg-subtle"}`}>
            <p className="whitespace-pre-wrap">{m.content}</p>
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
            <div className="mt-2 flex items-center justify-between gap-2">
              <span className="muted">{m.meta.notice}</span>
              <button className="btn-light" onClick={() => speak(m.content)}>Read aloud</button>
            </div>
          </article>
        ))}
        <div ref={end} />
      </div>
      <ErrorNote message={error} />
      <form onSubmit={send} className="flex gap-2">
        <input aria-label="Your question" className="input" value={text} maxLength={2000} onChange={(e) => setText(e.target.value)} placeholder="Ask a health question" />
        <button type="button" className="btn-light" onClick={listen} disabled={listening}>{listening ? "Listening…" : "Speak"}</button>
        <button className="btn" disabled={busy || !text.trim()}>{busy ? "Thinking…" : "Send"}</button>
      </form>
    </Page>
  );
}
