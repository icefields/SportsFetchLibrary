"""NHL API client — api-web.nhle.com"""

import json
import urllib.request
import urllib.error
from datetime import datetime, timedelta

from .config import NHL_BASE, REQUEST_TIMEOUT, USER_AGENT, NHL_GAME_TYPES, NHL_GAME_STATES, NHL_DIVISION_ORDER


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


def _game_state_label(state):
    return NHL_GAME_STATES.get(state, state)


def _game_type_label(gt):
    return NHL_GAME_TYPES.get(str(gt), f"T{gt}")


class NHLScores:
    """Fetch and format NHL game scores."""

    @staticmethod
    def fetch(date_str):
        """Return raw game list for a date."""
        data = _fetch(f"{NHL_BASE}/schedule/{date_str}")
        for week in data.get("gameWeek", []):
            if week.get("date") == date_str:
                return week.get("games", [])
        return []

    @staticmethod
    def format_games(games):
        """Format games into readable lines."""
        lines = []
        for g in games:
            away = g["awayTeam"]["commonName"]["default"]
            home = g["homeTeam"]["commonName"]["default"]
            a_score = g["awayTeam"].get("score")
            h_score = g["homeTeam"].get("score")
            state = g.get("gameState", "???")
            gt = g.get("gameType", "?")
            score = _fmt_score(a_score, h_score)
            label = _game_state_label(state)
            gtype = _game_type_label(gt)
            lines.append(f"  [{gtype}] {away} {score} {home}  ({label})")
        return lines

    @staticmethod
    def for_date(date_str):
        """Get formatted scores for a single date."""
        games = NHLScores.fetch(date_str)
        if not games:
            return [f"  No NHL games on {date_str}"]
        return NHLScores.format_games(games)

    @staticmethod
    def recent(days=1, end_date=None):
        """Get formatted scores for the last N days (skipping today if no final scores)."""
        end = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
        lines = []
        for i in range(days, 0, -1):
            d = end - timedelta(days=i)
            date_str = d.strftime("%Y-%m-%d")
            day_lines = NHLScores.for_date(date_str)
            if len(day_lines) == 1 and day_lines[0].startswith("  No NHL"):
                continue  # skip days with no games
            has_final = any("(Final)" in l for l in day_lines)
            header = date_str
            if not has_final:
                header += "  (no completed games)"
            lines.append(f"  🏒 {header}")
            lines.extend(day_lines)
            lines.append("")
        return lines


class NHLStandings:
    """Fetch and format NHL standings."""

    @staticmethod
    def fetch(date_str):
        """Return raw standings for a date.

        Uses /standings/now during playoffs when date-specific
        endpoints return empty data.
        """
        data = _fetch(f"{NHL_BASE}/standings/{date_str}")
        teams = data.get("standings", [])
        if not teams:
            # During playoffs, date-specific standings may be empty
            data = _fetch(f"{NHL_BASE}/standings/now")
            teams = data.get("standings", [])
        return teams

    @staticmethod
    def format(teams):
        """Format standings into division-grouped output."""
        if not teams:
            return ["  No standings data available"]

        divisions = {}
        for t in teams:
            div = t.get("divisionName", "Unknown")
            divisions.setdefault(div, []).append(t)

        lines = []
        for div_name in NHL_DIVISION_ORDER:
            div_teams = divisions.get(div_name, [])
            if not div_teams:
                continue
            div_teams.sort(key=lambda x: x.get("conferenceSequence", 99))
            lines.append(f"\n  {div_name}")
            lines.append(f"  {'#':>2}  {'Team':<20} {'GP':>3} {'W':>3} {'L':>3} {'OT':>3} {'Pts':>4} {'GF':>4} {'GA':>4} {'Diff':>5}")
            lines.append(f"  {'─' * 60}")
            for t in div_teams:
                abbrev = t.get("teamAbbrev", {}).get("default", "???")
                gp = t.get("gamesPlayed", 0)
                w = t.get("wins", 0)
                l = t.get("losses", 0)
                ot = t.get("otLosses", 0)
                pts = t.get("points", 0)
                gf = t.get("goalFor", 0)
                ga = t.get("goalAgainst", 0)
                diff = t.get("goalDifferential", 0)
                rank = t.get("conferenceSequence", "?")
                lines.append(f"  {rank:>2}  {abbrev:<20} {gp:>3} {w:>3} {l:>3} {ot:>3} {pts:>4} {gf:>4} {ga:>4} {diff:>+5}")
        return lines

    @staticmethod
    def for_date(date_str):
        teams = NHLStandings.fetch(date_str)
        return NHLStandings.format(teams)


class NHLPlayoffs:
    """Fetch and format NHL playoff matchups."""

    @staticmethod
    def fetch(date_str=None):
        """Return playoff series from schedule data."""
        if date_str is None:
            date_str = datetime.now().strftime("%Y-%m-%d")
        data = _fetch(f"{NHL_BASE}/schedule/{date_str}")
        series = {}
        for week in data.get("gameWeek", []):
            for g in week.get("games", []):
                if g.get("gameType") != 3:
                    continue
                away = g["awayTeam"]["commonName"]["default"]
                home = g["homeTeam"]["commonName"]["default"]
                a_abbrev = g["awayTeam"].get("abbrev", "???")
                h_abbrev = g["homeTeam"].get("abbrev", "???")
                key = tuple(sorted([a_abbrev, h_abbrev]))
                label = f"{away} vs {home}"
                if key not in series:
                    series[key] = {"label": label, "games": []}
                game_date = week.get("date", "?")
                a_score = g["awayTeam"].get("score")
                h_score = g["homeTeam"].get("score")
                state = g.get("gameState", "???")
                game_num = g.get("gameNumber", "?")
                series[key]["games"].append({
                    "date": game_date, "number": game_num,
                    "away": away, "home": home,
                    "a_score": a_score, "h_score": h_score, "state": state,
                })
        return series

    @staticmethod
    def format(series):
        """Format playoff series into readable output."""
        if not series:
            return ["  No playoff games found in current schedule window"]
        lines = []
        for key, s in sorted(series.items(), key=lambda x: x[1]["label"]):
            lines.append(f"\n  🏒 {s['label']}")
            for g in sorted(s["games"], key=lambda x: x["date"]):
                score = _fmt_score(g["a_score"], g["h_score"])
                state_label = _game_state_label(g["state"])
                lines.append(f"    G{g['number']}  {g['date']}  {g['away']} {score} {g['home']}  ({state_label})")
        return lines

    @staticmethod
    def current():
        series = NHLPlayoffs.fetch()
        return NHLPlayoffs.format(series)