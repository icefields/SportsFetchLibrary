"""NHL database cache layer.

Caches NHL game scores and standings in SQLite. Only fetches from the
NHL API when data is missing or stale.
"""

from datetime import datetime, timedelta, timezone

from .nhl import NHLScores, NHLStandings
from .db import get_db


class NHLDB:
    """Database-backed NHL data access."""

    STALE_GAMES_HOURS = 1       # scores go stale fast during game days
    STALE_STANDINGS_HOURS = 6   # standings change slowly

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
                "SELECT MAX(fetched_at) as fetched_at FROM nhl_games WHERE game_date = ?",
                (date_str,),
            ).fetchone()
            if row and row["fetched_at"] and not NHLDB._is_stale(row["fetched_at"], NHLDB.STALE_GAMES_HOURS):
                rows = db.execute(
                    "SELECT * FROM nhl_games WHERE game_date = ? ORDER BY id", (date_str,)
                ).fetchall()
                if rows:
                    db.close()
                    return [dict(r) for r in rows]

        games = NHLScores.fetch(date_str)
        now = NHLDB._now()

        for g in games:
            game_id = str(g.get("id", ""))
            away = g.get("awayTeam", {}).get("commonName", {}).get("default", "?")
            home = g.get("homeTeam", {}).get("commonName", {}).get("default", "?")
            a_score = g.get("awayTeam", {}).get("score")
            h_score = g.get("homeTeam", {}).get("score")
            state = g.get("gameState", "")
            gt = str(g.get("gameType", ""))

            db.execute(
                """INSERT OR REPLACE INTO nhl_games
                   (game_date, game_id, game_type, away_team, away_score,
                    home_team, home_score, state, fetched_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (date_str, game_id, gt, away, a_score, home, h_score, state, now),
            )

        db.commit()

        rows = db.execute(
            "SELECT * FROM nhl_games WHERE game_date = ? ORDER BY id", (date_str,)
        ).fetchall()
        db.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_games(date_str):
        """Get games from database, fetching if missing or stale."""
        return NHLDB.refresh_games(date_str, force=False)

    @staticmethod
    def refresh_recent(days, end_date=None, force=False):
        """Fetch recent games (last N days) and cache all."""
        end = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
        all_games = {}
        for i in range(days, 0, -1):
            d = end - timedelta(days=i)
            date_str = d.strftime("%Y-%m-%d")
            day_games = NHLDB.refresh_games(date_str, force=force)
            if day_games:
                all_games[date_str] = day_games
        return all_games

    # ── Standings ─────────────────────────────────────────────────────

    @staticmethod
    def refresh_standings(date_str, force=False):
        """Fetch standings for a date from remote and upsert into database."""
        db = get_db()

        if not force:
            row = db.execute(
                "SELECT MAX(fetched_at) as fetched_at FROM nhl_standings WHERE date = ?",
                (date_str,),
            ).fetchone()
            if row and row["fetched_at"] and not NHLDB._is_stale(row["fetched_at"], NHLDB.STALE_STANDINGS_HOURS):
                rows = db.execute(
                    "SELECT * FROM nhl_standings WHERE date = ? ORDER BY division, rank",
                    (date_str,),
                ).fetchall()
                if rows:
                    db.close()
                    return [dict(r) for r in rows]

        teams = NHLStandings.fetch(date_str)
        now = NHLDB._now()

        for t in teams:
            team_name = t.get("teamAbbrev", {}).get("default", t.get("teamName", {}).get("default", "?"))
            db.execute(
                """INSERT OR REPLACE INTO nhl_standings
                   (date, conference, division, rank, team, gp, wins, losses,
                    ot, points, gf, ga, diff, fetched_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    date_str,
                    t.get("conference", {}).get("name", ""),
                    t.get("divisionName", ""),
                    t.get("conferenceSequence", 0),
                    team_name,
                    t.get("gamesPlayed", 0),
                    t.get("wins", 0),
                    t.get("losses", 0),
                    t.get("otLosses", 0),
                    t.get("points", 0),
                    t.get("goalFor", 0),
                    t.get("goalAgainst", 0),
                    t.get("goalDifferential", 0),
                    now,
                ),
            )

        db.commit()

        rows = db.execute(
            "SELECT * FROM nhl_standings WHERE date = ? ORDER BY division, rank",
            (date_str,),
        ).fetchall()
        db.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_standings(date_str):
        """Get standings from database, fetching if missing or stale."""
        return NHLDB.refresh_standings(date_str, force=False)