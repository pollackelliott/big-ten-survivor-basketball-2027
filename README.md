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

Run the frontend and data contract checks with `node scripts/validate_frontend.js`. The test simulates the full **single-action signup plus Week 1 pick** sequence. Public registration and Week 1 are **not** enabled yet. Per commissioner direction, Supabase **Confirm email must be disabled before opening signups** so the signup call returns an active session and the pick saves immediately; it is currently still enabled while the site remains closed.

An optional, trusted-CI-only `scripts/qa_live_auth.py` check exercises a real
temporary Auth account and public REST/RPC permissions, deleting its own account
and player profile afterward. It requires `SUPABASE_SECRET_KEY` and refuses to
run if Week 1 is open. It does **not** enable public signup, alter week windows,
or submit a pick; that end-to-end step awaits the approved launch QA.

`tests/rollback_live_qa.sql` is a repeatable **SQL-transaction-only** check for
live Supabase gameplay and commissioner RPCs. It verifies current empty/closed
preconditions, simulates commissioner JWT identity, exercises writes inside a
transaction, and then calls `ROLLBACK` explicitly. Run the *entire file as one
batch* in the trusted SQL connector or SQL Editor; never run fragments that
omit the rollback. The frontend contract check also simulates password reset
link routing and password update without sending a real email.

The ESPN updater in `scripts/update_scores.py` supports `--dry-run` and a `--times-only` mode that updates verified tipoffs without changing scores or final flags. The GitHub Actions workflow in `.github/workflows/update-scores.yml` schedules Tuesday–Sunday game windows once that workflow is on `main`. It requires the GitHub Actions secret `SUPABASE_SECRET_KEY`. Never commit that secret to this repository or add it to `app-config.js`.
