import Link from "next/link";

export default function Home() {
  return (
    <main className="mx-auto max-w-3xl space-y-6 p-8 pt-20">
      <h1 className="!text-4xl">AI Hospital Assistant</h1>
      <p className="text-lg text-slate-600">Book appointments, understand your medical reports and ask health education questions, with sources.</p>
      <div className="flex gap-3">
        <Link className="btn" href="/login">Sign in</Link>
        <Link className="btn-light" href="/register">Create account</Link>
      </div>
      <p className="card muted">Academic demonstration. It is not a medical device and does not diagnose or prescribe. In an emergency call 112 or 108.</p>
    </main>
  );
}
