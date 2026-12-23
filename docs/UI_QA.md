# Visual and accessibility QA

Regenerate with the API and web app running: `cd frontend && npm run test:e2e`.
Screenshots are written to `docs/screenshots/`. They are not committed, because they show whoever
registered on that machine. The landing page picture is remade with `node e2e/hero.mjs`.

## Automated, last run 2026-12-23 (Edge): 8 of 8 passed

| Check | Coverage |
| --- | --- |
| No sideways scrolling | 17 screens, 1920 / 1440 / 768 / 390 px, light and dark |
| axe WCAG 2 A/AA, no serious or critical violation | 17 screens at 1440 px, light and dark |
| Command palette search, theme persistence, sidebar, notifications, confirm dialog | one test |
| Patient, doctor and admin journey, including the mobile menu | one test |

The doctor patient workspace has its own check (`e2e/workspace.spec.ts`, four tabs, two widths).
Not covered: open dialogs and menus, dark theme on the workspace, and screen-reader use. A passing scan does not mean the app is fully accessible.

## Checklist

| Item | State |
| --- | --- |
| Design tokens, light and dark themes | Done |
| Landing page and sign-in identity | Done |
| App shell: sidebar, breadcrumbs, Ctrl+K, notifications, account menu, mobile drawer | Done |
| Confirm dialogs and toasts for every destructive or failing action | Done |
| Reduced motion, focus rings, skip link | Done, checked by code review only |
| Patient hub: home, care team, timeline with filters and search, visit preparation | Done |
| Doctor Copilot: queue, patient search, pre-visit summary, consultation drafts, report view | Done |
| Document Lab split view: page image, highlight, zoom, search, review, CSV/JSON export | Done |
| Care Concierge: history search, tools with confirmation, sources, feedback, three panels | Done |
| Intelligence Center: filters, figures, daily, department, peak-hour and doctor charts, CSV export | Done |
| CareFlow Simulation: two scenarios, results with ranges, queue charts, CSV export, method page | Done |

The page bodies inside the portals still have their first-version layout, restyled with the new
tokens. Keyboard-only walkthrough and testing in other browsers have not been done.
