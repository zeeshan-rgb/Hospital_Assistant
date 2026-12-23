"use client";
import { useT } from "@/lib/i18n";
import { useState } from "react";
import { TimelineList } from "@/components/patient/TimelineList";
import { Empty, Load, Page } from "@/components/ui";
import { useApi } from "@/lib/api";
import type { TimelineEvent } from "@/lib/types";

const FILTERS = [["", "All"], ["appointment", "Appointments"], ["report", "Reports"], ["consultation", "Consultations"], ["summary", "Sent summaries"]] as const;
const STEP = 20;
const month = (iso: string) => new Date(iso).toLocaleDateString("en-IN", { month: "long", year: "numeric", timeZone: "Asia/Kolkata" });

export default function Timeline() {
  const t = useT();
  const timeline = useApi<TimelineEvent[]>("/timeline");
  const [type, setType] = useState("");
  const [query, setQuery] = useState("");
  const [shown, setShown] = useState(STEP);
  return (
    <Page title="Health timeline" hint="Your appointments, reports, consultations and summaries, newest first. Times are India Standard Time.">
      <div className="flex flex-wrap items-center gap-2">
        <div role="group" aria-label={t("Show")} className="flex flex-wrap gap-2">
          {FILTERS.map(([value, label]) => (
            <button key={value} className={type === value ? "btn !py-1.5" : "btn-light"} aria-pressed={type === value} onClick={() => { setType(value); setShown(STEP); }}>{t(label)}</button>
          ))}
        </div>
        <input type="search" aria-label={t("Search the timeline")} placeholder={t("Search")} className="input sm:ml-auto sm:!w-64" value={query} onChange={(e) => { setQuery(e.target.value); setShown(STEP); }} />
      </div>
      <section className="card">
        <Load {...timeline}>{(all) => {
          const words = query.toLowerCase().split(/\s+/).filter(Boolean);
          const found = all.filter((e) => (!type || e.type === type) && words.every((w) => `${e.title} ${e.detail} ${e.source}`.toLowerCase().includes(w)));
          if (found.length === 0) return <Empty>{all.length === 0 ? "Your history will appear here." : "Nothing matches."}</Empty>;
          const months = new Map<string, TimelineEvent[]>();
          for (const e of found.slice(0, shown)) months.set(month(e.at), [...(months.get(month(e.at)) ?? []), e]);
          return (
            <div className="space-y-6">
              <p className="muted" role="status">{t("Entries: {n}", { n: found.length })}</p>
              {[...months].map(([name, events]) => <div key={name}><h2 className="mb-3">{name}</h2><TimelineList events={events} /></div>)}
              {found.length > shown && <button className="btn-light" onClick={() => setShown(shown + STEP)}>{t("Show older entries")}</button>}
            </div>
          );
        }}</Load>
      </section>
    </Page>
  );
}
