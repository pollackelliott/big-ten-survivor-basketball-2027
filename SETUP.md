# Big Ten Survivor Basketball 2027 — Setup / Operations

## Current state

- Repository: `pollackelliott/big-ten-survivor-basketball-2027`
- Build branch: `build/big-ten-basketball-2027`
- Production branch: `main`
- Supabase: `Big Ten Survivor - Basketball 2027` (project ref `tqjlcetusgtoaawkrzbq`),
  in the existing Big Ten Survivor organization; `us-west-2`, active and healthy
- Initial schema migration applied: `20261130222348_initial_big_ten_basketball_schema`
- Seeded and verified: 10 weeks and 160 games; 0 picks, 0 results
- Auth configured: production Site URL and matching exact redirect allowlist
- Public Auth signups disabled until QA and commissioner approval
- Commissioner Auth account created and confirmed; profile = Elliott Pollack,
  fandom = Northwestern; sole entry in `public.admins`
- February 5, 2027: Michigan State **at Illinois** (Week 6), verified in database
- Week 1: must remain closed until final production QA and commissioner approval
- Browser frontend now loads the new Supabase data with a publishable key, using
  SEC Basketball interactions and the exact Big Ten Football visual palette
- Frontend local contract test passes for 160 games, 18 teams, and all mini-byes;
  a read-only local browser preview verified grid, weekly popups, rules, and closed signup
