#!/usr/bin/env python3
"""
Sync Big Ten Survivor Basketball 2027 game metadata/results from ESPN.

The normalized Supabase schedule remains authoritative for:
  - survivor week
  - MIDWEEK vs WEEKEND display bucket
  - matchup
  - exact scheduled date from the official Big Ten schedule

ESPN is used only to:
  - fill exact tipoff_at once published
  - update scores
  - mark games final and set winner

Because scheduled_date is already exact, ESPN matching searches that date only.
For the February 5 Michigan State at Illinois game, the commissioner-confirmed
workbook and both schools' official schedules overrule ESPN's reversed listing.
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
import os
import sys
from zoneinfo import ZoneInfo

import requests

CHICAGO = ZoneInfo("America/Chicago")
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_SECRET_KEY = os.environ.get("SUPABASE_SECRET_KEY", "")

BIG_TEN_TEAMS = {
    "Illinois", "Indiana", "Iowa", "Maryland", "Michigan", "Michigan State",
    "Minnesota", "Nebraska", "Northwestern", "Ohio State", "Oregon",
    "Penn State", "Purdue", "Rutgers", "UCLA", "USC", "Washington", "Wisconsin",
}

NAME_FIXES = {
    "Michigan St": "Michigan State",
    "Michigan St.": "Michigan State",
    "Penn St": "Penn State",
    "Penn St.": "Penn State",
    "Ohio St": "Ohio State",
    "Ohio St.": "Ohio State",
    "Southern California": "USC",
    "USC Trojans": "USC",
    "UCLA Bruins": "UCLA",
}



def normalize_name(value: str) -> str:
    clean = " ".join(str(value).strip().split())
    canonical = {team.lower(): team for team in BIG_TEN_TEAMS}
    aliases = {alias.lower(): target for alias, target in NAME_FIXES.items()}
    return aliases.get(clean.lower(), canonical.get(clean.lower(), clean))


def headers() -> dict[str, str]:
    if not SUPABASE_SECRET_KEY:
        raise RuntimeError("SUPABASE_SECRET_KEY is not configured")
    return {
        "apikey": SUPABASE_SECRET_KEY,
        "Content-Type": "application/json",
    }


def supabase_get(table: str, params: dict) -> list[dict]:
    response = requests.get(
        f"{SUPABASE_URL}/rest/v1/{table}",
        headers=headers(),
        params=params,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def supabase_patch_game(game_id: int, payload: dict) -> None:
    response = requests.patch(
        f"{SUPABASE_URL}/rest/v1/games",
        headers={**headers(), "Prefer": "return=minimal"},
        params={"id": f"eq.{game_id}"},
        json=payload,
        timeout=30,
    )
    response.raise_for_status()


def fetch_scoreboard(day: date) -> list[dict]:
    url = (
        "https://site.api.espn.com/apis/site/v2/sports/basketball/"
        "mens-college-basketball/scoreboard"
    )
    response = requests.get(
        url,
        params={
            "dates": day.strftime("%Y%m%d"),
            "groups": 50,
            "limit": 500,
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json().get("events", [])


def parse_event(event: dict) -> dict:
    competition = event["competitions"][0]
    competitors = competition["competitors"]
    home = next(row for row in competitors if row["homeAway"] == "home")
    away = next(row for row in competitors if row["homeAway"] == "away")
    status = competition.get("status") or event.get("status") or {}
    status_type = status.get("type") or {}
    time_unknown = (
        bool(event.get("timeTBD"))
        or bool(competition.get("timeTBD"))
        or "TBD" in str(status_type.get("detail") or "").upper()
    )

    def team_name(row: dict) -> str:
        team = row["team"]
        return normalize_name(team.get("location") or team.get("displayName"))

    def score(row: dict) -> int | None:
        raw = row.get("score")
        if raw in (None, ""):
            return None
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None

    away_name = team_name(away)
    home_name = team_name(home)
    away_score = score(away)
    home_score = score(home)
    completed = bool(status_type.get("completed"))

    winner = None
    if completed and away_score is not None and home_score is not None:
        if away_score > home_score:
            winner = away_name
        elif home_score > away_score:
            winner = home_name

    return {
        "event_id": event.get("id"),
        "away": away_name,
        "home": home_name,
        "tipoff_at": None if time_unknown else event.get("date"),
        "away_score": away_score,
        "home_score": home_score,
        "is_final": completed,
        "winner": winner,
    }


def candidate_days(game: dict) -> list[date]:
    # The official Big Ten schedule supplies the exact calendar date.
    return [date.fromisoformat(game["scheduled_date"])]


def load_events(days: set[date]) -> dict[date, list[dict]]:
    cache: dict[date, list[dict]] = {}
    for day in sorted(days):
        parsed = []
        for raw in fetch_scoreboard(day):
            try:
                parsed.append(parse_event(raw))
            except (KeyError, StopIteration, TypeError, ValueError) as exc:
                print(
                    f"WARNING: could not parse ESPN event "
                    f"{raw.get('id', 'unknown')} on {day}: {exc}",
                    file=sys.stderr,
                )
        cache[day] = parsed
    return cache


def match_game(game: dict, events: dict[date, list[dict]]) -> dict | None:
    pair = {game["away"], game["home"]}
    matches: dict[str, dict] = {}

    for day in candidate_days(game):
        for event in events.get(day, []):
            if {event["away"], event["home"]} != pair:
                continue
            event_id = str(event.get("event_id") or f"{day}:{event['away']}:{event['home']}")
            matches[event_id] = event

    if not matches:
        return None

    if len(matches) > 1:
        raise RuntimeError(
            f"Ambiguous ESPN match for Week {game['week']} {game['slot']}: "
            f"{game['away']} @ {game['home']} ({len(matches)} events)"
        )

    event = next(iter(matches.values()))
    if event["away"] != game["away"] or event["home"] != game["home"]:
        # February 5 is the one verified source discrepancy: the schedule grid
        # and both school athletics sites say Michigan State AT Illinois, while
        # ESPN currently reverses the venue. Keep the canonical orientation and
        # transpose the score fields to the canonical away/home columns. This
        # exception must never apply to any other matchup or date.
        if (
            game["week"] == 6
            and game["scheduled_date"] == "2027-02-05"
            and game["away"] == "Michigan State"
            and game["home"] == "Illinois"
            and event["away"] == "Illinois"
            and event["home"] == "Michigan State"
        ):
            print(
                "WARNING: ESPN reverses February 5 Michigan State @ Illinois; "
                "using verified school schedules and transposing scores.",
                file=sys.stderr,
            )
            return {
                **event,
                "away": game["away"],
                "home": game["home"],
                "away_score": event["home_score"],
                "home_score": event["away_score"],
            }
        raise RuntimeError(
            f"Home/away mismatch for Week {game['week']} {game['slot']}: "
            f"schedule={game['away']} @ {game['home']}; "
            f"ESPN={event['away']} @ {event['home']}"
        )
    return event


def relevant_games(week: int | None, all_games: bool) -> list[dict]:
    params = {
        "select": "id,week,slot,away,home,scheduled_date,tipoff_at,away_score,home_score,winner,is_final",
        "order": "week.asc,scheduled_date.asc",
    }
    if week is not None:
        params["week"] = f"eq.{week}"
    rows = supabase_get("games", params)
    if all_games or week is not None:
        return rows

    today = datetime.now(CHICAGO).date()
    low = today - timedelta(days=1)
    high = today + timedelta(days=2)

    return [
        row for row in rows
        if low <= date.fromisoformat(row["scheduled_date"]) <= high
        and not (
            row["is_final"]
            and row.get("tipoff_at")
            and row.get("away_score") is not None
            and row.get("home_score") is not None
        )
    ]


def same_field(key: str, stored: object, incoming: object) -> bool:
    if key == "tipoff_at" and stored and incoming:
        # PostgREST and ESPN format the same instant differently (e.g.
        # +00:00 vs Z, or seconds included vs omitted). Avoid a pointless
        # database UPDATE on every 30-minute sync.
        try:
            a = datetime.fromisoformat(str(stored).replace("Z", "+00:00"))
            b = datetime.fromisoformat(str(incoming).replace("Z", "+00:00"))
            return a == b
        except ValueError:
            pass
    return stored == incoming


def sync_game(
    game: dict, event: dict, dry_run: bool = False, times_only: bool = False
) -> bool:
    if not times_only and event["is_final"]:
        away_score = event.get("away_score")
        home_score = event.get("home_score")
        if away_score is None or home_score is None or away_score == home_score:
            raise RuntimeError(
                f"ESPN marked {game['away']} @ {game['home']} final "
                "without two non-tied scores"
            )
        expected_winner = game["away"] if away_score > home_score else game["home"]
        if event.get("winner") != expected_winner:
            raise RuntimeError(
                f"ESPN final winner disagrees with scores for "
                f"{game['away']} @ {game['home']}: "
                f"expected {expected_winner}, got {event.get('winner')}"
            )

    if times_only:
        # A preseason metadata pass must not write scores or result states.
        if not event.get("tipoff_at"):
            return False
        payload = {
            "tipoff_at": event["tipoff_at"],
            "updated_at": datetime.now(CHICAGO).isoformat(),
        }
    else:
        payload = {
            "tipoff_at": event["tipoff_at"] if event.get("tipoff_at") else game.get("tipoff_at"),
            "away_score": event["away_score"],
            "home_score": event["home_score"],
            "winner": event["winner"],
            "is_final": event["is_final"],
            "updated_at": datetime.now(CHICAGO).isoformat(),
        }

    changed = any(
        not same_field(key, game.get(key), value)
        for key, value in payload.items()
        if key != "updated_at"
    )
    if not changed:
        return False

    if dry_run:
        print(
            f"DRY RUN: would update W{game['week']} "
            f"{game['away']} @ {game['home']} "
            f"({'tipoff only' if times_only else 'final='+str(event['is_final'])})"
        )
        return True

    supabase_patch_game(game["id"], payload)
    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--week", type=int, default=None)
    parser.add_argument(
        "--all",
        action="store_true",
        help="Inspect every scheduled game instead of the current date window.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Check ESPN matches and proposed changes without updating Supabase.",
    )
    parser.add_argument(
        "--times-only",
        action="store_true",
        help="Update known tipoff times without touching scores or game final states.",
    )
    args = parser.parse_args()

    if not SUPABASE_URL:
        raise RuntimeError("SUPABASE_URL is not configured")

    games = relevant_games(args.week, args.all)
    if not games:
        print("No relevant games to sync.")
        return

    days: set[date] = set()
    for game in games:
        days.update(candidate_days(game))

    events = load_events(days)
    matched = 0
    changed = 0
    missing = []

    for game in games:
        event = match_game(game, events)
        if event is None:
            missing.append(
                f"W{game['week']} {game['slot']}: {game['away']} @ {game['home']}"
            )
            continue

        matched += 1
        if sync_game(game, event, dry_run=args.dry_run, times_only=args.times_only):
            changed += 1
            if not args.dry_run:
                print(
                    f"Updated W{game['week']} {game['slot']}: "
                    f"{game['away']} @ {game['home']} "
                    f"(final={event['is_final']})"
                )

    print(
        f"Checked {len(games)} game(s); matched {matched}; "
        f"{'would update' if args.dry_run else 'updated'} {changed}; unmatched {len(missing)}."
    )

    if missing:
        print("Unmatched games (often normal before ESPN publishes exact listings):")
        for row in missing:
            print(f"  - {row}")


if __name__ == "__main__":
    main()
