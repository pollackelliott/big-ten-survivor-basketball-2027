# Schedule data

`normalized-schedule.json` is the canonical application schedule for Big Ten Survivor Basketball 2027.

## Sources

1. `2027 Big Ten Basketball Schedule Grid.xlsx`
   - SHA-256: `911ff09462a356a40f8dcced8a33f20e904c28ad1bb142ad69fc4140373bcebe`
   - Supplies the Survivor week structure and intended matchup grid.
2. Big Ten Conference official 2026-27 conference schedule:
   - https://bigten.org/news/2026/9/17/big-ten-announces-2026-27-mens-basketball-conference-schedule.aspx
   - Supplies exact calendar dates.
3. Commissioner-confirmed workbook orientation is authoritative for matchup home/away where a source discrepancy exists. For February 5, both teams' live athletics schedules independently confirm Michigan State **at Illinois**, despite the original conference announcement reversing the fixture:
   - https://fightingillini.com/game-center/29614
   - https://msuspartans.com/sports/mbball/schedule

ESPN's November 30, 2026 scoreboard feed also reverses that one game, listing
Illinois at Michigan State. `scripts/update_scores.py` has a narrowly scoped
exception for the confirmed February 5 fixture. It retains Michigan State as
away and Illinois as home and transposes ESPN's away/home score fields if ESPN
has not corrected its listing by game day. Other unexpected reversals still
fail safely and require investigation.

Only Survivor Weeks 1-10 are stored in application data.

## Validation

- 18 Big Ten teams.
- 160 Survivor games.
- Week game totals: W1 9; W2 18; W3 17; W4 16; W5 17; W6 14; W7 17; W8 17; W9 18; W10 17.
- Weeks 2-10 mini-bye teams are derived by a one-game weekly count.
- Every 2027 eligible Weeks 2-10 team has exactly one MIDWEEK and one WEEKEND game.
- MIDWEEK = Monday-Thursday.
- WEEKEND = Friday-Sunday.
- Week 6 Michigan State at Illinois is stored as **Michigan State at Illinois** on February 5, 2027, matching the commissioner-confirmed workbook orientation.

The application should never infer eligibility from bucket membership. Eligibility is based on the number of scheduled games in the Survivor week.

## ESPN tipoff hydration — November 30, 2026

The automated metadata-only pass matched all **160/160** survivor games to ESPN,
then imported **155** firm tipoff times. Five games had ESPN TBD times and
correctly kept `tipoff_at = NULL`:

- Jan 30 — Ohio State at Michigan
- Jan 30 — Purdue at Michigan State
- Feb 6 — Indiana at Nebraska
- Feb 6 — Iowa at UCLA
- Feb 6 — Michigan at Wisconsin

Future score automation will fill those times if ESPN publishes them. No score,
winner, or final-state fields were changed by the metadata-only pass.
