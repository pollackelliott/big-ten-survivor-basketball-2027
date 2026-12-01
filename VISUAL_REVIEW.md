# Big Ten Basketball 2027 — Visual Review

This is a **non-production, screenshot-based** review of the current
\`build/big-ten-basketball-2027\` branch. It is not an interactive deployment.

## Open the screenshots

1. Open [Capture Big Ten Basketball Visual Review](https://github.com/pollackelliott/big-ten-survivor-basketball-2027/actions/workflows/capture-visual-review.yml).
2. Select the most recent **successful** run.
3. Under **Artifacts**, download **big-ten-basketball-visual-review**.
4. Open the PNG screenshots in the downloaded ZIP. Artifacts are retained for 14 days.

If the run failed or has no artifact, do not treat the preview as ready. The
run logs will identify what needs to be fixed.

## Screenshots to inspect

| File | What to review |
| --- | --- |
| \`01-desktop-grid.png\` | Blue/navy theme, white STR column, 10-week grid, placeholder rows |
| \`02-desktop-week-1.png\` | Week 1 one-game schedule and selections |
| \`03-desktop-week-6-minibyes.png\` | MIDWEEK/WEEKEND split, mini-bye line, Illinois home fixture |
| \`04-desktop-closed-signup.png\` | Signup remains closed; returning-player login visible |
| \`05-desktop-rules.png\` | Big Ten-specific rules, dates, $25 payment/contact |
| \`06-phone-grid.png\` | Mobile horizontal grid and readability |
| \`07-phone-week-6-minibyes.png\` | Mobile weekly popup and mini-bye chips |
| \`08-phone-closed-signup.png\` | Mobile closed-signup screen |
| \`09-phone-rules.png\` | Mobile Rules layout |

## What to send back

Please identify anything that looks wrong or differs from SEC Basketball's
finished layout or Big Ten Football's blue/navy styling. A screenshot filename
plus your requested change is enough.

## Boundaries

- These captures use only public schedule and standings reads.
- They do not create players, submit picks, send emails, or open Week 1.
- No deployment to GitHub Pages \`main\` occurs.
- The actual one-step public signup + pick and ordinary-player password reset
  must still be tested in a separately approved controlled environment.
- No custom domain will be purchased.
