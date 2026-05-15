"""MLB database cache layer.

Caches MLB game scores and standings in SQLite. Only fetches from the
MLB API when data is missing or stale.
"""

from datetime import datetime, timedelta, timezone

from .mlb import MLBScores, MLBStandings
from .db import get_db


class MLBDB:
    """Database-backed MLB data access."""

    STALE_GAMES_HOURS = 1
    STALE_STANDINGS_HOURS = 6

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    @staticmethod
    def _is_stale(fetched_at, hours):
        if not fetched_at:
            return True
        try:
            fetched = datetime.strptime(fetched_at, "%Y-%m-%dT%H:%M:%SZ")
            age = (datetime.now(timezone.utc) - fetched.replace(tzinfo=timezone.utc)).total_seconds() / 3600
            return age > hours
        except (ValueError, TypeError):
            return True

    # ── Games ──────────────────────────────────────────────────────────

    @staticmethod
    def refresh_games(date_str, force=False):
        """Fetch games for a date from remote and upsert into database."""
        db = get_db()

        if not force:
            row = db.execute(
                "SELECT MAX(fetched_at) as fetched_at FROM mlb_games WHERE game_date = ?",
                (date_str,),
            ).fetchone()
            if row and row["fetched_at"] and not MLBDB._is_stale(row["fetched_at"], MLBDB.STALE_GAMES_HOURS):
                rows = db.execute(
                    "SELECT * FROM mlb_games WHERE game_date = ? ORDER BY id", (date_str,)
                ).fetchall()
                if rows:
                    db.close()
                    return [dict(r) for r in rows]

        games = MLBScores.fetch(date_str)
        now = MLBDB._now()

        for g in games:
            game_id = str(g.get("gamePk", g.get("id", "")))
            away = g.get("teams", {}).get("away", {}).get("team", {}).get("name", "?")
            home = g.get("teams", {}).get("home", {}).get("team", {}).get("name", "?")
            a_score = g.get("teams", {}).get("away", {}).get("score")
            h_score = g.get("teams", {}).get("home", {}).get("score")
            state = g.get("status", {}).get("detailedState", "")
            gt = g.get("gameType", "")

            db.execute(
                """INSERT OR REPLACE INTO mlb_games
                   (game_date, game_id, game_type, away_team, away_score,
                    home_team, home_score, state, fetched_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (date_str, game_id, gt, away, a_score, home, h_score, state, now),
            )

        db.commit()

        rows = db.execute(
            "SELECT * FROM mlb_games WHERE game_date = ? ORDER BY id", (date_str,)
        ).fetchall()
        db.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_games(date_str):
        """Get games from database, fetching if missing or stale."""
        return MLBDB.refresh_games(date_str, force=False)

    @staticmethod
    def refresh_recent(days, end_date=None, force=False):
        """Fetch recent games (last N days) and cache all."""
        end = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
        all_games = {}
        for i in range(days, 0, -1):
            d = end - timedelta(days=i)
            date_str = d.strftime("%Y-%m-%d")
            day_games = MLBDB.refresh_games(date_str, force=force)
            if day_games:
                all_games[date_str] = day_games
        return all_games

    # ── Standings ─────────────────────────────────────────────────────

    @staticmethod
    def refresh_standings(force=False):
        """Fetch current standings from remote and upsert into database."""
        db = get_db()

        today = datetime.now().strftime("%Y-%m-%d")

        if not force:
            row = db.execute(
                "SELECT MAX(fetched_at) as fetched_at FROM mlb_standings WHERE date = ?",
                (today,),
            ).fetchone()
            if row and row["fetched_at"] and not MLBDB._is_stale(row["fetched_at"], MLBDB.STALE_STANDINGS_HOURS):
                rows = db.execute(
                    "SELECT * FROM mlb_standings WHERE date = ? ORDER BY division, rank",
                    (today,),
                ).fetchall()
                if rows:
                    db.close()
                    return [dict(r) for r in rows]

        records = MLBStandings.fetch()
        now = MLBDB._now()

        for rec in records:
            div = rec.get("division", {}).get("name", "Unknown")
            for tr in rec.get("teamRecords", []):
                team_name = tr.get("team", {}).get("name", "?")
                gp = tr.get("gamesPlayed", 0)
                lr = tr.get("leagueRecord", {})
                w = lr.get("wins", 0)
                l = lr.get("losses", 0)
                pct = tr.get("winPercentage", "")
                gb = tr.get("gamesBack", "-")
                streak = tr.get("streak", {}).get("streakCode", "-")
                rank = tr.get("divisionRank", 0)

                db.execute(
                    """INSERT OR REPLACE INTO mlb_standings
                       (date, division, rank, team, gp, wins, losses, pct, gb, streak, fetched_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (today, div, rank, team_name, gp, w, l, str(pct), str(gb), streak, now),
                )

        db.commit()

        rows = db.execute(
            "SELECT * FROM mlb_standings WHERE date = ? ORDER BY division, rank",
            (today,),
        ).fetchall()
        db.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_standings():
        """Get standings from database, fetching if missing or stale."""
        return MLBDB.refresh_standings(force=False)