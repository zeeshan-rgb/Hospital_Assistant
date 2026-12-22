"use client";
import { ReactNode } from "react";

export function Page({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return (<div className="space-y-5"><header><h1>{title}</h1>{hint && <p className="muted mt-1">{hint}</p>}</header>{children}</div>);
}
export const ErrorNote = ({ message }: { message: string }) =>
  message ? <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{message}</p> : null;
export const Note = ({ children }: { children: ReactNode }) =>
  <p role="status" className="rounded-lg border border-teal-200 bg-teal-50 px-3 py-2 text-sm text-teal-900">{children}</p>;
export const Empty = ({ children }: { children: ReactNode }) => <p className="muted py-4 text-center">{children}</p>;
export const Loading = () => <div aria-label="Loading" className="h-24 animate-pulse rounded-xl bg-slate-200" />;

const tones: Record<string, string> = {
  booked: "bg-teal-100 text-teal-900", completed: "bg-slate-200 text-slate-800", cancelled: "bg-red-100 text-red-800",
  high: "bg-teal-100 text-teal-900", medium: "bg-amber-100 text-amber-900", low: "bg-red-100 text-red-800",
};
export const Badge = ({ value }: { value: string }) =>
  <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${tones[value] ?? "bg-slate-100 text-slate-700"}`}>{value}</span>;

/** Shows the error, a skeleton, or the content once data has arrived. */
export function Load<T>({ data, error, children }: { data: T | undefined; error: string; children: (d: T) => ReactNode }) {
  if (error) return <ErrorNote message={error} />;
  return data === undefined ? <Loading /> : <>{children(data)}</>;
}
