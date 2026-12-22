"use client";
import { Moon, Sun } from "lucide-react";
import { toggleTheme } from "@/lib/theme";

export function ThemeToggle({ className = "icon-btn" }: { className?: string }) {
  return (
    <button type="button" className={className} onClick={toggleTheme} aria-label="Switch light or dark theme" title="Switch theme">
      <Moon className="size-5 dark:hidden" /><Sun className="hidden size-5 dark:block" />
    </button>
  );
}
