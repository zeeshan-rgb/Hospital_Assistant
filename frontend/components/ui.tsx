"use client";
import { useT } from "@/lib/i18n";
import { ReactNode } from "react";

export function Page({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  const t = useT();
  return (<div className="space-y-5"><header><h1>{t(title)}</h1>{hint && <p className="muted mt-1">{t(hint)}</p>}</header>{children}</div>);
}
export const ErrorNote = ({ message }: { message: string }) =>
  message ? <p role="alert" className="rounded-lg border border-danger bg-danger-soft px-3 py-2 text-sm text-danger-ink">{message}</p> : null;
export const Note = ({ children }: { children: ReactNode }) =>
  <p role="status" className="rounded-lg border border-accent bg-accent-soft px-3 py-2 text-sm text-accent-ink">{children}</p>;
export function Empty({ children }: { children: ReactNode }) {
  const t = useT();
  return <p className="muted py-4 text-center">{typeof children === "string" ? t(children) : children}</p>;
}
export const Loading = () => <div aria-label="Loading" className="h-24 animate-pulse rounded-xl bg-subtle" />;

const tones: Record<string, string> = {
  booked: "bg-success-soft text-accent-ink", completed: "bg-subtle text-ink", cancelled: "bg-danger-soft text-danger-ink",
  extracted: "bg-success-soft text-accent-ink", partial: "bg-warning-soft text-warning-ink", needs_ocr: "bg-warning-soft text-warning-ink",
  high: "bg-success-soft text-accent-ink", medium: "bg-warning-soft text-warning-ink", low: "bg-danger-soft text-danger-ink",
};
export function Badge({ value }: { value: string }) {
  const t = useT();
  return <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${tones[value] ?? "bg-subtle text-ink"}`}>{t(value.replace("_", " "))}</span>;
}

/** Shows the error, a skeleton, or the content once data has arrived. */
export function Load<T>({ data, error, children }: { data: T | undefined; error: string; children: (d: T) => ReactNode }) {
  if (error) return <ErrorNote message={error} />;
  return data === undefined ? <Loading /> : <>{children(data)}</>;
}
