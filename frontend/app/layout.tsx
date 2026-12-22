import type { Metadata } from "next";
import "./globals.css";
import { FeedbackProvider } from "@/components/feedback";
import { themeScript } from "@/lib/theme";

export const metadata: Metadata = { title: "MEDINEXUS 360 · AI Hospital Assistant", description: "Academic healthcare support demonstration" };

export default function Root({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: themeScript }} /></head>
      <body><FeedbackProvider>{children}</FeedbackProvider></body>
    </html>
  );
}
