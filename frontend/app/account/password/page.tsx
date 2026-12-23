"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { AuthFrame } from "@/components/AuthFrame";
import { ErrorNote, Note } from "@/components/ui";
import { api } from "@/lib/api";
import type { User } from "@/lib/types";

export default function ChangePassword() {
  const router = useRouter();
  const [user, setUser] = useState<User>();
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  useEffect(() => { api<User>("/auth/me").then(setUser).catch(() => router.replace("/login")); }, [router]);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    setError(""); setDone(false);
    try {
      await api("/auth/password", "POST", Object.fromEntries(new FormData(form)));
      form.reset(); setDone(true);
    } catch (err) { setError((err as Error).message); }
  }

  return (
    <AuthFrame>
      <form onSubmit={submit} method="post" className="card space-y-4">
        <h1>Change password</h1>
        <ErrorNote message={error} />
        {done && <Note>Password changed. Other devices have been signed out.</Note>}
        <input type="email" name="username" autoComplete="username" value={user?.email ?? ""} readOnly hidden />
        <div><label className="label" htmlFor="current">Current password</label><input className="input" id="current" name="current_password" type="password" autoComplete="current-password" required /></div>
        <div><label className="label" htmlFor="new">New password (at least 10 characters)</label><input className="input" id="new" name="password" type="password" autoComplete="new-password" minLength={10} maxLength={128} required /></div>
        <button className="btn w-full" disabled={!user}>Change password</button>
        {user && <p className="muted"><Link className="link" href={`/${user.role}`}>Back to the portal</Link></p>}
      </form>
    </AuthFrame>
  );
}
