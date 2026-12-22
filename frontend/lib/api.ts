"use client";
import { useCallback, useEffect, useState } from "react";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export async function api<T = unknown>(path: string, method = "GET", body?: unknown): Promise<T> {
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
  return data as T;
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

export const when = (iso: string) =>
  new Date(iso).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Kolkata" });
export const clock = (iso: string) =>
  new Date(iso).toLocaleTimeString("en-IN", { timeStyle: "short", timeZone: "Asia/Kolkata" });
export const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
