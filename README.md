# Big Ten Survivor Basketball 2027

Production target: `https://pollackelliott.github.io/big-ten-survivor-basketball-2027/`

This repository implements the 2027 Big Ten men's basketball Survivor pool.

- **Gameplay/functionality baseline:** SEC Survivor Basketball 2027
- **Visual/theme baseline:** Big Ten Survivor Football 2026
- **Canonical gameplay:** [GAMEPLAY.md](GAMEPLAY.md)
- **Normalized schedule:** [data/normalized-schedule.json](data/normalized-schedule.json)
- **Build branch:** `build/big-ten-basketball-2027`

The production site remains intentionally unlaunched while the build and QA are in progress.

## Browser frontend

The root `index.html` is the working Big Ten basketball interface. It uses the finished SEC basketball interaction model with Big Ten football's League Spartan typography, blue/navy shell, and 18-school palette. `app-config.js` contains only the browser-safe Supabase project URL and publishable key; never put a secret or service-role key there.

- Pick options use **MIDWEEK** (Mon–Thu) and **WEEKEND** (Fri–Sun).
- A Week 2–10 team is eligible when it has exactly two games, regardless of which display bucket they occupy.
- One-game teams show as mini-byes in the weekly popup, while their game remains in the schedule.
- Commissioner UI includes weekly open/lock settings, pick edits/deletions, and result corrections.

Run the frontend and data contract checks with `node scripts/validate_frontend.js`. The live user-facing signup and results workflows are **not** enabled for public use yet. Auth email confirmation is still on and requires an intentional launch decision to preserve the one-step signup/pick experience.
