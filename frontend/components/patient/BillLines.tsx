import { useT } from "@/lib/i18n";
import type { Bill } from "@/lib/types";

export function BillLines({ bill, onRemove }: { bill: Bill; onRemove?: (id: number) => void }) {
  const t = useT();
  return (
    <div className="space-y-1 text-sm">
      <table className="stack">
        <thead><tr><th>{t("Item")}</th><th>{t("Quantity")}</th><th>{t("Amount")}</th></tr></thead>
        <tbody>{bill.lines.map((x) => (
          <tr key={x.id}>
            <td>{x.description}
              {onRemove && x.duplicate && <span className="ml-2 rounded-full bg-warning-soft px-2 py-0.5 text-xs font-medium text-warning-ink">appears twice</span>}
              {onRemove && x.manual && <button className="btn-light ml-2" onClick={() => onRemove(x.id)}>Remove</button>}</td>
            <td data-label={t("Quantity")}>{x.quantity} × ₹{x.unit_price}</td><td data-label={t("Amount")}>₹{x.amount}</td>
          </tr>
        ))}</tbody>
      </table>
      <p className="text-right font-semibold">{t("Total")}: ₹{bill.total}</p>
    </div>
  );
}
