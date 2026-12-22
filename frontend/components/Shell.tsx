"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Role, User } from "@/lib/types";
import { Loading } from "./ui";

/** Navigation and sign-in guard for one portal. The API enforces the permissions; this only routes. */
export function Shell({ role, links, children }: { role: Role; links: [string, string][]; children: ReactNode }) {
  const [user, setUser] = useState<User>();
  const router = useRouter();
  const path = usePathname();

  useEffect(() => {
    api<User>("/auth/me")
      .then((u) => (u.role === role ? setUser(u) : router.replace(`/${u.role}`)))
      .catch(() => router.replace("/login"));
  }, [role, router]);

  async function signOut() {
    await api("/auth/logout", "POST").catch(() => undefined);
    router.replace("/login");
  }

  if (!user) return <div className="mx-auto max-w-5xl p-8"><Loading /></div>;
  return (
    <div className="min-h-screen md:flex">
      <aside className="border-b border-slate-200 bg-white p-4 md:w-60 md:border-b-0 md:border-r">
        <p className="font-semibold text-teal-800">AI Hospital Assistant</p>
        <p className="muted mb-4">{user.full_name} · {role}</p>
        <nav aria-label="Main" className="flex gap-1 overflow-x-auto md:flex-col">
          {links.map(([href, label]) => (
            <Link key={href} href={href} aria-current={path === href ? "page" : undefined}
              className={`whitespace-nowrap rounded-lg px-3 py-2 text-sm ${path === href ? "bg-teal-50 font-medium text-teal-900" : "text-slate-600 hover:bg-slate-100"}`}>
              {label}
            </Link>
          ))}
        </nav>
        <button className="btn-light mt-4" onClick={signOut}>Sign out</button>
      </aside>
      <main className="mx-auto w-full max-w-5xl flex-1 p-4 md:p-8">
        {role === "doctor" && user.approved === false
          ? <p className="card">Your account is waiting for an administrator to approve it.</p> : children}
      </main>
    </div>
  );
}
