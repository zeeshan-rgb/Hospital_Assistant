import { useT } from "@/lib/i18n";
import { CalendarDays, FileText, Send, Stethoscope } from "lucide-react";
import Link from "next/link";
import { when } from "@/lib/api";
import type { TimelineEvent } from "@/lib/types";

const ICONS = { appointment: CalendarDays, report: FileText, consultation: Stethoscope, summary: Send };

export function TimelineList({ events }: { events: TimelineEvent[] }) {
  const t = useT();
  return (
    <ol className="ml-4 border-l border-line">
      {events.map((e) => {
        const Icon = ICONS[e.type];
        return (
          <li key={e.key} className="relative pb-5 pl-7 last:pb-0">
            <span className="absolute -left-4 flex size-8 items-center justify-center rounded-full bg-accent-soft text-accent-ink"><Icon className="size-4" aria-hidden /></span>
            <p className="text-sm font-medium">{e.href ? <Link className="hover:underline" href={e.href}>{e.title}</Link> : e.title}</p>
            {e.detail && <p className="line-clamp-3 whitespace-pre-line text-sm">{e.detail}</p>}
            <p className="text-xs text-muted">{when(e.at)} · {t("Source: {source}", { source: e.source })}</p>
          </li>
        );
      })}
    </ol>
  );
}
