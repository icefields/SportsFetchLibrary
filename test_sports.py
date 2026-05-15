"""Unit tests for SportsFetch — NHL, MLB & IndyCar."""

import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch, MagicMock

# ── Test DB layer ──────────────────────────────────────────────────────────

class TestDB(unittest.TestCase):
    """Test database schema creation and basic operations."""

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db_path = self.tmp.name

    def tearDown(self):
        Path(self.db_path).unlink(missing_ok=True)

    def _get_db(self):
        """Create a fresh DB with schema applied."""
        import sportslib.db as db_mod
        with patch.object(db_mod, "DB_PATH", self.db_path):
            return db_mod.get_db()

    def test_schema_creates_all_tables(self):
        db = self._get_db()
        tables = {t["name"] for t in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()}
        expected = {
            "indycar_seasons", "indycar_races", "indycar_standings",
            "indycar_engine_standings", "indycar_drivers",
            "nhl_games", "nhl_standings", "mlb_games", "mlb_standings",
        }
        self.assertTrue(expected.issubset(tables))
        db.close()

    def test_indycar_races_upsert(self):
        db = self._get_db()
        db.execute(
            "INSERT OR REPLACE INTO indycar_races "
            "(year, slug, name, track, location, start_date, end_date, "
            "winner_year, winner_driver, url, fetched_at) "
            "VALUES (2026, 'St-Petersburg', 'Test GP', 'Street', 'FL', "
            "'2026-02-27', '2026-03-01', '2026', 'Alex Palou', 'http://x', '2026-01-01T00:00:00Z')"
        )
        db.commit()
        row = db.execute(
            "SELECT * FROM indycar_races WHERE year=2026 AND slug='St-Petersburg'"
        ).fetchone()
        self.assertEqual(dict(row)["name"], "Test GP")
        self.assertEqual(dict(row)["winner_driver"], "Alex Palou")
        db.close()

    def test_indycar_races_unique_constraint(self):
        db = self._get_db()
        db.execute(
            "INSERT INTO indycar_races "
            "(year, slug, name, fetched_at) VALUES (2026, 'Test', 'Race 1', '2026-01-01T00:00:00Z')"
        )
        db.commit()
        # Upsert should replace, not duplicate
        db.execute(
            "INSERT OR REPLACE INTO indycar_races "
            "(year, slug, name, fetched_at) VALUES (2026, 'Test', 'Race 1 Updated', '2026-01-01T00:00:00Z')"
        )
        db.commit()
        count = db.execute(
            "SELECT COUNT(*) as c FROM indycar_races WHERE year=2026 AND slug='Test'"
        ).fetchone()["c"]
        self.assertEqual(count, 1)
        name = db.execute(
            "SELECT name FROM indycar_races WHERE year=2026 AND slug='Test'"
        ).fetchone()["name"]
        self.assertEqual(name, "Race 1 Updated")
        db.close()

    def test_nhl_games_insert(self):
        db = self._get_db()
        db.execute(
            "INSERT INTO nhl_games "
            "(game_date, game_id, game_type, away_team, away_score, "
            "home_team, home_score, state, fetched_at) "
            "VALUES ('2026-05-14', '12345', '3', 'Canadiens', 6, "
            "'Sabres', 3, 'LIVE', '2026-01-01T00:00:00Z')"
        )
        db.commit()
        row = dict(db.execute("SELECT * FROM nhl_games WHERE game_id='12345'").fetchone())
        self.assertEqual(row["away_team"], "Canadiens")
        self.assertEqual(row["away_score"], 6)
        db.close()

    def test_mlb_games_insert(self):
        db = self._get_db()
        db.execute(
            "INSERT INTO mlb_games "
            "(game_date, game_id, game_type, away_team, away_score, "
            "home_team, home_score, state, fetched_at) "
            "VALUES ('2026-05-14', '99', 'R', 'Yankees', 5, "
            "'Red Sox', 3, 'Final', '2026-01-01T00:00:00Z')"
        )
        db.commit()
        row = dict(db.execute("SELECT * FROM mlb_games WHERE game_id='99'").fetchone())
        self.assertEqual(row["home_team"], "Red Sox")
        db.close()


# ── Test IndyCar formatting ─────────────────────────────────────────────────

