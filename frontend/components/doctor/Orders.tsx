"use client";
import { FormEvent } from "react";
import { Admission } from "@/components/doctor/Admission";
import { useFeedback } from "@/components/feedback";
import { Results } from "@/components/patient/Results";
import { Badge, Empty } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";
import type { Department, Workspace } from "@/lib/types";

/** Tests, referral and discharge summary for one visit. Each is saved only when the doctor presses its button. */
export function Orders({ space, onSaved }: { space: Workspace; onSaved: () => Promise<unknown> }) {
  const tests = useApi<{ code: string; name: string }[]>("/doctor/tests");
  const departments = useApi<Department[]>("/departments");
  const { confirm, attempt } = useFeedback();
  const base = `/doctor/appointments/${space.appointment.id}`;

  async function send(e: FormEvent<HTMLFormElement>, path: string, success: string, question?: string) {
    e.preventDefault();
    const form = e.currentTarget;
    const body = Object.fromEntries(new FormData(form)) as Record<string, string>;
    if (question && !(await confirm({ title: question, body: "It cannot be edited afterwards. The patient will see it.", action: "Sign" }))) return;
    if (await attempt(() => api(`${base}/${path}`, "POST", "department_id" in body ? { ...body, department_id: Number(body.department_id) } : body), success)) {
      form.reset();
      await onSaved();
    }
  }
  async function cancel(id: number) {
    await attempt(() => api(`/doctor/orders/${id}/cancel`, "POST"), "Order cancelled.");
    await onSaved();
  }

  return (
    <div className="space-y-4">
      <section className="card space-y-3" aria-label="Tests">
        <h2>Tests</h2>
        {!!tests.data?.length && (
          <form onSubmit={(e) => send(e, "orders", "Test ordered.")} className="flex flex-wrap items-end gap-3" aria-label="Order a test">
            <label className="text-sm">Test<select className="input mt-1 block" name="test_code" required>{tests.data.map((t) => <option key={t.code} value={t.code}>{t.name}</option>)}</select></label>
            <label className="min-w-48 flex-1 text-sm">Note to the laboratory (optional)<input className="input mt-1" name="note" maxLength={300} /></label>
            <button className="btn">Order test</button>
          </form>
        )}
        {space.orders.length === 0 ? <Empty>No tests ordered.</Empty> : space.orders.map((o) => (
          <div key={o.id} className="space-y-2 border-t border-line pt-3 text-sm">
            <p className="flex flex-wrap items-center gap-2"><b>{o.test}</b><Badge value={o.status} /><span className="muted">{when(o.ordered_at)}{o.note && ` · ${o.note}`}</span>
              {o.status === "ordered" && <button className="btn-light ml-auto" onClick={() => cancel(o.id)}>Cancel order</button>}</p>
            {o.status === "verified" && <Results results={o.results} comment={o.comment} />}
          </div>
        ))}
      </section>
      <section className="card space-y-3" aria-label="Referrals">
        <h2>Referral</h2>
        <form onSubmit={(e) => send(e, "referrals", "Referral saved.")} className="flex flex-wrap items-end gap-3" aria-label="Refer">
          <label className="text-sm">Department<select className="input mt-1 block" name="department_id" required>{departments.data?.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
          <label className="min-w-48 flex-1 text-sm">Reason<input className="input mt-1" name="reason" required minLength={3} maxLength={500} /></label>
          <button className="btn">Refer</button>
        </form>
        {space.referrals.map((r) => <p key={r.id} className="border-t border-line pt-2 text-sm"><b>{r.department}</b> · {r.reason}<span className="muted block">{when(r.created_at)}</span></p>)}
      </section>
      <Admission space={space} onSaved={onSaved} />
      <section className="card space-y-3" aria-label="Discharge summary">
        <h2>Discharge summary</h2>
        {space.discharge ? (
          <div className="text-sm"><p className="muted">Signed {when(space.discharge.created_at)}</p><p className="whitespace-pre-wrap">{space.discharge.summary}</p><p className="whitespace-pre-wrap">{space.discharge.advice}</p></div>
        ) : space.appointment.status !== "completed" ? <Empty>Record the consultation first.</Empty> : (
          <form onSubmit={(e) => send(e, "discharge", "Discharge summary signed.", "Sign this discharge summary?")} className="space-y-3" aria-label="Sign a discharge summary">
            <label className="block text-sm">Summary<textarea className="input mt-1" name="summary" rows={4} required minLength={3} maxLength={3000} /></label>
            <label className="block text-sm">Advice (optional)<textarea className="input mt-1" name="advice" rows={3} maxLength={2000} /></label>
            <button className="btn">Sign discharge summary</button>
          </form>
        )}
      </section>
    </div>
  );
}
