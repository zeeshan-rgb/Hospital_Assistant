"use client";
import { Badge } from "@/components/ui";
import { useApi, useRefresh, when } from "@/lib/api";
import { useT } from "@/lib/i18n";

type Arrival = { appointment_id: number; starts_at: string; doctor: string; code: string | null; qr: string | null; token: string | null; stage: string | null; ahead: number | null; minutes: number | null };

/** Today's arrival: a code to show before checking in, the queue token after. Empty on other days. */
export function CheckInCard() {
  const t = useT();
  const { data, reload } = useApi<Arrival[]>("/visits/today");
  useRefresh(reload, 15);
  if (!data?.length) return null;
  return (
    <section className="card space-y-3" aria-label={t("Check in for today")}>
      <h2>{t("Check in for today")}</h2>
      {data.map((v) => (
        <div key={v.appointment_id} className="flex flex-wrap items-center gap-4">
          {/* eslint-disable-next-line @next/next/no-img-element -- an inline picture, nothing to optimise */}
          {v.qr && <img src={v.qr} width={128} height={128} alt={t("QR code for your check-in")} className="rounded-lg bg-white p-2" />}
          <div className="space-y-1">
            <p className="muted">{t("{doctor} · {when}", { doctor: v.doctor, when: when(v.starts_at) })}</p>
            {v.code ? (<>
              <p>{t("Show this code at the front desk, or read it out.")}</p>
              <p className="text-2xl font-semibold tracking-wider" aria-label={t("Check-in code")}>{v.code}</p>
            </>) : (<p className="text-2xl font-semibold">{t("Your token is {token}", { token: v.token ?? "" })} {v.stage && <Badge value={v.stage} />}</p>)}
            {v.ahead !== null && <p className="muted">{t("About {minutes} minutes: {ahead} ahead of you", { minutes: v.minutes ?? 0, ahead: v.ahead })}</p>}
          </div>
        </div>
      ))}
    </section>
  );
}