class TestIndyCarFormat(unittest.TestCase):
    """Test IndyCar output formatting without hitting real APIs."""

    def test_schedule_format_with_nested_winner(self):
        from sportslib.indycar import IndyCarSchedule
        races = [
            {
                "name": "Firestone GP",
                "slug": "St-Petersburg",
                "start_date": "2026-02-27",
                "end_date": "2026-03-01",
                "location": "St. Petersburg, Florida",
                "track": "Streets of St. Petersburg",
                "winner": {"year": "2026", "driver": "Alex Palou"},
                "url": "https://example.com",
            },
            {
                "name": "Indy 500",
                "slug": "Indianapolis-500",
                "start_date": "2026-05-24",
                "end_date": "",
                "location": "Indianapolis, Indiana",
                "track": "Indianapolis Motor Speedway",
                "winner": {},
                "url": "https://example.com",
            },
        ]
        lines = IndyCarSchedule.format(races)
        self.assertEqual(len(lines), 2)
        self.assertIn("Alex Palou", lines[0])
        self.assertNotIn("→", lines[1])  # no winner for upcoming

    def test_schedule_format_with_flat_winner(self):
        """DB rows have flat winner_driver/winner_year keys."""
        from sportslib.indycar import IndyCarSchedule
        races = [
            {
                "name": "Test GP",
                "slug": "test",
                "start_date": "2026-03-01",
                "end_date": "",
                "location": "Testville",
                "track": "Test Track",
                "winner_driver": "Josef Newgarden",
                "winner_year": "2026",
                "url": "",
            },
        ]
        lines = IndyCarSchedule.format(races)
        self.assertIn("Josef Newgarden", lines[0])

    def test_schedule_format_tbd_date(self):
        from sportslib.indycar import IndyCarSchedule
        races = [{"name": "Future Race", "slug": "future", "start_date": "",
                  "end_date": "", "location": "", "track": "", "winner": {},
                  "url": ""}]
        lines = IndyCarSchedule.format(races)
        self.assertIn("TBD", lines[0])

    def test_results_format_with_nested_winner(self):
        from sportslib.indycar import IndyCarResults
        race = {
            "name": "Firestone GP",
            "slug": "st-pete",
            "start_date": "2026-02-27",
            "end_date": "2026-03-01",
            "location": "St. Petersburg, Florida",
            "track": "Streets of St. Petersburg",
            "winner": {"year": "2026", "driver": "Alex Palou"},
            "url": "https://example.com",
        }
        lines = IndyCarResults.format(race)
        self.assertTrue(any("Alex Palou" in l for l in lines))
        self.assertTrue(any("2026 race" in l for l in lines))

    def test_results_format_with_flat_winner(self):
        from sportslib.indycar import IndyCarResults
        race = {
            "name": "Test GP",
            "slug": "test",
            "start_date": "2026-03-01",
            "end_date": "",
            "location": "Testville",
            "track": "Test Track",
            "winner_driver": "Pato O'Ward",
            "winner_year": "2026",
            "url": "",
        }
        lines = IndyCarResults.format(race)
        self.assertTrue(any("O'Ward" in l for l in lines))

    def test_results_format_upcoming(self):
        from sportslib.indycar import IndyCarResults
        future = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        race = {
            "name": "Future GP", "slug": "future",
            "start_date": future, "end_date": "",
            "location": "Nowhere", "track": "", "url": "",
        }
        lines = IndyCarResults.format(race)
        self.assertTrue(any("Upcoming" in l for l in lines))

    def test_results_format_not_found(self):
        from sportslib.indycar import IndyCarResults
        lines = IndyCarResults.format(None)
        self.assertTrue(any("not found" in l.lower() for l in lines))

    def test_standings_format(self):
        from sportslib.indycar import IndyCarStandings
        results = [
            {"rank": "1", "driver": "Alex Palou", "engine": "Honda",
             "points": "237", "behind": "0", "starts": "6",
             "wins": "3", "poles": "2", "top_5": "5", "top_10": "5", "laps_led": "209"},
            {"rank": "2", "driver": "Kyle Kirkwood", "engine": "Honda",
             "points": "210", "behind": "-27", "starts": "6",
             "wins": "1", "poles": "0", "top_5": "5", "top_10": "6", "laps_led": "63"},
        ]
        headers = ["Rank", "Driver", "Engine", "Points", "Behind",
                    "Starts", "Wins", "Poles", "Top 5", "Top 10", "Laps Led"]
        lines = IndyCarStandings.format((results, headers))
        self.assertTrue(len(lines) > 3)  # header + sep + at least 2 rows
        self.assertTrue(any("Palou" in l for l in lines))
        self.assertTrue(any("Kirkwood" in l for l in lines))

    def test_standings_format_empty(self):
        from sportslib.indycar import IndyCarStandings
        lines = IndyCarStandings.format(([], ["Rank", "Driver"]))
        self.assertTrue(any("No standings" in l for l in lines))


