import { useT } from "@/lib/i18n";
import { ChevronLeft, ChevronRight } from "lucide-react";

export function Pager({ page, size, total, onPage }: { page: number; size: number; total: number; onPage: (page: number) => void }) {
  const t = useT();
  if (total <= size) return null;
  const last = Math.ceil(total / size) - 1;
  return (
    <nav aria-label="Pages" className="mt-3 flex items-center justify-end gap-2 text-sm">
      <span className="muted mr-2">{t("{from}–{to} of {total}", { from: page * size + 1, to: Math.min(total, (page + 1) * size), total })}</span>
      <button className="btn-light" disabled={page === 0} onClick={() => onPage(page - 1)}><ChevronLeft className="size-4" />{t("Previous")}</button>
      <button className="btn-light" disabled={page >= last} onClick={() => onPage(page + 1)}>{t("Next")}<ChevronRight className="size-4" /></button>
    </nav>
  );
}
