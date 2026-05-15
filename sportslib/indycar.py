"""IndyCar API client for SportsFetch.

Fetches schedule, race results, and driver standings from indycar.com.
Data is scraped from HTML pages (no public JSON API exists) and cached
in a local SQLite database. Subsequent calls read from the database
and only re-fetch when data is missing or stale.

No API key required. No external dependencies.
"""

import json
import re
import urllib.request
from datetime import datetime, timezone
from html import unescape

from .config import INDYCAR_BASE, INDYCAR_EMOJI, INDYCAR_SCHEDULE_SLUGS_2026, REQUEST_TIMEOUT, USER_AGENT
from .db import get_db


def _fetch(url):
    """Fetch a URL and return the response body as text."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
        return unescape(resp.read().decode("utf-8", errors="replace"))


def _extract_json_ld(html):
    """Extract all JSON-LD structured data from HTML."""
    pattern = r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>'
    blocks = re.findall(pattern, html, re.DOTALL)
    results = []
    for block in blocks:
        try:
            data = json.loads(block)
            results.append(data)
        except json.JSONDecodeError:
            pass
    return results


def _extract_tables(html):
    """Extract all HTML tables from page, returning list of list-of-lists."""
    tables = re.findall(r"<table[^>]*>(.*?)</table>", html, re.DOTALL)
    result = []
    for table in tables:
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.DOTALL)
        table_data = []
        for row in rows:
            cells = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.DOTALL)
            table_data.append([re.sub(r"<[^>]+>", "", c).strip() for c in cells])
        result.append(table_data)
    return result


# ── Known slugs by year ────────────────────────────────────────────────────
# These are URL path components for each race on indycar.com.
# The current year is discovered from the schedule page; past years use known slugs.

INDYCAR_SLUGS = {
    2024: [
        "St-Petersburg", "Long-Beach", "Barber", "Indianapolis",
        "Indianapolis-500", "Detroit", "Road-America", "Laguna-Seca",
        "Mid-Ohio", "Iowa-Race1", "Iowa-Race2", "Toronto",
        "WWTR", "Portland", "Milwaukee-Race1", "Milwaukee-Race2", "Nashville",
    ],
    2025: [
        "St-Petersburg", "Thermal", "Long-Beach", "Barber",
        "Indianapolis", "Indianapolis-500", "Detroit", "WWTR",
        "Road-America", "Mid-Ohio", "Iowa-Race1", "Iowa-Race2",
        "Toronto", "Laguna-Seca", "Portland", "Nashville",
    ],
    2026: INDYCAR_SCHEDULE_SLUGS_2026,
}


# ── Schedule ──────────────────────────────────────────────────────────────

class IndyCarSchedule:
    """Fetch and format the IndyCar race schedule."""

    @staticmethod
    def fetch(year=2026):
        """Fetch schedule for a given year.

        Returns a list of dicts with keys:
            name, slug, start_date, end_date, location, track, winner, url
        """
        # Determine slugs: try the schedule page first, fall back to known slugs
        schedule_html = None
        slugs = None

        try:
            schedule_html = _fetch(f"{INDYCAR_BASE}/Schedule/{year}")
            # Check if we got a real schedule page or a 404 redirect
            is_404 = "page-not-found" in schedule_html[:5000].lower() or "404" in schedule_html[:2000]
            if not is_404:
                discovered = list(dict.fromkeys(re.findall(r'href="/Schedule/\d{4}/([^"]+)"', schedule_html)))
                if discovered and len(discovered) >= 5:  # A real schedule has many races
                    slugs = discovered
        except Exception:
            pass

        if not slugs:
            slugs = INDYCAR_SLUGS.get(year)
            if not slugs:
                raise RuntimeError(
                    f"No schedule data found for {year}. "
                    f"Available years: {', '.join(str(y) for y in sorted(INDYCAR_SLUGS.keys()))}"
                )

        # Extract race names and winners from the schedule page (if available)
        race_names = {}
        race_winners = {}  # slug -> {year, driver}

        if schedule_html:
            for match in re.finditer(
                r'alt="Logo for the (?:\d{4} )?([^"]+)"[^>]*>.*?href="/Schedule/\d{4}/([^"]+)"',
                schedule_html, re.DOTALL
            ):
                race_names[match.group(2)] = match.group(1)

            for match in re.finditer(
                r'href="/Schedule/\d{4}/([^"]+)"[^>]*>.*?alt="Logo for the (?:\d{4} )?([^"]+)"',
                schedule_html, re.DOTALL
            ):
                if match.group(1) not in race_names:
                    race_names[match.group(1)] = match.group(2)

            # Extract winners from the schedule page
            for slug in slugs:
                idx = schedule_html.find(f"Schedule/{year}/{slug}")
                if idx == -1:
                    continue
                window = schedule_html[idx:idx + 3000]
                winner_match = re.search(
                    r"(\d{4})\s+Winner\s*(?:<[^>]*>)*\s*([A-Z][a-zA-Z' ]+?)(?:\s*</div|\s*<img|\s*\|)",
                    window,
                )
                if winner_match:
                    race_winners[slug] = {
                        "year": winner_match.group(1),
                        "driver": winner_match.group(2).strip(),
                    }
                else:
                    winner_img = re.search(r'alt="([^"]*?)wins the (\d{4})', window)
                    if winner_img:
                        race_winners[slug] = {
                            "year": winner_img.group(2),
                            "driver": winner_img.group(1).strip(),
                        }

        # Fetch JSON-LD from each race page for structured data
        races = []
        for slug in slugs:
            try:
                race_html = _fetch(f"{INDYCAR_BASE}/Schedule/{year}/{slug}")
                json_lds = _extract_json_ld(race_html)

                event = None
                for ld in json_lds:
                    if isinstance(ld, dict) and ld.get("@type") == "SportsEvent":
                        event = ld
                        break

                race = {
                    "name": "",
                    "slug": slug,
                    "start_date": "",
                    "end_date": "",
                    "location": "",
                    "track": "",
                    "winner": race_winners.get(slug, {}),
                    "url": f"{INDYCAR_BASE}/Schedule/{year}/{slug}",
                }

                if event:
                    race["name"] = event.get("name", "")
                    race["start_date"] = event.get("startDate", "")
                    race["end_date"] = event.get("endDate", "")
                    loc = event.get("location", "")
                    if isinstance(loc, dict):
                        loc = loc.get("name", str(loc))
                    race["location"] = loc
                    img = event.get("image", {})
                    if isinstance(img, dict):
                        race["track"] = img.get("caption", "")
                else:
                    # Fallback: use name from schedule page
                    race["name"] = race_names.get(slug, slug.replace("-", " ").title())

                races.append(race)
            except Exception:
                # If we can't fetch a specific race page, still include it with slug info
                race = {
                    "name": race_names.get(slug, slug.replace("-", " ").title()),
                    "slug": slug,
                    "start_date": "",
                    "end_date": "",
                    "location": "",
                    "track": "",
                    "winner": {},
                    "url": f"{INDYCAR_BASE}/Schedule/{year}/{slug}",
                }
                races.append(race)

        # Sort by start_date
        races.sort(key=lambda r: r["start_date"] or "9999")
        return races

    @staticmethod
    def format(races):
        """Format schedule data into readable strings.

        Accepts list of dicts from either fetch() (winner is a nested dict)
        or the database (winner_driver/winner_year are flat keys).
        """
        lines = []
        emoji = INDYCAR_EMOJI
        for race in races:
            name = race.get("name") or race.get("slug", "").replace("-", " ")
            start = race.get("start_date", "")
            location = race.get("location", "")
            track = race.get("track", "")

            # Winner: support both nested dict (from fetch) and flat keys (from DB)
            winner_str = ""
            winner = race.get("winner")
            if isinstance(winner, dict) and winner.get("driver"):
                winner_str = f" → {winner['driver']}"
            elif race.get("winner_driver"):
                winner_str = f" → {race['winner_driver']}"

            # Format date nicely
            if start:
                try:
                    dt = datetime.strptime(start, "%Y-%m-%d")
                    date_str = dt.strftime("%b %d")
                except ValueError:
                    date_str = start
            else:
                date_str = "TBD"

            # Build location string
            loc_parts = [p for p in [track, location] if p]
            loc_str = f" ({', '.join(loc_parts)})" if loc_parts else ""

            lines.append(f"  {emoji} {date_str:>6}  {name}{loc_str}{winner_str}")

        return lines

    @staticmethod
    def current(year=2026):
        """Convenience: fetch + format schedule."""
        races = IndyCarSchedule.fetch(year)
        return IndyCarSchedule.format(races)


# ── Standings ─────────────────────────────────────────────────────────────

class IndyCarStandings:
    """Fetch and format IndyCar driver standings."""

    @staticmethod
    def fetch(standings_type="driver", year=2026):
        """Fetch standings from the HTML table on indycar.com.

        standings_type: "driver" (default), "entrants", "rookie",
                        "EngineManufacturer", "FirestonePitStopPerformanceAward"
        year: season year (default 2026)

        Returns list of dicts with standings data.
        """
        if standings_type in ("EngineManufacturer", "FirestonePitStopPerformanceAward"):
            url = f"{INDYCAR_BASE}/Standings?standings={standings_type}&year={year}"
        else:
            url = f"{INDYCAR_BASE}/Standings?type={standings_type}&year={year}"

        html = _fetch(url)
        tables = _extract_tables(html)

        if not tables:
            raise RuntimeError(f"No standings data found for type={standings_type}")

        # Use the first table (driver standings)
        table = tables[0]
        if len(table) < 2:
            raise RuntimeError(f"Standings table is empty for type={standings_type}")

        # Parse header
        headers = table[0]
        rows = table[1:]

        # Convert rows to list of dicts
        results = []
        for row in rows:
            if not row or not any(row):
                continue
            entry = {}
            for i, val in enumerate(row):
                if i < len(headers):
                    key = headers[i].lower().replace(" ", "_").replace(".", "")
                    entry[key] = val
            results.append(entry)

        return results, headers

    @staticmethod
    def format(data_headers):
        """Format standings into aligned table strings.

        data_headers: tuple of (results, headers) from fetch()
        """
        results, headers = data_headers
        if not results:
            return [f"  {INDYCAR_EMOJI} No standings data available"]

        lines = []

        # Determine column widths
        col_widths = {}
        for h in headers:
            h_key = h.lower().replace(" ", "_").replace(".", "")
            col_widths[h] = max(
                len(h),
                max((len(str(r.get(h_key, ""))) for r in results), default=0)
            )

        # Truncate long headers
        header_short = {
            "Rank": "Pos",
            "Driver": "Driver",
            "Points": "Pts",
            "Behind": "Behind",
            "Starts": "Starts",
            "Wins": "Wins",
            "Poles": "Poles",
            "Top 5": "T5",
            "Top 10": "T10",
            "Laps Led": "Led",
            "Team": "Team",
            "Engine": "Engine",
            "No.": "Car",
            "Manufacturer": "Mfr",
        }

        # Format header
        header_parts = []
        for h in headers:
            short = header_short.get(h, h)
            w = max(col_widths[h], len(short))
            header_parts.append(short.rjust(w))

        # Separator
        sep_parts = []
        for h in headers:
            short = header_short.get(h, h)
            w = max(col_widths[h], len(short))
            sep_parts.append("─" * w)

        lines.append("  " + "  ".join(header_parts))
        lines.append("  " + "─".join(sep_parts))

        # Format rows
        for r in results:
            row_parts = []
            for h in headers:
                h_key = h.lower().replace(" ", "_").replace(".", "")
                short = header_short.get(h, h)
                w = max(col_widths[h], len(short))
                val = str(r.get(h_key, ""))
                # Right-align numbers, left-align names
                if h in ("Driver", "Team", "Engine", "Manufacturer"):
                    row_parts.append(val.ljust(w))
                else:
                    row_parts.append(val.rjust(w))
            lines.append("  " + "  ".join(row_parts))

        return lines

    @staticmethod
    def current(standings_type="driver", year=2026):
        """Convenience: fetch + format standings."""
        data = IndyCarStandings.fetch(standings_type, year=year)
        return IndyCarStandings.format(data)


# ── Results ──────────────────────────────────────────────────────────────

class IndyCarResults:
    """Fetch and format IndyCar race results.

    Since indycar.com loads results dynamically via JavaScript (no public API),
    we pull winner/summary info from the schedule page data instead.
    Full lap-by-lap results are not available without browser automation.
    """

    @staticmethod
    def fetch(slug, year=2026):
        """Fetch result summary for a specific race.

        Returns dict with race info including winner, or None if not found.
        """
        schedule = IndyCarSchedule.fetch(year)
        for race in schedule:
            if race["slug"] == slug:
                return race
        return None

    @staticmethod
    def format(race):
        """Format a race result summary into readable strings.

        race: dict from fetch() (winner is nested dict) or DB row (flat keys).
        """
        if not race:
            return [f"  {INDYCAR_EMOJI} Race not found"]

        lines = []
        name = race.get("name") or race.get("slug", "").replace("-", " ")
        lines.append(f"  {INDYCAR_EMOJI} {name}")
        lines.append(f"  {'─' * (len(name) + 4)}")

        if race.get("track"):
            lines.append(f"  Track:      {race['track']}")
        if race.get("location"):
            lines.append(f"  Location:   {race['location']}")

        if race.get("start_date"):
            try:
                dt = datetime.strptime(race["start_date"], "%Y-%m-%d")
                lines.append(f"  Date:       {dt.strftime('%B %d, %Y')}")
            except ValueError:
                lines.append(f"  Date:       {race['start_date']}")

        if race.get("end_date") and race.get("start_date") != race.get("end_date"):
            try:
                dt = datetime.strptime(race["end_date"], "%Y-%m-%d")
                lines.append(f"  End date:   {dt.strftime('%B %d, %Y')}")
            except ValueError:
                lines.append(f"  End date:   {race['end_date']}")

        # Winner: support both nested dict (from fetch) and flat keys (from DB)
        winner = race.get("winner")
        if isinstance(winner, dict) and winner.get("driver"):
            lines.append(f"  Winner:     {winner['driver']} ({winner.get('year', '?')} race)")
        elif race.get("winner_driver"):
            lines.append(f"  Winner:     {race['winner_driver']}" +
                        (f" ({race['winner_year']} race)" if race.get("winner_year") else ""))
        else:
            # Check if race hasn't happened yet
            if race.get("start_date"):
                try:
                    race_date = datetime.strptime(race["start_date"], "%Y-%m-%d")
                    if race_date > datetime.now():
                        lines.append(f"  Status:     Upcoming")
                    else:
                        lines.append(f"  Status:     Results not yet available")
                except ValueError:
                    pass

        lines.append(f"  URL:        {race.get('url', '')}")
        return lines

    @staticmethod
    def for_race(slug, year=2026):
        """Convenience: fetch + format results for a race."""
        race = IndyCarResults.fetch(slug, year)
        return IndyCarResults.format(race)


# ── Database-backed queries ──────────────────────────────────────────────

class IndyCarDB:
    """Database-backed IndyCar data access.

    Reads from SQLite cache first, fetches from remote only when data
    is missing or stale. Use this for repeated queries to avoid hammering
    indycar.com on every call.
    """

    # How long cached data is considered fresh (hours)
    STALE_SCHEDULE_HOURS = 12
    STALE_STANDINGS_HOURS = 6

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    @staticmethod
    def _is_stale(fetched_at, hours):
        """Check if a fetched_at timestamp is older than `hours`."""
        if not fetched_at:
            return True
        try:
            fetched = datetime.strptime(fetched_at, "%Y-%m-%dT%H:%M:%SZ")
            age = (datetime.now(timezone.utc) - fetched.replace(tzinfo=timezone.utc)).total_seconds() / 3600
            return age > hours
        except (ValueError, TypeError):
            return True

    # ── Schedule ──────────────────────────────────────────────────────

    @staticmethod
    def refresh_schedule(year=2026, force=False):
        """Fetch schedule from remote and upsert into database.

        Returns list of race dicts from the database after refresh.
        """
        db = get_db()

        # Check if we have data and it's fresh enough
        if not force:
            row = db.execute(
                "SELECT fetched_at FROM indycar_seasons WHERE year = ?", (year,)
            ).fetchone()
            if row and not IndyCarDB._is_stale(row["fetched_at"], IndyCarDB.STALE_SCHEDULE_HOURS):
                # Data is fresh, just return what we have
                races = db.execute(
                    "SELECT * FROM indycar_races WHERE year = ? ORDER BY start_date", (year,)
                ).fetchall()
                if races:
                    db.close()
                    return [dict(r) for r in races]

        # Fetch from remote
        remote_races = IndyCarSchedule.fetch(year)

        # Upsert into database
        now = IndyCarDB._now()
        db.execute(
            "INSERT OR REPLACE INTO indycar_seasons (year, fetched_at) VALUES (?, ?)",
            (year, now),
        )

        for race in remote_races:
            winner = race.get("winner", {}) or {}
            db.execute(
                """INSERT OR REPLACE INTO indycar_races
                   (year, slug, name, track, location, start_date, end_date,
                    winner_year, winner_driver, url, fetched_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    year,
                    race["slug"],
                    race.get("name", ""),
                    race.get("track", ""),
                    race.get("location", ""),
                    race.get("start_date", ""),
                    race.get("end_date", ""),
                    winner.get("year", ""),
                    winner.get("driver", ""),
                    race.get("url", ""),
                    now,
                ),
            )

        db.commit()

        races = db.execute(
            "SELECT * FROM indycar_races WHERE year = ? ORDER BY start_date", (year,)
        ).fetchall()
        db.close()
        return [dict(r) for r in races]

    @staticmethod
    def get_schedule(year=2026):
        """Get schedule from database, fetching if missing or stale."""
        return IndyCarDB.refresh_schedule(year, force=False)

    @staticmethod
    def get_race(slug, year=2026):
        """Get a single race from database, fetching schedule if needed."""
        db = get_db()

        row = db.execute(
            "SELECT * FROM indycar_races WHERE year = ? AND slug = ?", (year, slug)
        ).fetchone()

        if row and not IndyCarDB._is_stale(row["fetched_at"], IndyCarDB.STALE_SCHEDULE_HOURS):
            db.close()
            return dict(row)

        db.close()
        # Refresh schedule and try again
        IndyCarDB.refresh_schedule(year, force=True if not row else False)
        db = get_db()
        row = db.execute(
            "SELECT * FROM indycar_races WHERE year = ? AND slug = ?", (year, slug)
        ).fetchone()
        db.close()
        return dict(row) if row else None

    # ── Standings ─────────────────────────────────────────────────────

    @staticmethod
    def refresh_standings(year=2026, standings_type="driver", force=False):
        """Fetch standings from remote and upsert into database.

        Returns list of standing dicts from the database after refresh.
        """
        db = get_db()

        if not force:
            # Check freshness (whitelist table names to prevent injection)
            _STANDINGS_TABLES = {
                "driver": "indycar_standings",
                "entrants": "indycar_standings",
                "rookie": "indycar_standings",
                "EngineManufacturer": "indycar_engine_standings",
                "FirestonePitStopPerformanceAward": "indycar_engine_standings",
            }
            table = _STANDINGS_TABLES.get(standings_type, "indycar_standings")
            row = db.execute(
                f"SELECT MAX(fetched_at) as fetched_at FROM {table} WHERE year = ?", (year,)
            ).fetchone()
            if row and row["fetched_at"] and not IndyCarDB._is_stale(row["fetched_at"], IndyCarDB.STALE_STANDINGS_HOURS):
                rows = db.execute(
                    f"SELECT * FROM {table} WHERE year = ? ORDER BY rank", (year,)
                ).fetchall()
                if rows:
                    db.close()
                    return [dict(r) for r in rows]

        # Fetch from remote
        results, headers = IndyCarStandings.fetch(standings_type, year=year)
        now = IndyCarDB._now()

        if standings_type in ("driver", "entrants", "rookie"):
            # Clear old data for this year/type
            db.execute("DELETE FROM indycar_standings WHERE year = ?", (year,))
            for r in results:
                db.execute(
                    """INSERT INTO indycar_standings
                       (year, rank, car_number, driver, team, engine, points, behind,
                        starts, wins, poles, top_5, top_10, laps_led, fetched_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        year,
                        int(r.get("rank", 0) or 0),
                        r.get("no", ""),
                        r.get("driver", ""),
                        r.get("team", ""),
                        r.get("engine", ""),
                        int(r.get("points", 0) or 0),
                        r.get("behind", ""),
                        int(r.get("starts", 0) or 0),
                        int(r.get("wins", 0) or 0),
                        int(r.get("poles", 0) or 0),
                        int(r.get("top_5", 0) or 0),
                        int(r.get("top_10", 0) or 0),
                        int(r.get("laps_led", 0) or 0),
                        now,
                    ),
                )
        elif standings_type == "EngineManufacturer":
            db.execute("DELETE FROM indycar_engine_standings WHERE year = ?", (year,))
            for r in results:
                db.execute(
                    """INSERT INTO indycar_engine_standings
                       (year, rank, manufacturer, wins, poles, points, fetched_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        year,
                        int(r.get("rank", 0) or 0),
                        r.get("manufacturer", ""),
                        int(r.get("wins", 0) or 0),
                        int(r.get("poles", 0) or 0),
                        int(r.get("points", 0) or 0),
                        now,
                    ),
                )

        db.commit()

        # Read back from database
        if standings_type in ("driver", "entrants", "rookie"):
            rows = db.execute(
                "SELECT * FROM indycar_standings WHERE year = ? ORDER BY rank", (year,)
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM indycar_engine_standings WHERE year = ? ORDER BY rank", (year,)
            ).fetchall()

        db.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_standings(year=2026, standings_type="driver"):
        """Get standings from database, fetching if missing or stale."""
        return IndyCarDB.refresh_standings(year, standings_type, force=False)

    # ── Drivers ────────────────────────────────────────────────────────

    @staticmethod
    def refresh_drivers(force=False):
        """Fetch driver list and bio info from indycar.com, upsert into database.

        Returns list of driver dicts from the database after refresh.
        """
        db = get_db()

        if not force:
            row = db.execute(
                "SELECT COUNT(*) as cnt, MAX(fetched_at) as fetched_at FROM indycar_drivers"
            ).fetchone()
            if row and row["cnt"] > 0 and not IndyCarDB._is_stale(row["fetched_at"], 24):
                rows = db.execute("SELECT * FROM indycar_drivers ORDER BY name").fetchall()
                db.close()
                return [dict(r) for r in rows]

        # Get driver slugs from the Drivers listing page
        html = _fetch(f"{INDYCAR_BASE}/Drivers")
        slugs = list(dict.fromkeys(re.findall(r'href="/Drivers/([^"]+)"', html)))

        now = IndyCarDB._now()

        for slug in slugs:
            try:
                driver_html = _fetch(f"{INDYCAR_BASE}/Drivers/{slug}")
                json_lds = _extract_json_ld(driver_html)

                name = slug.replace("-", " ")
                given_name = ""
                family_name = ""
                country = ""
                hometown = ""

                for ld in json_lds:
                    if isinstance(ld, dict) and ld.get("@type") == "Person":
                        name = ld.get("name", name)
                        given_name = ld.get("givenName", "")
                        family_name = ld.get("familyName", "")
                        birth_place = ld.get("birthPlace", "")
                        if isinstance(birth_place, dict):
                            hometown = birth_place.get("name", "")
                        elif isinstance(birth_place, str):
                            hometown = birth_place.strip()
                        # Extract country from hometown (last part after comma)
                        if hometown:
                            parts = [p.strip() for p in hometown.split(",")]
                            country = parts[-1] if len(parts) > 1 else hometown
                        break

                db.execute(
                    """INSERT OR REPLACE INTO indycar_drivers
                       (slug, name, given_name, family_name, car_number, team,
                        engine, country, hometown, url, fetched_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        slug,
                        name,
                        given_name,
                        family_name,
                        "",  # car_number — not available from profile
                        "",  # team — not in JSON-LD
                        "",  # engine — not in JSON-LD
                        country,
                        hometown,
                        f"{INDYCAR_BASE}/Drivers/{slug}",
                        now,
                    ),
                )
            except Exception:
                # Skip drivers we can't fetch
                pass

        db.commit()
        rows = db.execute("SELECT * FROM indycar_drivers ORDER BY name").fetchall()
        db.close()
        return [dict(r) for r in rows]

    @staticmethod
    def get_drivers(force=False):
        """Get driver list from database, fetching if missing or stale."""
        if force:
            return IndyCarDB.refresh_drivers(force=True)
        return IndyCarDB.refresh_drivers(force=False)

    @staticmethod
    def enrich_standings_with_drivers(year=2026, standings_type="driver"):
        """Enrich standings data with driver bio info from the drivers table.

        Merges team/engine/country info from indycar_drivers into standings rows.
        Returns the enriched standings rows.
        """
        db = get_db()
        standings = IndyCarDB.get_standings(year, standings_type)
        drivers = {d["slug"]: d for d in db.execute("SELECT * FROM indycar_drivers").fetchall()}

        for row in standings:
            driver_name = row.get("driver", "")
            # Try to match by name to driver slug
            # e.g. "Alex Palou" -> "Alex-Palou"
            name_slug = driver_name.replace(" ", "-").replace("'", "-")
            # Also try O'Ward variant
            name_slug = name_slug.replace("O--Ward", "OWard")

            driver_info = drivers.get(name_slug)
            if driver_info:
                if not row.get("team") and driver_info.get("team"):
                    row["team"] = driver_info["team"]
                if not row.get("engine") and driver_info.get("engine"):
                    row["engine"] = driver_info["engine"]
                row["country"] = driver_info.get("country", "")
                row["hometown"] = driver_info.get("hometown", "")

        db.close()
        return standings