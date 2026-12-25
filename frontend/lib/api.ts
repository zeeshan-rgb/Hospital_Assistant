"use client";
import { useCallback, useEffect, useRef, useState } from "react";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export async function api<T = unknown>(path: string, method = "GET", body?: unknown): Promise<T> {
  return (await send<T>(path, method, body)).data;
}

async function send<T>(path: string, method: string, body?: unknown): Promise<{ data: T; total: number }> {
  const headers: Record<string, string> = { "x-requested-with": "hospital-app" };
  const isForm = body instanceof FormData;
  if (body !== undefined && !isForm) headers["content-type"] = "application/json";
  const res = await fetch(`/api${path}`, {
    method, headers, body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d: { loc: string[]; msg: string }) => `${d.loc.at(-1)}: ${d.msg}`).join(". ")
      : detail ?? "The server could not be reached. Please try again.";
    throw new ApiError(res.status, message);
  }
  return { data: data as T, total: Number(res.headers.get("x-total-count") ?? 0) };
}

export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const reload = useCallback(async () => {
    if (!path) return;
    try { setData(await api<T>(path)); setError(""); }
    catch (e) { setError((e as Error).message); }
  }, [path]);
  useEffect(() => { setData(undefined); void reload(); }, [reload]);
  return { data, error, reload };
}

/** Re-reads a queue while the tab is visible. Polled: a push channel is not justified for this volume. */
export function useRefresh(reload: () => unknown, seconds = 10) {
  useEffect(() => {
    const timer = setInterval(() => { if (!document.hidden) void reload(); }, seconds * 1000);
    return () => clearInterval(timer);
  }, [reload, seconds]);
}

export const PAGE_SIZE = 25;

/** One page of a server list. `filters` is extra query text such as "q=asha"; changing it returns to page 1. */
export function usePaged<T>(path: string, filters = "") {
  const [position, setPosition] = useState({ filters, page: 0 });
  const page = position.filters === filters ? position.page : 0;
  const [result, setResult] = useState<{ data: T[]; total: number }>();
  const [error, setError] = useState("");
  const latest = useRef(0);
  const reload = useCallback(async () => {
    const mine = ++latest.current;  // a slow earlier answer must not overwrite a newer one
    const query = [`limit=${PAGE_SIZE}`, `offset=${page * PAGE_SIZE}`, filters].filter(Boolean).join("&");
    try {
      const next = await send<T[]>(`${path}?${query}`, "GET");
      if (mine === latest.current) { setResult(next); setError(""); }
    } catch (e) {
      if (mine === latest.current) setError((e as Error).message);
    }
  }, [path, page, filters]);
  useEffect(() => { void reload(); }, [reload]);
  const setPage = (next: number) => setPosition({ filters, page: next });
  return { data: result?.data, total: result?.total ?? 0, page, setPage, error, reload };
}

export const when = (iso: string) =>
  new Date(iso).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Kolkata" });
export const clock = (iso: string) =>
  new Date(iso).toLocaleTimeString("en-IN", { timeStyle: "short", timeZone: "Asia/Kolkata" });
export const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
