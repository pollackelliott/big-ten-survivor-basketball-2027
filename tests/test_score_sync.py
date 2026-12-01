import importlib.util
from datetime import date, datetime
from pathlib import Path
import unittest
from unittest.mock import patch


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
            "away": "Michigan State", "home": "Illinois",
        }
        events = {
            date(2027, 2, 5): [{
                "event_id": "1", "away": "Michigan State", "home": "Illinois",
                "tipoff_at": "2027-02-06T01:00:00Z",
                "away_score": None, "home_score": None,
                "is_final": False, "winner": None,
            }]
        }
        self.assertEqual(score_sync.match_game(game, events)["event_id"], "1")

    def test_home_away_disagreement_is_rejected(self):
        game = {
            "week": 2, "slot": "midweek", "scheduled_date": "2027-01-05",
            "away": "Purdue", "home": "Illinois",
        }
        events = {
            date(2027, 1, 5): [{
                "event_id": "1", "away": "Illinois", "home": "Purdue",
                "tipoff_at": "2027-01-06T01:00:00Z",
                "away_score": None, "home_score": None,
                "is_final": False, "winner": None,
            }]
        }
        with self.assertRaises(RuntimeError):
            score_sync.match_game(game, events)

    def test_approved_illinois_msu_reversal_transposes_scores(self):
        game = {
            "week": 6, "slot": "weekend", "scheduled_date": "2027-02-05",
            "away": "Michigan State", "home": "Illinois",
        }
        events = {
            date(2027, 2, 5): [{
                "event_id": "espn-event", "away": "Illinois", "home": "Michigan State",
                "tipoff_at": "2027-02-06T01:00:00Z",
                "away_score": 85, "home_score": 74,
                "is_final": True, "winner": "Illinois",
            }]
        }
        result = score_sync.match_game(game, events)
        self.assertEqual(result["away"], "Michigan State")
        self.assertEqual(result["home"], "Illinois")
        self.assertEqual(result["away_score"], 74)
        self.assertEqual(result["home_score"], 85)
        self.assertEqual(result["winner"], "Illinois")
        # The ESPN event object must remain unchanged for any other consumers.
        self.assertEqual(events[date(2027, 2, 5)][0]["away_score"], 85)

    def test_tbd_tipoff_is_not_treated_as_real_time(self):
        event = {
            "id": "tbd-test", "date": "2027-02-05T00:00:00Z",
            "competitions": [{
                "timeTBD": True,
                "competitors": [
                    {"homeAway": "home", "team": {"location": "Illinois"}},
                    {"homeAway": "away", "team": {"location": "Michigan State"}},
                ],
                "status": {"type": {"completed": False, "detail": "Time TBD"}},
            }],
        }
        self.assertIsNone(score_sync.parse_event(event)["tipoff_at"])

    def test_times_only_never_changes_scores_or_final_flags(self):
        game = {
            "id": 42, "week": 2, "away": "Illinois", "home": "Iowa",
            "tipoff_at": None, "away_score": None, "home_score": None,
            "winner": None, "is_final": False,
        }
        event = {
            "tipoff_at": "2027-01-06T00:00:00Z",
            "away_score": 78, "home_score": 71,
            "winner": "Illinois", "is_final": True,
        }
        with patch.object(score_sync, "supabase_patch_game") as patch_game:
            self.assertTrue(score_sync.sync_game(game, event, times_only=True))
            payload = patch_game.call_args.args[1]
            self.assertEqual(set(payload), {"tipoff_at", "updated_at"})
            self.assertEqual(payload["tipoff_at"], "2027-01-06T00:00:00Z")

        event["tipoff_at"] = None
        with patch.object(score_sync, "supabase_patch_game") as patch_game:
            self.assertFalse(score_sync.sync_game(game, event, times_only=True))
            patch_game.assert_not_called()

    def test_same_tipoff_in_different_iso_formats_is_not_updated(self):
        game = {
            "id": 42, "week": 2, "away": "Illinois", "home": "Iowa",
            "tipoff_at": "2027-01-06T00:00:00+00:00", "away_score": None,
            "home_score": None, "winner": None, "is_final": False,
        }
        event = {
            "tipoff_at": "2027-01-06T00:00Z", "away_score": None,
            "home_score": None, "winner": None, "is_final": False,
        }
        with patch.object(score_sync, "supabase_patch_game") as patch_game:
            self.assertFalse(score_sync.sync_game(game, event, times_only=True))
            patch_game.assert_not_called()

    def test_dry_run_never_writes_a_game(self):
        game = {
            "id": 42, "week": 2, "away": "Illinois", "home": "Iowa",
            "tipoff_at": None, "away_score": None, "home_score": None,
            "winner": None, "is_final": False,
        }
        event = {
            "tipoff_at": "2027-01-06T00:00:00Z",
            "away_score": None, "home_score": None,
            "winner": None, "is_final": False,
        }
        with patch.object(score_sync, "supabase_patch_game") as patch_game:
            self.assertTrue(score_sync.sync_game(game, event, dry_run=True))
            patch_game.assert_not_called()

    def test_non_final_to_final_update_writes_once(self):
        game = {
            "id": 42, "week": 2, "away": "Illinois", "home": "Iowa",
            "tipoff_at": None, "away_score": None, "home_score": None,
            "winner": None, "is_final": False,
        }
        event = {
            "tipoff_at": "2027-01-06T00:00:00Z",
            "away_score": 78, "home_score": 71,
            "winner": "Illinois", "is_final": True,
        }
        with patch.object(score_sync, "supabase_patch_game") as patch_game:
            self.assertTrue(score_sync.sync_game(game, event))
            patch_game.assert_called_once()
            self.assertEqual(patch_game.call_args.args[0], 42)
            self.assertEqual(patch_game.call_args.args[1]["winner"], "Illinois")

    def test_reversed_illinois_fixture_full_score_update_is_correct(self):
        # Follow a real ESPN event all the way to the DB write payload. ESPN
        # reversed this one venue; canonical away/home and scores must survive.
        game = {
            "id": 88, "week": 6, "slot": "weekend",
            "scheduled_date": "2027-02-05",
            "away": "Michigan State", "home": "Illinois",
            "tipoff_at": None, "away_score": None, "home_score": None,
            "winner": None, "is_final": False,
        }
        raw = {
            "id": "espn-reversed-fixture", "date": "2027-02-06T01:00:00Z",
            "competitions": [{
                "competitors": [
                    {"homeAway": "home", "team": {"location": "Michigan State"}, "score": "74"},
                    {"homeAway": "away", "team": {"location": "Illinois"}, "score": "85"},
                ],
                "status": {"type": {"completed": True}},
            }],
        }
        event = score_sync.match_game(game, {date(2027, 2, 5): [score_sync.parse_event(raw)]})
        with patch.object(score_sync, "supabase_patch_game") as patch_game:
            self.assertTrue(score_sync.sync_game(game, event))
            payload = patch_game.call_args.args[1]
            self.assertEqual(payload["away_score"], 74)
            self.assertEqual(payload["home_score"], 85)
            self.assertEqual(payload["winner"], "Illinois")
            self.assertTrue(payload["is_final"])

    def test_completed_result_with_identical_scores_is_idempotent(self):
        game = {
            "id": 42, "week": 2, "away": "Illinois", "home": "Iowa",
            "tipoff_at": "2027-01-06T00:00:00+00:00",
            "away_score": 78, "home_score": 71,
            "winner": "Illinois", "is_final": True,
        }
        event = {
            "tipoff_at": "2027-01-06T00:00Z",
            "away_score": 78, "home_score": 71,
            "winner": "Illinois", "is_final": True,
        }
        with patch.object(score_sync, "supabase_patch_game") as patch_game:
            self.assertFalse(score_sync.sync_game(game, event))
            patch_game.assert_not_called()

    def test_routine_sync_skips_fully_recorded_final_games(self):
        # A commissioner's correction to a completed game is not overwritten
        # by the normal scheduled updater. Manual --all remains explicit.
        finalized = {
            "scheduled_date": "2027-01-05", "is_final": True,
            "tipoff_at": "2027-01-06T00:00:00Z",
            "away_score": 65, "home_score": 72,
        }
        upcoming = {
            "scheduled_date": "2027-01-07", "is_final": False,
            "tipoff_at": None, "away_score": None, "home_score": None,
        }

        class OnGameDay(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2027, 1, 6, 12, 0, tzinfo=tz)

        with patch.object(score_sync, "supabase_get", return_value=[finalized, upcoming]):
            with patch.object(score_sync, "datetime", OnGameDay):
                self.assertEqual(score_sync.relevant_games(None, False), [upcoming])

    def test_rejects_final_winner_disagreeing_with_scores(self):
        game = {
            "id": 42, "week": 2, "away": "Illinois", "home": "Iowa",
            "tipoff_at": None, "away_score": None, "home_score": None,
            "winner": None, "is_final": False,
        }
        event = {
            "tipoff_at": "2027-01-06T00:00:00Z",
            "away_score": 78, "home_score": 71,
            "winner": "Iowa", "is_final": True,
        }
        with patch.object(score_sync, "supabase_patch_game") as patch_game:
            with self.assertRaisesRegex(RuntimeError, "winner disagrees with scores"):
                score_sync.sync_game(game, event)
            patch_game.assert_not_called()

    def test_rejects_final_tie_before_write(self):
        game = {
            "id": 42, "week": 2, "away": "Illinois", "home": "Iowa",
            "tipoff_at": None, "away_score": None, "home_score": None,
            "winner": None, "is_final": False,
        }
        event = {
            "tipoff_at": "2027-01-06T00:00:00Z",
            "away_score": 71, "home_score": 71,
            "winner": None, "is_final": True,
        }
        with patch.object(score_sync, "supabase_patch_game") as patch_game:
            with self.assertRaises(RuntimeError):
                score_sync.sync_game(game, event)
            patch_game.assert_not_called()


if __name__ == "__main__":
    unittest.main()
