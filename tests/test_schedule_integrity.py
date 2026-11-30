import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import unittest


DATA = json.loads(
    (Path(__file__).resolve().parents[1] / "data" / "normalized-schedule.json")
    .read_text(encoding="utf-8")
)


class ScheduleIntegrityTests(unittest.TestCase):
    def test_basic_counts(self):
        self.assertEqual(DATA["conference"], "Big Ten")
        self.assertEqual(DATA["season"], 2027)
        self.assertEqual(len(DATA["teams"]), 18)
        self.assertEqual(len(DATA["games"]), 160)

    def test_no_pre_survivor_games(self):
        self.assertTrue(all(g["scheduled_date"] >= "2027-01-02" for g in DATA["games"]))

    def test_week_game_totals(self):
        expected = {1: 9, 2: 18, 3: 17, 4: 16, 5: 17, 6: 14, 7: 17, 8: 17, 9: 18, 10: 17}
        actual = Counter(g["week"] for g in DATA["games"])
        self.assertEqual(dict(actual), expected)

    def test_slots_match_calendar_day(self):
        for g in DATA["games"]:
            weekday = date.fromisoformat(g["scheduled_date"]).weekday()
            expected = "midweek" if weekday <= 3 else "weekend"
            self.assertEqual(g["slot"], expected, g)

    def test_mini_byes_and_eligible_buckets(self):
        teams = DATA["teams"]
        expected_mini = {int(k): v for k, v in DATA["mini_byes"].items()}
        for week in range(2, 11):
            games = [g for g in DATA["games"] if g["week"] == week]
            per_team = defaultdict(list)
            for g in games:
                per_team[g["away"]].append(g)
                per_team[g["home"]].append(g)
            mini = sorted(t for t in teams if len(per_team[t]) == 1)
            self.assertEqual(mini, sorted(expected_mini[week]))
            for team in teams:
                self.assertIn(len(per_team[team]), {1, 2})
                if len(per_team[team]) == 2:
                    self.assertEqual(
                        sorted(g["slot"] for g in per_team[team]),
                        ["midweek", "weekend"],
                    )

    def test_commissioner_confirmed_week_six_orientation_is_present(self):
        matches = [
            g for g in DATA["games"]
            if g["week"] == 6
            and {g["away"], g["home"]} == {"Illinois", "Michigan State"}
        ]
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["away"], "Michigan State")
        self.assertEqual(matches[0]["home"], "Illinois")
        self.assertEqual(matches[0]["scheduled_date"], "2027-02-05")


if __name__ == "__main__":
    unittest.main()
