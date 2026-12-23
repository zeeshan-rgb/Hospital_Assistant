"use client";
import { useT } from "@/lib/i18n";
import { CheckCircle2, TriangleAlert, X } from "lucide-react";
import { createContext, FormEvent, ReactNode, useCallback, useContext, useEffect, useRef, useState } from "react";

type Ask = { title: string; body?: string; action: string; danger?: boolean; typeToConfirm?: string };
type Toast = { id: number; text: string; error: boolean };
type Feedback = {
  confirm: (ask: Ask) => Promise<boolean>;
  toast: (text: string, error?: boolean) => void;
  /** Runs a request and always tells the user the outcome. Returns true when it worked. */
  attempt: (run: () => Promise<unknown>, success?: string) => Promise<boolean>;
};

const Context = createContext<Feedback | null>(null);
export const useFeedback = () => {
  const value = useContext(Context);
  if (!value) throw new Error("useFeedback needs FeedbackProvider");
  return value;
};

export function FeedbackProvider({ children }: { children: ReactNode }) {
  const t = useT();
  const [toasts, setToasts] = useState<Toast[]>([]);
  const [ask, setAsk] = useState<Ask | null>(null);
  const [typed, setTyped] = useState("");
  const answer = useRef<(ok: boolean) => void>(() => {});
  const dialog = useRef<HTMLDialogElement>(null);

  const toast = useCallback((text: string, error = false) => {
    const id = Date.now() + Math.random();
    setToasts((all) => [...all, { id, text, error }]);
    setTimeout(() => setToasts((all) => all.filter((x) => x.id !== id)), error ? 8000 : 4000);
  }, []);
  const confirm = useCallback((next: Ask) => new Promise<boolean>((resolve) => { answer.current = resolve; setTyped(""); setAsk(next); }), []);
  const attempt = useCallback(async (run: () => Promise<unknown>, success?: string) => {
    try { await run(); if (success) toast(success); return true; }
    catch (e) { toast((e as Error).message, true); return false; }
  }, [toast]);

  useEffect(() => { if (ask) dialog.current?.showModal(); }, [ask]);
  function close(ok: boolean) { dialog.current?.close(); setAsk(null); answer.current(ok); }

  return (
    <Context.Provider value={{ confirm, toast, attempt }}>
      {children}
      {ask && (
        <dialog ref={dialog} onCancel={(e) => { e.preventDefault(); close(false); }} aria-labelledby="confirm-title" className="w-[min(26rem,92vw)]">
          <form className="space-y-4 p-6" onSubmit={(e: FormEvent) => { e.preventDefault(); close(true); }}>
            <h2 id="confirm-title">{ask.title}</h2>
            {ask.body && <p className="muted">{ask.body}</p>}
            {ask.typeToConfirm && (
              <label className="block text-sm">{t("Type {word} to confirm", { word: ask.typeToConfirm })}
                <input className="input mt-1" value={typed} onChange={(e) => setTyped(e.target.value)} autoFocus /></label>
            )}
            <div className="flex justify-end gap-2">
              <button type="button" className="btn-light" onClick={() => close(false)}>{t("Go back")}</button>
              <button className={ask.danger ? "btn-danger" : "btn"} disabled={!!ask.typeToConfirm && typed !== ask.typeToConfirm}>{ask.action}</button>
            </div>
          </form>
        </dialog>
      )}
      <div aria-live="polite" className="fixed bottom-4 right-4 z-50 flex w-[min(22rem,92vw)] flex-col gap-2">
        {toasts.map((item) => (
          <div key={item.id} role={item.error ? "alert" : "status"} className={`page-enter flex items-start gap-2 rounded-xl border border-line px-3 py-2.5 text-sm shadow-card ${item.error ? "bg-danger-soft text-danger-ink" : "bg-surface"}`}>
            {item.error ? <TriangleAlert className="mt-0.5 size-4 shrink-0" /> : <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-accent" />}
            <span className="flex-1">{item.text}</span>
            <button aria-label="Dismiss" className="cursor-pointer" onClick={() => setToasts((all) => all.filter((x) => x.id !== item.id))}><X className="size-4" /></button>
          </div>
        ))}
      </div>
    </Context.Provider>
  );
}
