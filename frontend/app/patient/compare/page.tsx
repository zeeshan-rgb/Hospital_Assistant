"use client";
import { Comparison } from "@/components/Comparison";
import { Page } from "@/components/ui";

export default function Compare() {
  return <Page title="Compare reports" hint="The same test across your reports. Only your doctor can say what a change means."><Comparison path="/comparison" /></Page>;
}
