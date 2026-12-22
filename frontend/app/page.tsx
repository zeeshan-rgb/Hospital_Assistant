import { Activity, Bot, FileSearch, HeartPulse, ShieldCheck, Stethoscope, Workflow } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import { Brand } from "@/components/Brand";
import { ThemeToggle } from "@/components/ThemeToggle";
import dashboard from "@/public/patient-home.png";

const CAPABILITIES = [
  { icon: Bot, title: "Care Concierge", text: "Health education answers drawn from indexed documents, with the source shown. Emergencies are redirected to 112.", live: true },
  { icon: FileSearch, title: "Medical Document Lab", text: "Upload a PDF report and see test names, values, units and ranges copied as printed, with extraction confidence.", live: true },
  { icon: HeartPulse, title: "Patient hub", text: "Appointments, reminders, reports and a single health timeline, with consent you can withdraw.", live: true },
  { icon: Stethoscope, title: "Doctor workspace", text: "Appointments, consented reports, consultation records and prescriptions.", live: true },
  { icon: Activity, title: "Hospital intelligence", text: "Utilization, demand and cancellation analysis from real appointment data.", live: false },
  { icon: Workflow, title: "CareFlow simulation", text: "Compare staffing and scheduling scenarios with a reproducible simulator.", live: false },
];

export default function Home() {
  return (
    <div>
      <header className="mx-auto flex max-w-6xl items-center gap-4 p-4">
        <Brand />
        <nav aria-label="Page" className="ml-auto hidden gap-5 text-sm text-muted md:flex"><a href="#capabilities">Capabilities</a><a href="#privacy">Privacy</a><a href="#technology">Technology</a></nav>
        <div className="ml-auto flex items-center gap-2 md:ml-0"><ThemeToggle /><Link className="btn" href="/login">Sign in</Link></div>
      </header>
      <main>
        <section className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-10 lg:grid-cols-[1fr_1.15fr] lg:py-16">
          <div className="space-y-5">
            <p className="text-sm font-semibold text-accent-ink">AI Hospital Assistant</p>
            <h1 className="!text-4xl !leading-tight sm:!text-5xl">Healthcare that stays connected, from question to consultation.</h1>
            <p className="text-lg text-muted">Patients lose context between a report, a search engine and a booking desk. MEDINEXUS 360 keeps them in one place, and shows where every answer and value came from.</p>
            <div className="flex flex-wrap gap-3"><Link className="btn" href="/register">Create a patient account</Link><Link className="btn-light" href="/login">Sign in</Link></div>
          </div>
          <figure className="overflow-hidden rounded-2xl border border-line bg-surface shadow-card">
            <Image src={dashboard} alt="The patient home screen of MEDINEXUS 360, shown with synthetic demo data" priority />
            <figcaption className="muted px-4 py-2 text-xs">The running application, with synthetic demo data.</figcaption>
          </figure>
        </section>
        <section id="capabilities" className="mx-auto max-w-6xl space-y-5 px-4 py-10">
          <h2 className="!text-2xl">What it does</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {CAPABILITIES.map(({ icon: Icon, title, text, live }) => (
              <article key={title} className="card space-y-2">
                <div className="flex items-center justify-between"><Icon className="size-6 text-accent" />{!live && <span className="rounded-full bg-info-soft px-2 py-0.5 text-xs font-medium text-info-ink">Planned</span>}</div>
                <h3 className="font-semibold">{title}</h3><p className="muted">{text}</p>
              </article>
            ))}
          </div>
        </section>
        <section id="privacy" className="mx-auto max-w-6xl px-4 py-10">
          <div className="card flex flex-col gap-4 md:flex-row">
            <ShieldCheck className="size-8 shrink-0 text-accent" />
            <div className="space-y-2"><h2 className="!text-xl">Security, privacy and limits</h2>
              <p className="muted">Role-based access on the server, consent before a doctor reads reports, an audit trail, and export or deletion of your data. No legal compliance is claimed.</p>
              <p className="muted">This is an academic demonstration, not a medical device. It does not diagnose or prescribe. Use made-up data only: assistant questions may be processed by an external AI provider.</p></div>
          </div>
        </section>
        <section id="technology" className="mx-auto max-w-6xl space-y-2 px-4 py-10">
          <h2 className="!text-xl">Technology</h2>
          <p className="muted">Next.js and TypeScript, Python FastAPI, PostgreSQL with pgvector, and a language model behind a replaceable provider interface.</p>
        </section>
      </main>
      <footer className="border-t border-line"><div className="mx-auto flex max-w-6xl flex-wrap gap-3 p-4 text-sm text-muted">
        <span>A major project for Osmania University, Hyderabad.</span>
        <a className="link sm:ml-auto" href="https://github.com/zeeshan-rgb/Hospital_Assistant" target="_blank" rel="noreferrer">Source code and contact on GitHub</a>
      </div></footer>
    </div>
  );
}
