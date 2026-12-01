#!/usr/bin/env python3
"""Seed Big Ten Survivor Basketball 2027 from data/normalized-schedule.json.

Environment variables:
  SUPABASE_URL
  SUPABASE_SECRET_KEY

The secret key is backend-only and must never be written to the repository.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "normalized-schedule.json"
CHICAGO = ZoneInfo("America/Chicago")

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_SECRET_KEY = os.environ.get("SUPABASE_SECRET_KEY", "")


def fail(message: str) -> None:
    raise RuntimeError(message)


def headers(prefer: str | None = None) -> dict[str, str]:
    if not SUPABASE_URL or not SUPABASE_SECRET_KEY:
        fail("SUPABASE_URL and SUPABASE_SECRET_KEY are required")
    result = {
        "apikey": SUPABASE_SECRET_KEY,
        "Authorization": f"Bearer {SUPABASE_SECRET_KEY}",
        "Content-Type": "application/json",
    }
    if prefer:
        result["Prefer"] = prefer
    return result


def central_iso(day: date, clock: time) -> str:
    return datetime.combine(day, clock, tzinfo=CHICAGO).isoformat()


def week_rows() -> list[dict]:
    rows = []
    for week in range(1, 11):
        if week == 1:
            start = date(2027, 1, 2)
            end = date(2027, 1, 3)
            opens_at = None
            locks_at = central_iso(start, time(10, 59))
        else:
            start = date(2027, 1, 4) + timedelta(days=(week - 2) * 7)
            end = start + timedelta(days=6)
            opens_at = central_iso(start, time(5, 0))
            # First Tuesday conference tip, verified for the 2027 schedule.
            # Recheck if game times move; commissioners can override the window.
            first_tuesday_tips = {2: time(17), 3: time(17), 4: time(18),
                                  5: time(17), 6: time(17), 7: time(17, 30),
                                  8: time(18), 9: time(17), 10: time(18)}
            locks_at = central_iso(start + timedelta(days=1), first_tuesday_tips[week])
        rows.append({
            "week": week,
            "label": f"Week {week}",
            "opens_at": opens_at,
            "locks_at": locks_at,
            "week_start_date": start.isoformat(),
            "week_end_date": end.isoformat(),
            "lock_note": None,
        })
    return rows


def validate_schedule(data: dict) -> None:
    teams = set(data["teams"])
    games = data["games"]
    if data.get("conference") != "Big Ten" or data.get("season") != 2027:
        fail("Unexpected schedule metadata")
    if len(teams) != 18:
        fail(f"Expected 18 Big Ten teams, found {len(teams)}")
    if len(games) != 160:
        fail(f"Expected 160 Survivor games, found {len(games)}")
    if any(g["scheduled_date"] < "2027-01-02" for g in games):
        fail("Pre-Survivor games must not exist in app data")
    for g in games:
        if g["slot"] not in {"midweek", "weekend"}:
            fail(f"Invalid slot: {g}")
        if g["away"] not in teams or g["home"] not in teams:
            fail(f"Unknown Big Ten team: {g}")
    for week in range(2, 11):
        counts = {team: 0 for team in teams}
        for g in games:
            if g["week"] == week:
                counts[g["away"]] += 1
                counts[g["home"]] += 1
        if any(n not in {1, 2} for n in counts.values()):
            fail(f"Week {week} has an invalid team game count: {counts}")


def rest_upsert(table: str, rows: list[dict], on_conflict: str) -> None:
    response = requests.post(
        f"{SUPABASE_URL}/rest/v1/{table}",
        headers=headers("resolution=merge-duplicates,return=minimal"),
        params={"on_conflict": on_conflict},
        json=rows,
        timeout=60,
    )
    response.raise_for_status()


def main() -> None:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    validate_schedule(data)

    rest_upsert("weeks", week_rows(), "week")

    games = [{
        "week": g["week"],
        "slot": g["slot"],
        "away": g["away"],
        "home": g["home"],
        "scheduled_date": g["scheduled_date"],
        "tipoff_at": None,
        "away_score": None,
        "home_score": None,
        "winner": None,
        "is_final": False,
    } for g in data["games"]]
    rest_upsert("games", games, "week,away,home")

    print(f"Seeded 10 weeks and {len(games)} Big Ten Survivor games.")
    print("Week 1 remains CLOSED until the commissioner explicitly opens it.")


if __name__ == "__main__":
    main()
