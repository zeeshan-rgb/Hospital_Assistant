"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { AuthFrame } from "@/components/AuthFrame";
import { ErrorNote } from "@/components/ui";
import { api } from "@/lib/api";
import type { User } from "@/lib/types";

export default function Login() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    try {
      const user = await api<User>("/auth/login", "POST", Object.fromEntries(new FormData(e.currentTarget)));
      router.push(`/${user.role}`);
    } catch (err) { setError((err as Error).message); setBusy(false); }
  }

  return (
    <AuthFrame>
      <form onSubmit={submit} method="post" className="card space-y-4">
        <h1>Sign in</h1>
        <ErrorNote message={error} />
        <div><label className="label" htmlFor="email">Email</label><input className="input" id="email" name="email" type="email" autoComplete="username" required /></div>
        <div><label className="label" htmlFor="password">Password</label><input className="input" id="password" name="password" type="password" autoComplete="current-password" required /></div>
        <button className="btn w-full" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        <p className="muted">No account? <Link className="link" href="/register">Register</Link></p>
        <p className="muted">Forgot your password? Ask the hospital administrator for a reset link.</p>
      </form>
    </AuthFrame>
  );
}
