"use client";
import { FormEvent } from "react";
import { useFeedback } from "@/components/feedback";
import { Empty, Load } from "@/components/ui";
import { api, useApi, when } from "@/lib/api";
import { useT } from "@/lib/i18n";

type Grant = { id: number; name: string; email: string; scopes: string[]; expires_at: string; active: boolean };
const SCOPES = [["appointments", "Appointments"], ["care", "Tests and care"], ["bills", "Bills"]] as const;

export function Caregivers() {
  const t = useT();
  const grants = useApi<Grant[]>("/caregivers");
  const { attempt } = useFeedback();

  async function share(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    if (await attempt(() => api("/caregivers", "POST", { email: f.get("email"), scopes: f.getAll("scope"), days: Number(f.get("days")) }), t("Access granted."))) form.reset();
    await grants.reload();
  }
  async function withdraw(id: number) {
    await attempt(() => api(`/caregivers/${id}/revoke`, "POST"), t("Access withdrawn."));
    await grants.reload();
  }

  return (
    <section className="card space-y-3" aria-label={t("Family and caregivers")}>
      <h2>{t("Family and caregivers")}</h2>
      <p className="muted">{t("Choose what a family member or carer with a caregiver account may see, and for how long. You can withdraw it at any time.")}</p>
      <form onSubmit={share} className="flex flex-wrap items-end gap-3" aria-label={t("Share with a caregiver")}>
        <label className="text-sm">{t("Caregiver's email")}<input className="input mt-1 block !w-64" name="email" type="email" required /></label>
        <label className="text-sm">{t("Days")}<input className="input mt-1 block !w-24" name="days" type="number" min={1} max={365} defaultValue={30} required /></label>
        <fieldset className="flex flex-wrap gap-3 pb-2 text-sm"><legend className="sr-only">{t("What they may see")}</legend>
          {SCOPES.map(([value, label]) => <label key={value} className="flex items-center gap-1"><input type="checkbox" name="scope" value={value} />{t(label)}</label>)}
        </fieldset>
        <button className="btn">{t("Share")}</button>
      </form>
      <Load {...grants}>{(rows) => rows.length === 0 ? <Empty>You have not shared anything.</Empty> : (
        <ul className="divide-y divide-line text-sm">{rows.map((g) => (
          <li key={g.id} className="flex items-center justify-between gap-2 py-2">
            <span>{g.name} · {g.scopes.map((s) => t(SCOPES.find(([v]) => v === s)![1])).join(", ")}
              <span className="muted block">{g.active ? t("Until {when}", { when: when(g.expires_at) }) : t("Ended")}</span></span>
            {g.active && <button className="btn-light" onClick={() => withdraw(g.id)}>{t("Withdraw")}</button>}
          </li>
        ))}</ul>
      )}</Load>
    </section>
  );
}
