# Big Ten Survivor Basketball 2027 — Canonical Gameplay

This file is the gameplay source of truth. The application, database, tests, and commissioner tools must implement these rules.

## Season structure

- 10 Survivor weeks.
- Week 1 is the conference slate on Saturday-Sunday, January 2-3, 2027.
- Weeks 2-10 run Monday through Sunday.
- Conference games before Survivor Week 1 are outside the game and are not loaded into application data.
- One Big Ten team is picked per player per week.
- A school may be picked only once during the Survivor season.
- Big Ten Tournament games are not part of Survivor.

## Weekly game buckets

Visible schedule sections are:

- **MIDWEEK:** Monday, Tuesday, Wednesday, Thursday.
- **WEEKEND:** Friday, Saturday, Sunday.

Eligibility is based on total games in the Monday-Sunday Survivor week, not on having exactly one game in each visual bucket.

For the 2027 schedule, every eligible team in Weeks 2-10 happens to have exactly one MIDWEEK game and one WEEKEND game.

## Eligibility

### Week 1

Every team has exactly one Survivor game and is eligible.

### Weeks 2-10

A team is eligible if and only if it has exactly two scheduled conference games in that Survivor week.

A team with only one game is a **mini-bye** team and is ineligible to be picked. Its game still appears in the weekly schedule.

## Pick windows

- Week 1 signup and the Week 1 pick use the same flow.
- Week 1 remains closed until the commissioner explicitly opens it.
- Week 1 locks Saturday, January 2, 2027 at 10:59 AM Central.
- Weeks 2-10 normally open Monday at 5:00 AM Central.
- Weeks 2-10 normally lock at the first Tuesday conference tipoff (Central time), with one simultaneous reveal for the entire pool.
- The 2027 verified Tuesday first tips are 5:00 PM in Weeks 2, 3, 5, 6, and 9; 5:30 PM in Week 7; and 6:00 PM in Weeks 4, 8, and 10.
- Recheck these times if ESPN reports a reschedule and adjust the universal weekly lock when needed.
- The commissioner may move a weekly lock earlier when the schedule requires it.
- There is one universal weekly lock; there are no team-specific locks.
- Picks remain hidden from other players until the weekly lock and reveal simultaneously.
- A player may edit their own pick until the weekly lock.
- A missed pick at lock is immediate elimination.

## Results and strikes

### Week 1

- Win: safe, no strike.
- Loss: one strike.
- A player cannot be eliminated solely by the Week 1 game result.

### Weeks 2-10

- 2-0: safe.
- 1-1: one strike.
- 0-2: immediate elimination.
- Three completed strike weeks eliminate a player.

Strikes are derived from game results; they are not a mutable counter.

## First-game loss behavior

The first chronological game for the selected team is used for immediate in-week progression.

- If that first game is lost, the pick immediately becomes yellow/warning because 2-0 is impossible.
- If the player entered the week with two completed strikes, that first-game loss immediately eliminates the player.
- The weekly pick remains yellow until the second game resolves the final weekly record.
- If the final record is 1-1, the pick is yellow; if that is strike three, it is yellow + strikethrough.
- If the final record is 0-2, the pick is red + strikethrough.

This logic deliberately does not depend on whether the first game falls in the MIDWEEK or WEEKEND display bucket.

## Pool conclusion

Individual players may be eliminated before the week ends, but the pool cannot end until the entire Survivor week is complete.

After a completed Survivor week:

- exactly one survivor -> champion; pool freezes.
- zero survivors -> no winner; pool freezes.
- more than one survivor -> continue.

Once the pool ends, future missed picks or results cannot change the outcome.

## Display / standings behavior

- Main grid has frozen Player and STR columns.
- Alive players sort by strikes ascending, then last name A-Z.
- Eliminated players always appear below alive players.
- Eliminated players sort by elimination week descending (most recently eliminated first), then last name A-Z.
- Eliminated players show a blank STR cell.
- Picks are hidden until the weekly lock, except a player may see their own pick.
- Weekly schedule popup is separated into MIDWEEK and WEEKEND.
- Mini-byes are shown only in weeks where at least one team has a mini-bye.
- Before reveal, games sort alphabetically.
- After reveal, games with the highest pick count for either team sort first; ties are alphabetical.
- Games are not displayed chronologically for sorting purposes.

## Commissioner behavior

Commissioner controls match SEC Basketball 2027:

- edit/delete player picks;
- override weekly opening and lock windows;
- manually correct game results;
- handle rare postponements/cancellations case by case.

## Signup and payment

- Signup collects name, email, password, optional Favorite Big Ten Team, and Week 1 pick.
- Signup and Week 1 picks open simultaneously.
- Entry fee: $25.
- Week 1 does not open until commissioner approval after production QA.
