import Link from "next/link";
import { Page } from "@/components/ui";

const SECTIONS: [string, string[]][] = [
  ["What is simulated", [
    "One outpatient session. Each doctor has one booked patient per slot. A share of them do not come.",
    "Booked patients arrive early or late around their time, with the spread you enter. Nobody enters before the session starts.",
    "Walk-ins arrive at random (a Poisson process) at the hourly rate you enter.",
    "Everyone waits in one shared queue, first come first served, and any free doctor takes the next person.",
    "Consultation length varies (log-normal, standard deviation 40% of the average). Doctors finish everyone who arrived.",
  ]],
  ["How results are read", [
    "The session is repeated many times. The figure is the average; the bracket holds the middle 80% of sessions.",
    "The same seed and inputs always give the same result. Scenarios A and B use the same seed for each repeat.",
    "Doctor time in consultation is measured against the longer of the planned session and the time the last patient left.",
  ]],
  ["What it leaves out", [
    "Registration, tests, pharmacy, breaks, late doctors, urgent cases jumping the queue, and patients who give up.",
    "Patients do not choose a particular doctor.",
    "It has not been checked against measurements from any real clinic. Use it to compare choices, not to promise waiting times.",
  ]],
];

export default function Method() {
  return (
    <Page title="How the simulation works">
      <Link className="link text-sm" href="/admin/careflow">Back to the simulation lab</Link>
      {SECTIONS.map(([title, lines]) => (
        <section key={title} className="card">
          <h2 className="mb-2">{title}</h2>
          <ul className="list-disc space-y-1 pl-5 text-sm">{lines.map((l) => <li key={l}>{l}</li>)}</ul>
        </section>
      ))}
    </Page>
  );
}
