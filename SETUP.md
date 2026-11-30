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

## Intended production infrastructure

- GitHub Pages: `https://pollackelliott.github.io/big-ten-survivor-basketball-2027/`
- Supabase project name: `Big Ten Survivor - Basketball 2027`
- Supabase organization: existing `Big Ten Survivor` organization
- Plan: Free
- Auth: email/password; email confirmation currently enabled (revisit before launch)
- Browser: publishable key only
- GitHub Actions: secret key only

## Build sequence

1. [x] Validate schedule/rules on the build branch.
2. [x] Create Supabase project manually in the existing Big Ten Survivor organization.
3. [x] Apply `supabase/schema.sql`.
4. [x] Seed and verify the live season data (via the Supabase SQL connection,
   equivalent to the data loaded by `scripts/initialize_season.py`).
5. [x] Configure Auth URLs and commissioner user (keep public signups closed).
6. Add browser publishable configuration.
7. Build/preview UI using Big Ten Football theme + SEC Basketball functionality.
8. Add score automation secret and test ESPN sync.
9. Run rollback gameplay QA + real Auth QA.
10. Merge to `main`, enable production Pages, and only then open Week 1 on commissioner approval.
