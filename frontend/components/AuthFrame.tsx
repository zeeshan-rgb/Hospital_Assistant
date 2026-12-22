import Link from "next/link";
import { ReactNode } from "react";
import { Brand } from "./Brand";
import { ThemeToggle } from "./ThemeToggle";

export function AuthFrame({ children }: { children: ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_1.1fr]">
      <aside className="hidden flex-col justify-between bg-navy p-10 text-on-navy lg:flex">
        <Link href="/"><Brand onNavy /></Link>
        <div className="space-y-4">
          <p className="max-w-md text-3xl font-semibold leading-tight text-white">Your care, your records and your questions in one place.</p>
          <ul className="space-y-2 text-sm">
            <li>Book appointments with confirmed, conflict-free times.</li>
            <li>See exactly what was read from your reports.</li>
            <li>Ask health education questions and check the source.</li>
          </ul>
        </div>
        <p className="text-xs">Academic demonstration, not a medical device. Emergency: 112 or 108.</p>
      </aside>
      <div className="flex flex-col p-4">
        <div className="flex items-center justify-between lg:justify-end"><Link href="/" className="lg:hidden"><Brand /></Link><ThemeToggle /></div>
        <main className="m-auto w-full max-w-sm py-8">{children}</main>
      </div>
    </div>
  );
}