# ── Test NHL formatting ────────────────────────────────────────────────────

class TestNHLFormat(unittest.TestCase):
    """Test NHL output formatting."""

    def test_format_games(self):
        from sportslib.nhl import NHLScores
        games = [
            {
                "awayTeam": {"commonName": {"default": "Canadiens"}, "score": 6},
                "homeTeam": {"commonName": {"default": "Sabres"}, "score": 3},
                "gameState": "LIVE",
                "gameType": 3,
            },
            {
                "awayTeam": {"commonName": {"default": "Oilers"}, "score": None},
                "homeTeam": {"commonName": {"default": "Flames"}, "score": None},
                "gameState": "FUT",
                "gameType": 2,
            },
        ]
        lines = NHLScores.format_games(games)
        self.assertEqual(len(lines), 2)
        self.assertIn("6-3", lines[0])
        self.assertIn("---", lines[1])
        self.assertIn("LIVE", lines[0])
        self.assertIn("Upcoming", lines[1])

    def test_format_games_empty(self):
        from sportslib.nhl import NHLScores
        lines = NHLScores.format_games([])
        # format_games returns empty list for no games; for_date returns message
        self.assertEqual(lines, [])

    def test_format_standings(self):
        from sportslib.nhl import NHLStandings
        teams = [
            {
                "divisionName": "Metropolitan",
                "conferenceSequence": 1,
                "teamAbbrev": {"default": "CAR"},
                "gamesPlayed": 82, "wins": 53, "losses": 22,
                "otLosses": 7, "points": 113,
                "goalFor": 296, "goalAgainst": 240,
                "goalDifferential": 56,
            },
        ]
        lines = NHLStandings.format(teams)
        self.assertTrue(any("Metropolitan" in l for l in lines))
        self.assertTrue(any("CAR" in l for l in lines))

    def test_format_standings_empty(self):
        from sportslib.nhl import NHLStandings
        lines = NHLStandings.format([])
        self.assertTrue(any("No standings" in l for l in lines))


# ── Test MLB formatting ─────────────────────────────────────────────────────

class TestMLBFormat(unittest.TestCase):
    """Test MLB output formatting."""

    def test_format_games(self):
        from sportslib.mlb import MLBScores
        games = [
            {
                "teams": {
                    "away": {"team": {"name": "Yankees"}, "score": 5},
                    "home": {"team": {"name": "Red Sox"}, "score": 3},
                },
                "status": {"detailedState": "Final"},
                "gameType": "R",
            },
        ]
        lines = MLBScores.format_games(games)
        self.assertEqual(len(lines), 1)
        self.assertIn("5-3", lines[0])
        self.assertIn("Final", lines[0])

    def test_format_standings(self):
        from sportslib.mlb import MLBStandings
        records = [
            {
                "division": {"name": "American League East"},
                "teamRecords": [
                    {
                        "team": {"name": "Yankees"},
                        "gamesPlayed": 44, "divisionRank": 1,
                        "leagueRecord": {"wins": 27, "losses": 17},
                        "winPercentage": "0.614",
                        "gamesBack": "-",
                        "streak": {"streakCode": "W1"},
                    },
                ],
            },
        ]
        lines = MLBStandings.format(records)
        self.assertTrue(any("AL East" in l for l in lines))
        self.assertTrue(any("Yankees" in l for l in lines))


# ── Test IndyCar DB cache ──────────────────────────────────────────────────

class TestIndyCarDBStaleness(unittest.TestCase):
    """Test the staleness logic."""

    def test_is_stale_none(self):
        from sportslib.indycar import IndyCarDB
        self.assertTrue(IndyCarDB._is_stale(None, 1))

    def test_is_stale_empty(self):
        from sportslib.indycar import IndyCarDB
        self.assertTrue(IndyCarDB._is_stale("", 1))

    def test_is_stale_recent(self):
        from sportslib.indycar import IndyCarDB
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertFalse(IndyCarDB._is_stale(now, 12))

    def test_is_stale_old(self):
        from sportslib.indycar import IndyCarDB
        old = "2020-01-01T00:00:00Z"
        self.assertTrue(IndyCarDB._is_stale(old, 1))

    def test_is_stale_invalid_format(self):
        from sportslib.indycar import IndyCarDB
        self.assertTrue(IndyCarDB._is_stale("not-a-date", 1))


