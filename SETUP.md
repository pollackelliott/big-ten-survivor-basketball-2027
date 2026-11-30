# Big Ten Survivor Basketball 2027 — Setup / Operations

## Current state

- Repository: `pollackelliott/big-ten-survivor-basketball-2027`
- Build branch: `build/big-ten-basketball-2027`
- Production branch: `main`
- Supabase: not created yet
- Week 1: must remain closed until final production QA and commissioner approval

## Intended production infrastructure

- GitHub Pages: `https://pollackelliott.github.io/big-ten-survivor-basketball-2027/`
- Supabase project name: `Big Ten Survivor - Basketball 2027`
- Supabase organization: existing `Big Ten Survivor` organization
- Plan: Free
- Auth: email/password; confirm-email disabled after commissioner setup
- Browser: publishable key only
- GitHub Actions: secret key only

## Build sequence

1. Validate schedule/rules on the build branch.
2. Create Supabase project manually in the existing Big Ten Survivor organization.
3. Apply `supabase/schema.sql`.
4. Run `scripts/initialize_season.py`.
5. Configure Auth URLs and commissioner user.
6. Add browser publishable configuration.
7. Build/preview UI using Big Ten Football theme + SEC Basketball functionality.
8. Add score automation secret and test ESPN sync.
9. Run rollback gameplay QA + real Auth QA.
10. Merge to `main`, enable production Pages, and only then open Week 1 on commissioner approval.
