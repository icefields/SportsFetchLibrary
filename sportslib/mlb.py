"""MLB API client — statsapi.mlb.com"""

import json
import urllib.request
import urllib.error
from datetime import datetime, timedelta

from .config import MLB_BASE, MLB_LEAGUE_IDS, MLB_GAME_TYPES, MLB_DIVISION_ORDER, REQUEST_TIMEOUT, USER_AGENT


def _fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} for {url}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Connection error: {e.reason}") from e


def _fmt_score(a, h):
    a_s = str(a) if a is not None else "-"
    h_s = str(h) if h is not None else "-"
    return f"{a_s}-{h_s}"


def _game_type_label(gt):
    return MLB_GAME_TYPES.get(gt, f"T{gt}")


class MLBScores:
    """Fetch and format MLB game scores."""

    @staticmethod
    def fetch(date_str):
        """Return raw game list for a date."""
        data = _fetch(f"{MLB_BASE}/schedule?sportId=1&date={date_str}")
        for date_entry in data.get("dates", []):
            return date_entry.get("games", [])
        return []

    @staticmethod
    def format_games(games):
        """Format games into readable lines."""
        lines = []
        for g in games:
            away = g["teams"]["away"]["team"]["name"]
            home = g["teams"]["home"]["team"]["name"]
            a_score = g["teams"]["away"].get("score")
            h_score = g["teams"]["home"].get("score")
            state = g.get("status", {}).get("detailedState", "???")
            gt = g.get("gameType", "?")
            score = _fmt_score(a_score, h_score)
            gtype = _game_type_label(gt)
            lines.append(f"  [{gtype}] {away} {score} {home}  ({state})")
        return lines

    @staticmethod
    def for_date(date_str):
        games = MLBScores.fetch(date_str)
        if not games:
            return [f"  No MLB games on {date_str}"]
        return MLBScores.format_games(games)

    @staticmethod
    def recent(days=1, end_date=None):
        """Get formatted scores for the last N days."""
        end = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
        lines = []
        for i in range(days, 0, -1):
            d = end - timedelta(days=i)
            date_str = d.strftime("%Y-%m-%d")
            day_lines = MLBScores.for_date(date_str)
            if len(day_lines) == 1 and day_lines[0].startswith("  No MLB"):
                continue
            has_final = any("Final" in l for l in day_lines)
            header = date_str
            if not has_final:
                header += "  (no completed games)"
            lines.append(f"  ⚾ {header}")
            lines.extend(day_lines)
            lines.append("")
        return lines


class MLBStandings:
    """Fetch and format MLB standings."""

    @staticmethod
    def fetch():
        data = _fetch(f"{MLB_BASE}/standings?leagueId={MLB_LEAGUE_IDS}&hydrate=division")
        return data.get("records", [])

    @staticmethod
    def format(records):
        divisions = {}
        for rec in records:
            div = rec.get("division", {})
            div_name = div.get("name", "Unknown")
            divisions.setdefault(div_name, []).append(rec)

        lines = []
        for div_name in MLB_DIVISION_ORDER:
            recs = divisions.get(div_name, [])
            if not recs:
                continue
            teams = []
            for rec in recs:
                for tr in rec.get("teamRecords", []):
                    teams.append(tr)
            teams.sort(key=lambda x: int(x.get("divisionRank", 99)))

            short_name = div_name.replace("American League", "AL").replace("National League", "NL")
            lines.append(f"\n  {short_name}")
            lines.append(f"  {'#':>2}  {'Team':<20} {'GP':>3} {'W':>3} {'L':>3} {'Pct':>5} {'GB':>5} {'Strk':>5}")
            lines.append(f"  {'─' * 55}")
            for t in teams:
                name = t["team"]["name"]
                gp = t.get("gamesPlayed", 0)
                lr = t.get("leagueRecord", {})
                w = lr.get("wins", 0)
                l = lr.get("losses", 0)
                pct = t.get("winPercentage", None)
                if pct is None:
                    pct_val = w / gp if gp > 0 else 0
                    pct = f"{pct_val:.3f}"
                gb = t.get("gamesBack", "0")
                streak = t.get("streak", {}).get("streakCode", "-")
                rank = t.get("divisionRank", "?")
                lines.append(f"  {rank:>2}  {name:<20} {gp:>3} {w:>3} {l:>3} {pct:>5} {gb:>5} {streak:>5}")
        return lines

    @staticmethod
    def current():
        records = MLBStandings.fetch()
        return MLBStandings.format(records)