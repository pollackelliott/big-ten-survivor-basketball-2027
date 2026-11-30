import importlib.util
from datetime import date
from pathlib import Path
import unittest


SPEC = importlib.util.spec_from_file_location(
    "score_sync", Path(__file__).resolve().parents[1] / "scripts" / "update_scores.py"
)
score_sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(score_sync)


class ScoreSyncTests(unittest.TestCase):
    def test_exact_official_date_is_only_candidate(self):
        game = {"slot": "midweek", "scheduled_date": "2027-02-25"}
        self.assertEqual(score_sync.candidate_days(game), [date(2027, 2, 25)])

    def test_normalizes_big_ten_alias(self):
        self.assertEqual(score_sync.normalize_name("Michigan St."), "Michigan State")

    def test_match_requires_same_home_and_away(self):
        game = {
            "week": 6, "slot": "weekend", "scheduled_date": "2027-02-05",
            "away": "Illinois", "home": "Michigan State",
        }
        events = {
            date(2027, 2, 5): [{
                "event_id": "1", "away": "Illinois", "home": "Michigan State",
                "tipoff_at": "2027-02-06T01:00:00Z",
                "away_score": None, "home_score": None,
                "is_final": False, "winner": None,
            }]
        }
        self.assertEqual(score_sync.match_game(game, events)["event_id"], "1")

    def test_home_away_disagreement_is_rejected(self):
        game = {
            "week": 6, "slot": "weekend", "scheduled_date": "2027-02-05",
            "away": "Illinois", "home": "Michigan State",
        }
        events = {
            date(2027, 2, 5): [{
                "event_id": "1", "away": "Michigan State", "home": "Illinois",
                "tipoff_at": "2027-02-06T01:00:00Z",
                "away_score": None, "home_score": None,
                "is_final": False, "winner": None,
            }]
        }
        with self.assertRaises(RuntimeError):
            score_sync.match_game(game, events)


if __name__ == "__main__":
    unittest.main()
