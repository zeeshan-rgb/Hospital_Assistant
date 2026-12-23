"use client";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { AuthFrame } from "@/components/AuthFrame";
import { ErrorNote, Note } from "@/components/ui";
import { api } from "@/lib/api";

export default function Reset() {
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  // The code follows "#", so it is never sent to the server in the address or written to its logs.
  useEffect(() => { setCode(location.hash.slice(1)); }, []);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    try {
      await api("/auth/reset", "POST", { code, password: new FormData(e.currentTarget).get("password") });
      history.replaceState(null, "", "/reset");
      setDone(true);
    } catch (err) { setError((err as Error).message); }
  }

  return (
    <AuthFrame>
      <form onSubmit={submit} method="post" className="card space-y-4">
        <h1>Set a new password</h1>
        <ErrorNote message={error} />
        {done ? <Note>Password changed. You can sign in with it now.</Note> : !code ? (
          <p className="muted">Open the reset link your hospital administrator gave you.</p>
        ) : (
          <>
            <div><label className="label" htmlFor="password">New password (at least 10 characters)</label>
              <input className="input" id="password" name="password" type="password" autoComplete="new-password" minLength={10} maxLength={128} required /></div>
            <button className="btn w-full">Set password</button>
          </>
        )}
        <p className="muted"><Link className="link" href="/login">Back to sign in</Link></p>
      </form>
    </AuthFrame>
  );
}
