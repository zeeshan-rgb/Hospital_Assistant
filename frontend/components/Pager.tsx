import { ChevronLeft, ChevronRight } from "lucide-react";

export function Pager({ page, size, total, onPage }: { page: number; size: number; total: number; onPage: (page: number) => void }) {
  if (total <= size) return null;
  const last = Math.ceil(total / size) - 1;
  return (
    <nav aria-label="Pages" className="mt-3 flex items-center justify-end gap-2 text-sm">
      <span className="muted mr-2">{page * size + 1}–{Math.min(total, (page + 1) * size)} of {total}</span>
      <button className="btn-light" disabled={page === 0} onClick={() => onPage(page - 1)}><ChevronLeft className="size-4" />Previous</button>
      <button className="btn-light" disabled={page >= last} onClick={() => onPage(page + 1)}>Next<ChevronRight className="size-4" /></button>
    </nav>
  );
}
