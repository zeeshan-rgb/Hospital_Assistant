"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { AuthFrame } from "@/components/AuthFrame";
import { ErrorNote } from "@/components/ui";
import { api } from "@/lib/api";
import type { User } from "@/lib/types";

export default function Register() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [role, setRole] = useState("patient");

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.currentTarget));
    try {
      const user = await api<User>("/auth/register", "POST", { ...form, accept_privacy: form.accept_privacy === "on" });
      router.push(`/${user.role}`);
    } catch (err) { setError((err as Error).message); }
  }

  return (
    <AuthFrame>
      <form onSubmit={submit} method="post" className="card space-y-4">
        <h1>Create account</h1>
        <ErrorNote message={error} />
        <div><label className="label" htmlFor="role">I am a</label>
          <select className="input" id="role" name="role" value={role} onChange={(e) => setRole(e.target.value)}>
            <option value="patient">Patient</option><option value="doctor">Doctor (needs approval)</option>
          </select></div>
        <div><label className="label" htmlFor="full_name">Full name</label><input className="input" id="full_name" name="full_name" required minLength={2} /></div>
        <div><label className="label" htmlFor="email">Email</label><input className="input" id="email" name="email" type="email" required /></div>
        <div><label className="label" htmlFor="password">Password (10 characters or more)</label><input className="input" id="password" name="password" type="password" minLength={10} autoComplete="new-password" required /></div>
        {role === "doctor" && (<>
          <div><label className="label" htmlFor="specialization">Specialization</label><input className="input" id="specialization" name="specialization" required /></div>
          <div><label className="label" htmlFor="registration_no">Medical registration number</label><input className="input" id="registration_no" name="registration_no" required /></div>
        </>)}
        <label className="flex gap-2 text-sm"><input type="checkbox" name="accept_privacy" required />
          <span>I agree that my details, appointments and uploaded reports are stored to provide this service. I can export or delete them later. Questions to the assistant may be processed by an external AI provider, so I will use demonstration data only.</span></label>
        <button className="btn w-full">Create account</button>
        <p className="muted">Already registered? <Link className="link" href="/login">Sign in</Link></p>
      </form>
    </AuthFrame>
  );
}
