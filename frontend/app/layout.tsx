import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "AI Hospital Assistant", description: "Academic healthcare support demonstration" };

export default function Root({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