- Production Pages deployment on `main` passed ([run](https://github.com/pollackelliott/big-ten-survivor-basketball-2027/actions/runs/46554721482)); the live site was browser-verified while registration and Week 1 remained closed.
- Commissioner has confirmed one-step signup + Week 1 pick (same action as SEC).
  The frontend regression test covers this. Before launch, **disable Confirm email**
  in Supabase Auth; it is still ON during the closed QA stage.
- Score workflow prepared for Tuesday–Sunday (including late Sunday) with a
  manual read-only `dry_run` option; it cannot run automatically from the build branch.
- The commissioner added the GitHub Actions `SUPABASE_SECRET_KEY` without
  sharing it. An isolated build-branch dry run verified the secret and matched
  all nine Week 1 games against ESPN with zero changes to Supabase.
- Full-season dry run surfaced ESPN's wrong home/away for February 5; a
  single-fixture normalization with explicit score transposition is unit tested.
- After this narrow correction, the full dry run matched **160/160** Survivor
  games to ESPN, with **0 unmatched**. The verified tipoff-time-only importer
  skips TBD times and normalizes equivalent ISO timestamps to avoid repeated writes.
- The controlled metadata-only run populated 155 confirmed `tipoff_at` values.
  Five ESPN TBD tipoffs remain null (listed in `data/README.md`). Post-run SQL
  verified **160 games, 0 scores, 0 final results, 0 picks, Week 1 closed**.
- A subsequent build-branch Actions read-only idempotence check matched all
  **160 games** and reported **0 would-update** timestamps. The one-time ESPN
  QA workflow was removed after these checks; the regular score workflow remains.
- Live rollback SQL QA passed for eligibility and pending/warning/strike/0–2/safe
  status, plus a Game 1 third-strike elimination without ending the pool early.
  No picks or final scores persisted after rollback.
- Additional live rollback QA passed: missed pick at lock, lone survivor after
  completed Week 1, authenticated Week 1 `submit_pick` + `get_my_picks`, and
  commissioner result correction. In each case picks/results returned to zero;
  Week 1 remained closed.
- An isolated Actions run exercised a **real, temporary Supabase Auth user**:
  admin creation while public signups stayed off; password login; auth-to-player
  trigger; correct name and Northwestern fandom; authenticated own-profile and
  pick reads; REST table lockdown; closed-Week-1 pick rejection; anonymous
  write denial; and commissioner RPC denial for a normal user. The test account
  and player profile were both removed and verified absent afterward.
- Frontend signup tests now also verify that a failed pick after account
  creation gives recovery instructions, and that a display refresh error cannot
  falsely report an already-saved pick as failed.
- `tests/rollback_live_qa.sql` ran successfully against the live project using
  a single transaction that explicitly rolls back. It verified actual pick
  submission, hidden-before-lock and revealed-after-lock board data, own-pick
  reads, rejected team reuse and Week 6 mini-bye selection, commissioner pick
  editing/deletion, final-score correction, and lock-time enforcement. An
  after-test census confirmed **0 picks, 0 finals, and Week 1 closed**.
- Visual screenshot review: the commissioner approved the nine desktop/mobile captures on November 30, 2026. The capture workflow was repaired for Ubuntu 24.04 and transition-stable screenshots; the [final visual-review run](https://github.com/pollackelliott/big-ten-survivor-basketball-2027/actions/runs/46553442145) and [build validation](https://github.com/pollackelliott/big-ten-survivor-basketball-2027/actions/runs/46553442122) both passed. This is visual approval, not approval to deploy or open signup.\n- Browser contract tests now cover password recovery email-link routing and
  the new-password form. A local private browser preview checked the empty
  picks grid, Week 1 and Week 6 schedule sheets with mini-byes and the
  commissioner-confirmed Illinois home game, closed signup/login, reset panel,
  and Rules. The password-reset UI is covered by mocks; a real redirect and
  successful password change have **not** yet been exercised for this site.
- A one-shot build-branch GitHub Action sent one password-reset request to the
  commissioner email on November 30, 2026 at approximately 6:42 PM Central.
  Supabase Auth returned HTTP 200, and the commissioner confirmed the email
  **arrived**. The link was not used while production Pages remains undeployed.
  The temporary email QA workflow was removed.
- December 1, 2026 external inbox QA: a one-shot Action created a tagged, temporary Auth user at the commissioner's approved dotless Gmail alias and requested a real reset email to the production Pages URL ([request run](https://github.com/pollackelliott/big-ten-survivor-basketball-2027/actions/runs/46559287955)). The commissioner confirmed **email received, link opened, and password change succeeded**. A separate guarded [cleanup Action](https://github.com/pollackelliott/big-ten-survivor-basketball-2027/actions/runs/46559784906) removed only QA user `6de84613-1631-4497-9450-048c717787bc`, and live SQL verified **0 temporary Auth/profile rows, 1 commissioner Auth user, 0 picks, 0 finals, 160 games, Week 1 closed**. Both one-shot triggers were removed after use.
- Email-delivery limitation: Google's dotted and dotless Gmail addresses share one underlying mailbox. This test proves the working recovery round-trip for the alternate Auth email string, but **does not prove deliverability to an unrelated provider/inbox**. A completely independent non-organization address is still recommended before opening registration, given Supabase's default sender restrictions; configure external SMTP or an Auth email hook only if testing establishes a need. The commissioner does not want to buy a domain and no such purchase is planned.
- Score-sync safeguards now reject ESPN final results whose declared winner
  disagrees with the score, validate the reversed February 5 fixture through
  the complete parse/match/write pipeline, and test idempotence and skipping
  already-final games during normal scheduled updates.
- A second live rollback-only gameplay pass completed successfully, including
  authenticated pick RPC simulation, hidden/revealed picks, commissioner
  corrections, and eligibility/lock enforcement. A post-test read confirmed
  **0 picks, 0 finals, 1 Auth user, and Week 1 closed**.
- December 1 isolated end-to-end signup QA: [GitHub Actions run](https://github.com/pollackelliott/big-ten-survivor-basketball-2027/actions/runs/46561513770) passed with a disposable local Supabase stack using the exact production schema and all 160 seeded games. Email confirmation was disabled **only locally**, Week 1 opened **only locally**, and Playwright submitted the real signup form with name, email, password, Northwestern fandom and a Northwestern Week 1 pick. It verified a returned Auth session, one persisted player and pick, 18 eligible options, and hidden-before-lock public board behavior; it then removed the local user/profile/pick and stopped the stack. No production Auth or week settings were modified.\n- Frontend contract tests also verify that signup is absent while Week 1 is
  closed or locked, appears with all 18 options only within its opening window,
  prevents double-click duplicate registration, and shows Auth email-delivery
  errors honestly. These are safe mocks: no real signup window was opened and
  no actual email or user was created during this test.
- Security inspection: RLS is enabled for all five public tables; direct player,
  pick, and admin table access is not granted to browser roles. Supabase's
  security advisor flags intentional controlled security-definer RPCs and the
  account-level leaked-password protection setting for launch review.

## Intended production infrastructure

- GitHub Pages: `https://pollackelliott.github.io/big-ten-survivor-basketball-2027/`
- Supabase project name: `Big Ten Survivor - Basketball 2027`
- Supabase organization: existing `Big Ten Survivor` organization
- Plan: Free
- Auth: email/password; switch Confirm email OFF before public signups to support
  a true single-step signup plus immediate Week 1 pick
- Browser: publishable key only
- GitHub Actions: `SUPABASE_SECRET_KEY` configured as repository secret;
  secret key never appears in source or browser configuration

## Build sequence

1. [x] Validate schedule/rules on the build branch.
2. [x] Create Supabase project manually in the existing Big Ten Survivor organization.
3. [x] Apply `supabase/schema.sql`.
4. [x] Seed and verify the live season data (via the Supabase SQL connection,
   equivalent to the data loaded by `scripts/initialize_season.py`).
5. [x] Configure Auth URLs and commissioner user (keep public signups closed).
6. [x] Add browser publishable configuration (public key only).
7. [x] Implement and locally preview the initial UI using Big Ten Football theme
   + SEC Basketball functionality. Continue end-to-end Auth/UI QA before launch.
8. [~] Score workflow and dry-run code added; Actions secret configured,
   160/160 ESPN reconciliation and idempotence passed (0 would-update),
   and 155 tipoffs safely hydrated. Exercise an actual result update only in a
   rollback-safe test before launch; scheduled automation stays inactive on build.
9. [~] Rollback-only gameplay/commissioner QA, visual review, and real Auth/RLS
   checks passed. A full real-browser one-step signup plus Week 1 pick passed
   against disposable Supabase with launch-equivalent email-confirmation settings.
   Still required before actual public opening: confirm the production Auth
   setting transition, a controlled production signup/pick smoke test at the
   approved opening, and preferably an unrelated-mailbox delivery check.
   Do not open registration or Week 1 to the public before commissioner approval.
10. [x] Merge approved build to `main` and deploy the **closed** GitHub Pages site.\n11. [ ] Open registration and Week 1 only on explicit commissioner approval after final launch QA.
