"use client";
import { useT } from "@/lib/i18n";
import { ChevronLeft, ChevronRight, Search, ZoomIn, ZoomOut } from "lucide-react";
import { FormEvent, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";

export type Mark = { page: number; box: number[] };
const ZOOMS = [100, 125, 150, 200, 300];

/** The original page as a picture, with the selected value and search matches marked on it. */
export function PageViewer({ recordId, pages, page, onPage, selected }:
  { recordId: number; pages: number; page: number; onPage: (page: number) => void; selected?: Mark }) {
  const t = useT();
  const [zoom, setZoom] = useState(0);
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<Mark[]>();
  const [at, setAt] = useState(0);
  const [failed, setFailed] = useState(false);
  const marked = useRef<HTMLSpanElement>(null);

  // bring the highlight into view when the selection changes or the page arrives
  const reveal = () => { marked.current?.scrollIntoView({ block: "nearest", inline: "nearest" }); };  // braces: newer browsers return a promise
  useEffect(reveal, [selected, zoom]);
  useEffect(() => { setFailed(false); }, [page]);

  async function find(e: FormEvent) {
    e.preventDefault();
    if (query.trim().length < 2) { setHits(undefined); return; }
    const found = await api<Mark[]>(`/records/${recordId}/search?q=${encodeURIComponent(query.trim())}`).catch(() => []);
    setHits(found); setAt(0);
    if (found[0]) onPage(found[0].page);
  }
  function step(by: number) {
    if (!hits?.length) return;
    const next = (at + by + hits.length) % hits.length;
    setAt(next); onPage(hits[next].page);
  }

  // grown by a few pixels so the outline sits around the text, not across it
  const style = (box: number[], pad = 0) => ({ left: `calc(${box[0] * 100}% - ${pad}px)`, top: `calc(${box[1] * 100}% - ${pad}px)`,
    width: `calc(${(box[2] - box[0]) * 100}% + ${2 * pad}px)`, height: `calc(${(box[3] - box[1]) * 100}% + ${2 * pad}px)` });

  return (
    <section aria-label={t("Original report")} className="card flex min-w-0 flex-col gap-3 !p-3">
      <div className="flex flex-wrap items-center gap-1">
        <button className="icon-btn" aria-label={t("Previous page")} disabled={page <= 1} onClick={() => onPage(page - 1)}><ChevronLeft className="size-4" /></button>
        <span className="text-sm">{t("Page {page} of {pages}", { page, pages })}</span>
        <button className="icon-btn" aria-label={t("Next page")} disabled={page >= pages} onClick={() => onPage(page + 1)}><ChevronRight className="size-4" /></button>
        <button className="icon-btn" aria-label={t("Zoom out")} disabled={zoom === 0} onClick={() => setZoom(zoom - 1)}><ZoomOut className="size-4" /></button>
        <span className="muted w-11 text-center">{ZOOMS[zoom]}%</span>
        <button className="icon-btn" aria-label={t("Zoom in")} disabled={zoom === ZOOMS.length - 1} onClick={() => setZoom(zoom + 1)}><ZoomIn className="size-4" /></button>
        <form onSubmit={find} className="ml-auto flex items-center gap-1">
          <input type="search" aria-label={t("Search in document")} placeholder={t("Search in document")} className="input !w-44 !py-1.5" value={query} onChange={(e) => { setQuery(e.target.value); setHits(undefined); }} />
          <button className="icon-btn" aria-label={t("Find")}><Search className="size-4" /></button>
        </form>
      </div>
      {hits && (
        <p role="status" className="muted flex items-center gap-2">
          {hits.length === 0 ? t("No matches. Scanned pages cannot be searched.") : <>{t("Match {at} of {total}", { at: at + 1, total: hits.length })}
            <button className="link" onClick={() => step(-1)}>{t("Previous")}</button><button className="link" onClick={() => step(1)}>{t("Next")}</button></>}
        </p>
      )}
      <div className="max-h-[70vh] overflow-auto rounded-xl border border-line bg-subtle" tabIndex={0} aria-label={t("Page view, scrollable")}>
        {failed ? <p className="muted p-6 text-center">{t("This page could not be displayed.")}</p> : (
          <div className="relative" style={{ width: `${ZOOMS[zoom]}%` }}>
            {/* eslint-disable-next-line @next/next/no-img-element -- private, per-user image; must not pass through an image cache */}
            <img src={`/api/records/${recordId}/pages/${page}`} alt={t("Page {page} of the original report", { page })} className="block w-full bg-white" onLoad={reveal} onError={() => setFailed(true)} />
            {hits?.map((h, i) => h.page === page && <span key={i} aria-hidden className={`absolute rounded-sm ${i === at ? "bg-ai/40" : "bg-ai/20"}`} style={style(h.box)} />)}
            {selected?.page === page && <span ref={marked} data-testid="highlight" aria-hidden className="absolute rounded border-2 border-teal-600 bg-teal-400/20" style={style(selected.box, 4)} />}
          </div>
        )}
      </div>
    </section>
  );
}
