"use client";
import { useT } from "@/lib/i18n";
import Link from "next/link";
import { useParams } from "next/navigation";
import { DocumentLab } from "@/components/lab/DocumentLab";
import { Load, Page } from "@/components/ui";
import { useApi } from "@/lib/api";
import type { MedicalRecord } from "@/lib/types";

export default function Report() {
  const t = useT();
  const { id } = useParams<{ id: string }>();
  const record = useApi<MedicalRecord>(`/records/${id}`);
  return (
    <Load {...record}>{(r) => (
      <Page title={r.title} hint="Compare each value with the original. Values are copied as printed, without judging them.">
        <Link className="link text-sm" href="/patient/records">{t("All reports")}</Link>
        <DocumentLab key={r.id} record={r} canReview />
      </Page>
    )}</Load>
  );
}
