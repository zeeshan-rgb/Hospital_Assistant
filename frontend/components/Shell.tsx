"use client";
import { Lang, LANGUAGES, setLanguage, storedLanguage, useLang, useT } from "@/lib/i18n";
import { ChevronRight, KeyRound, LogOut, Menu, Moon, PanelLeftClose, PanelLeftOpen, Search, X } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "@/lib/api";
import { toggleTheme } from "@/lib/theme";
import { Role, roleName, User } from "@/lib/types";
import { Brand } from "./Brand";
import { CommandPalette } from "./shell/CommandPalette";
import { NAV } from "./shell/nav";
import { NotificationCentre } from "./shell/NotificationCentre";
import { ThemeToggle } from "./ThemeToggle";
import { Loading } from "./ui";

/** Application frame and sign-in guard for one portal. The API enforces permissions; this only routes. */
export function Shell({ role, also, children }: { role: Role; also?: Role; children: ReactNode }) {
  const t = useT();
  const lang = useLang();
  const [user, setUser] = useState<User>();
  const [collapsed, setCollapsed] = useState(false);
  const [palette, setPalette] = useState(false);
  const drawer = useRef<HTMLDialogElement>(null);
  const router = useRouter();
  const path = usePathname();
  const items = NAV[user?.role ?? role];
  const current = [...items].reverse().find((i) => path === i.href || path.startsWith(`${i.href}/`));

  useEffect(() => {
    api<User>("/auth/me")
      // a second role may share this portal, but only the pages in its own menu
      .then((u) => (u.role === role || (u.role === also && NAV[u.role].some((i) => i.href === path || (i.href !== `/${role}` && path.startsWith(`${i.href}/`))))
        ? setUser(u) : router.replace(`/${u.role}`)))
      .catch(() => router.replace("/login"));
  }, [role, also, path, router]);
  // Only the patient portal is translated. The choice on this device wins over the saved preference.
  useEffect(() => {
    if (role !== "patient") return setLanguage("en");
    const chosen = storedLanguage();
    if (chosen) setLanguage(chosen);
    else api<{ preferred_language: Lang }>("/profile").then((p) => setLanguage(p.preferred_language)).catch(() => undefined);
    return () => setLanguage("en");
  }, [role]);
  useEffect(() => { setCollapsed(localStorage.getItem("mn-sidebar") === "collapsed"); }, []);
  useEffect(() => { drawer.current?.close(); }, [path]);
  useEffect(() => {
    const key = (e: KeyboardEvent) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setPalette((p) => !p); } };
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  }, []);

  const signOut = useCallback(async () => {
    await api("/auth/logout", "POST").catch(() => undefined);
    router.replace("/login");
  }, [router]);
  const actions = useMemo(() => [
    { group: "Action", label: "Switch light or dark theme", run: toggleTheme },
    { group: "Action", label: "Sign out", run: () => void signOut() },
  ], [signOut]);

  if (!user) return <div className="mx-auto max-w-5xl p-8"><Loading /></div>;

  const links = (narrow: boolean) => (
    <nav aria-label="Main" className="flex flex-col gap-1">
      {items.map(({ href, label, icon: Icon }) => (
        <Link key={href} href={href} title={narrow ? t(label) : undefined} aria-current={current?.href === href ? "page" : undefined}
          className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-colors ${current?.href === href ? "bg-navy-2 font-semibold text-white" : "text-on-navy hover:bg-navy-2"} ${narrow ? "justify-center" : ""}`}>
          <Icon className="size-5 shrink-0" /><span className={narrow ? "sr-only" : ""}>{t(label)}</span>
        </Link>
      ))}
    </nav>
  );
  const initials = user.full_name.split(/\s+/).filter((w) => !w.endsWith(".")).slice(0, 2).map((w) => w[0]).join("");

  return (
    <div className="min-h-screen lg:flex">
      <a href="#content" className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-surface focus:px-3 focus:py-2">{t("Skip to content")}</a>
      <aside className={`sticky top-0 hidden h-screen shrink-0 flex-col gap-6 bg-navy p-3 transition-[width] lg:flex ${collapsed ? "w-[4.5rem]" : "w-60"}`}>
        <Link href={`/${user.role}`} className="px-1.5 pt-2"><Brand compact={collapsed} onNavy /></Link>
        {links(collapsed)}
        <button className="mt-auto flex cursor-pointer items-center justify-center gap-2 rounded-xl px-3 py-2 text-sm text-on-navy hover:bg-navy-2" aria-pressed={collapsed}
          onClick={() => { localStorage.setItem("mn-sidebar", collapsed ? "open" : "collapsed"); setCollapsed(!collapsed); }}>
          {collapsed ? <PanelLeftOpen className="size-5" /> : <PanelLeftClose className="size-5" />}<span className={collapsed ? "sr-only" : ""}>{t("Collapse menu")}</span>
        </button>
      </aside>
      <dialog ref={drawer} aria-label="Menu" onClick={(e) => e.target === drawer.current && drawer.current?.close()} className="!m-0 !h-dvh !max-h-none w-64 !rounded-none !border-0 !bg-navy">
        <div className="flex items-center justify-between p-3"><Brand onNavy /><button className="icon-btn !text-on-navy" aria-label="Close menu" onClick={() => drawer.current?.close()}><X className="size-5" /></button></div>
        <div className="px-3">{links(false)}</div>
      </dialog>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center gap-2 border-b border-line bg-surface px-3 py-2 lg:px-6">
          <button className="icon-btn lg:hidden" aria-label="Open menu" onClick={() => drawer.current?.showModal()}><Menu className="size-5" /></button>
          <ol aria-label="Breadcrumb" className="flex min-w-0 items-center gap-1 text-sm">
            <li className="hidden capitalize text-muted sm:block">{t(roleName(user.role))}</li>
            {current && <><li aria-hidden className="hidden text-muted sm:block"><ChevronRight className="size-4" /></li>
              <li className="truncate font-medium">{path === current.href ? t(current.label) : <Link className="link" href={current.href}>{t(current.label)}</Link>}</li></>}
            {current && path !== current.href && <><li aria-hidden className="text-muted"><ChevronRight className="size-4" /></li><li aria-current="page" className="text-muted">{t("Details")}</li></>}
          </ol>
          <button className="ml-auto flex cursor-pointer items-center gap-2 rounded-xl border border-line px-3 py-1.5 text-sm text-muted hover:bg-subtle" onClick={() => setPalette(true)} aria-label={`${t("Search")} (Ctrl K)`}>
            <Search className="size-4" /><span className="hidden md:inline">{t("Search")}</span><kbd className="hidden rounded border border-line px-1 text-xs md:inline">Ctrl K</kbd>
          </button>
          {role === "patient" && (
            <select aria-label={t("Language")} className="input !w-auto !py-1.5 text-sm" value={lang} onChange={(e) => setLanguage(e.target.value as Lang, true)}>
              {LANGUAGES.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
            </select>
          )}
          <NotificationCentre />
          <ThemeToggle />
          <details key={path} className="relative">
            <summary className="flex size-9 cursor-pointer list-none items-center justify-center rounded-full bg-accent-soft text-xs font-bold text-accent-ink" aria-label="Account menu">{initials}</summary>
            <div className="page-enter absolute right-0 top-11 z-40 w-60 rounded-2xl border border-line bg-surface p-2 shadow-card">
              <p className="px-2 py-1 text-sm font-semibold">{user.full_name}</p>
              <p className="truncate px-2 pb-2 text-xs text-muted">{user.email}</p>
              <button className="flex w-full cursor-pointer items-center gap-2 rounded-lg px-2 py-2 text-sm hover:bg-subtle lg:hidden" onClick={toggleTheme}><Moon className="size-4" />{t("Switch theme")}</button>
              <Link className="flex w-full items-center gap-2 rounded-lg px-2 py-2 text-sm hover:bg-subtle" href="/account/password"><KeyRound className="size-4" />{t("Change password")}</Link>
              <button className="flex w-full cursor-pointer items-center gap-2 rounded-lg px-2 py-2 text-sm hover:bg-subtle" onClick={signOut}><LogOut className="size-4" />{t("Sign out")}</button>
            </div>
          </details>
        </header>
        <main id="content" key={path} className="page-enter mx-auto w-full max-w-6xl flex-1 p-4 lg:p-8">
          {!user.module_enabled ? <p className="card">This department module is switched off. Ask the hospital administrator.</p>
            : role === "doctor" && user.approved === false ? <p className="card">Your account is waiting for an administrator to approve it.</p> : children}
        </main>
      </div>
      <CommandPalette open={palette} onClose={() => setPalette(false)} role={user.role} items={items} actions={actions} />
    </div>
  );
}