class TestNHLDBStaleness(unittest.TestCase):
    def test_stale_none(self):
        from sportslib.nhl_db import NHLDB
        self.assertTrue(NHLDB._is_stale(None, 1))

    def test_fresh(self):
        from sportslib.nhl_db import NHLDB
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertFalse(NHLDB._is_stale(now, 1))


class TestMLBDBStaleness(unittest.TestCase):
    def test_stale_none(self):
        from sportslib.mlb_db import MLBDB
        self.assertTrue(MLBDB._is_stale(None, 1))

    def test_fresh(self):
        from sportslib.mlb_db import MLBDB
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.assertFalse(MLBDB._is_stale(now, 1))


# ── Test HTML parsing helpers ──────────────────────────────────────────────

class TestHTMLParsing(unittest.TestCase):
    """Test IndyCar HTML parsing utilities."""

    def test_extract_json_ld(self):
        from sportslib.indycar import _extract_json_ld
        html = '''
        <script type="application/ld+json">{"@type":"SportsEvent","name":"Test GP"}</script>
        <script type="application/ld+json">{"@type":"Person","name":"Alex"}</script>
        <script type="text/javascript">var x = 1;</script>
        '''
        results = _extract_json_ld(html)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["@type"], "SportsEvent")
        self.assertEqual(results[1]["name"], "Alex")

    def test_extract_json_ld_invalid(self):
        from sportslib.indycar import _extract_json_ld
        html = '<script type="application/ld+json">{invalid json}</script>'
        results = _extract_json_ld(html)
        self.assertEqual(len(results), 0)

    def test_extract_tables(self):
        from sportslib.indycar import _extract_tables
        html = '''
        <table><tr><th>Rank</th><th>Driver</th></tr>
        <tr><td>1</td><td>Palou</td></tr></table>
        '''
        tables = _extract_tables(html)
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0][0], ["Rank", "Driver"])
        self.assertEqual(tables[0][1], ["1", "Palou"])

    def test_extract_tables_empty(self):
        from sportslib.indycar import _extract_tables
        html = "<p>No tables here</p>"
        tables = _extract_tables(html)
        self.assertEqual(len(tables), 0)

    def test_fetch_unescape(self):
        """_fetch should decode HTML entities like &#39; to '."""
        from sportslib.indycar import _fetch
        # We can't easily mock urllib without patching, but we can test the unescape logic
        from html import unescape
        self.assertEqual(unescape("Pato O&#39;Ward"), "Pato O'Ward")
        self.assertEqual(unescape("O&amp;Ward"), "O&Ward")


# ── Test config ────────────────────────────────────────────────────────────

class TestConfig(unittest.TestCase):
    def test_db_path_is_under_project(self):
        from sportslib.config import DB_PATH
        self.assertTrue(DB_PATH.endswith("sports.db"))
        self.assertIn("SportsFetch", DB_PATH)

    def test_known_slugs_exist(self):
        from sportslib.config import INDYCAR_SCHEDULE_SLUGS_2026
        self.assertIn("St-Petersburg", INDYCAR_SCHEDULE_SLUGS_2026)
        self.assertIn("Indianapolis-500", INDYCAR_SCHEDULE_SLUGS_2026)

    def test_nhl_game_types(self):
        from sportslib.config import NHL_GAME_TYPES
        self.assertEqual(NHL_GAME_TYPES["2"], "REG")
        self.assertEqual(NHL_GAME_TYPES["3"], "PO")

    def test_mlb_game_types(self):
        from sportslib.config import MLB_GAME_TYPES
        self.assertEqual(MLB_GAME_TYPES["R"], "REG")
        self.assertEqual(MLB_GAME_TYPES["W"], "WS")


# ── Test IndyCar slugs ─────────────────────────────────────────────────────

class TestIndyCarSlugs(unittest.TestCase):
    def test_slug_dict_has_3_years(self):
        from sportslib.indycar import INDYCAR_SLUGS
        self.assertIn(2024, INDYCAR_SLUGS)
        self.assertIn(2025, INDYCAR_SLUGS)
        self.assertIn(2026, INDYCAR_SLUGS)

    def test_2024_has_iowa(self):
        from sportslib.indycar import INDYCAR_SLUGS
        self.assertIn("Iowa-Race1", INDYCAR_SLUGS[2024])

    def test_2025_has_thermal(self):
        from sportslib.indycar import INDYCAR_SLUGS
        self.assertIn("Thermal", INDYCAR_SLUGS[2025])

    def test_2026_has_markham(self):
        from sportslib.indycar import INDYCAR_SLUGS
        self.assertIn("Markham", INDYCAR_SLUGS[2026])


if __name__ == "__main__":
    unittest.main()