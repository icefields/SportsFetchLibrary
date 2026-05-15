# SportsFetch

A Python library and CLI for fetching NHL, MLB, and IndyCar data from free public sources. No API keys required. Data is cached in a local SQLite database — remote fetches only happen when data is missing or stale.

No ads. No trackers. No bloated websites. Just the data.

---

## Requirements

- Python 3.10+
- No external dependencies — uses only the standard library (`urllib`, `json`, `argparse`, `datetime`, `sqlite3`)
- `pytest` for running tests (optional)

---

## Quick Start

```bash
cd ~/Code/SportsFetch

# NHL
python3 sports.py nhl scores                        # today's games
python3 sports.py nhl scores --last 3                 # last 3 days of completed games
python3 sports.py nhl scores --date 2026-05-09        # specific date
python3 sports.py nhl scores --watch 30               # live mode, refresh every 30s
python3 sports.py nhl standings --date 2026-03-01     # standings as of a date
python3 sports.py nhl playoffs                        # current playoff matchups

# MLB
python3 sports.py mlb scores                         # today's games
python3 sports.py mlb scores --last 2                 # last 2 days of completed games
python3 sports.py mlb scores --date 2026-05-10        # specific date
python3 sports.py mlb scores --watch 15               # live mode, refresh every 15s
python3 sports.py mlb standings                        # current standings

# IndyCar
python3 sports.py indycar schedule                     # 2026 season schedule (with winners)
python3 sports.py indycar schedule --year 2024          # past season schedule
python3 sports.py indycar standings                    # driver standings
python3 sports.py indycar standings --year 2024        # 2024 final standings
python3 sports.py indycar standings -t EngineManufacturer  # engine manufacturer standings
python3 sports.py indycar results St-Petersburg        # race result summary
python3 sports.py indycar results Indianapolis-500 --year 2024  # specific year
python3 sports.py indycar races                        # list available race slugs
python3 sports.py indycar drivers                      # driver bio info (name, country, hometown)
python3 sports.py indycar schedule --refresh           # force refresh from remote
```

---

## CLI Reference

```
python3 sports.py <league> <command> [options]

Leagues:     nhl, mlb, indycar
Commands:    scores, standings, playoffs, schedule, results, races, drivers

Options:
  --date, -d YYYY-MM-DD    Query a specific date (default: today)
  --last, -n N             Show scores from the last N days (scores only)
  --year, -y YEAR          Season year (default: 2026, IndyCar only)
  --type, -t TYPE          Standings type: driver, entrants, rookie, EngineManufacturer
  --refresh, -r            Force refresh from remote (bypass cache)
  --watch, -w SECS         Auto-refresh every N seconds (live mode, scores only)
```

### Examples

```bash
# Today's NHL schedule (upcoming + in-progress + final)
python3 sports.py nhl scores

# Yesterday's completed NHL games
python3 sports.py nhl scores --last 1

# Last week of NHL results
python3 sports.py nhl scores --last 7

# Live mode — refresh every 30 seconds
python3 sports.py nhl scores --watch 30

# NHL standings at the trade deadline
python3 sports.py nhl standings --date 2026-03-01

# Current NHL playoff bracket and game schedule
python3 sports.py nhl playoffs

# Today's MLB slate
python3 sports.py mlb scores

# Last 3 days of MLB final scores
python3 sports.py mlb scores --last 3

# MLB standings (always current — API doesn't support historical)
python3 sports.py mlb standings

# 2026 IndyCar schedule with winners for completed races
python3 sports.py indycar schedule

# 2024 IndyCar schedule (past season)
python3 sports.py indycar schedule --year 2024

# 2024 final driver standings
python3 sports.py indycar standings --year 2024

# Race result summary
python3 sports.py indycar results St-Petersburg
python3 sports.py indycar results Indianapolis-500 --year 2024

# List available race slugs (for use with `results`)
python3 sports.py indycar races

# Driver bio info
python3 sports.py indycar drivers

# Force a fresh fetch, bypassing cache
python3 sports.py indycar schedule --refresh
python3 sports.py nhl scores --refresh
```

---

## Sample Output

### Scores

```
🏒 NHL Scores — last 2 day(s)
  🏒 2026-05-09
  [PO] Hurricanes 3-2 Flyers  (Final)
  [PO] Avalanche 1-5 Wild  (Final)

  🏒 2026-05-10
  [PO] Sabres 2-6 Canadiens  (Final)
  [PO] Golden Knights 3-4 Ducks  (Final)
```

```
⚾ MLB Scores — last 1 day(s)
  ⚾ 2026-05-10
  [REG] Washington Nationals 2-5 Miami Marlins  (Final)
  [REG] Tampa Bay Rays 4-1 Boston Red Sox  (Final)
  [REG] Atlanta Braves 7-2 Los Angeles Dodgers  (Final)
  ...
```

### IndyCar Schedule

```
🏎️ IndyCar Schedule — 2026
  🏎️ Feb 27  Firestone Grand Prix of St. Petersburg (Streets of St. Petersburg, St. Petersburg, Florida) → Alex Palou
  🏎️ Mar 06  Good Ranchers 250 (Phoenix Raceway, Avondale, Arizona) → Josef Newgarden
  🏎️ Mar 23  Acura Grand Prix of Long Beach (Streets of Long Beach, Long Beach, California) → Alex Palou
  🏎️ May 24  110th Running of the Indianapolis 500 (Indianapolis Motor Speedway, Indianapolis, Indiana)
  ...
```

### IndyCar Standings

```
🏆 IndyCar Driver Standings — 2026
  Pos  Driver           Engine   Pts  Behind  Starts  Wins  Poles  T5  T10  Led
  ──────────────────────────────────────────────────────────────────────────────
    1  Alex Palou       Honda    237       0       6     3     2    5    5  209
    2  Kyle Kirkwood    Honda    210     -27       6     1     0    5    6   63
    3  Josef Newgarden  Chevrolet 200     -37       6     1     0    4    5  107
  ...
```

### IndyCar Drivers

```
🏎️ IndyCar Drivers — 2026
  Name                   Country               Hometown
  ────────────────────  ────────────────────  ────────────────────────────
  Alex Palou            Spain                 Barcelona, Spain
  Josef Newgarden        Tennessee             Nashville, Tennessee
  Pato O'Ward           Mexico                Monterrey, Mexico
  Scott Dixon           New Zealand           Auckland, New Zealand
  Will Power            Australia             Toowoomba, Australia
  ...
```

### IndyCar Results

```
🏎️ IndyCar Results — St-Petersburg (2026)
  🏎️ Firestone Grand Prix of St. Petersburg
  ──────────────────────────────────────────────
  Track:      Streets of St. Petersburg
  Location:   St. Petersburg, Florida
  Date:       February 27, 2026
  Winner:     Alex Palou (2026 race)
  URL:        https://www.indycar.com/Schedule/2026/St-Petersburg
```

### Standings

```
🏆 NHL Standings — 2026-03-01

  Metropolitan
   #  Team                  GP   W   L  OT  Pts   GF   GA  Diff
  ────────────────────────────────────────────────────────────
   1  CAR                   59  38  15   6   82  207  169   +38
   4  PIT                   59  31  15  13   75  203  173   +30
  ...

  Central
   #  Team                  GP   W   L  OT  Pts   GF   GA  Diff
  ────────────────────────────────────────────────────────────
   1  COL                   58  39  10   9   87  221  146   +75
  ...
```

```
🏆 MLB Standings

  AL East
   #  Team                  GP   W   L   Pct    GB  Strk
  ───────────────────────────────────────────────────────
   1  Rays                  39  26  13 0.667     -    W1
   2  Yankees               41  26  15 0.634   1.0    L3
  ...

  NL West
   #  Team                  GP   W   L   Pct    GB  Strk
  ───────────────────────────────────────────────────────
   1  Padres                40  24  16 0.600     -    W2
   2  Dodgers               40  24  16 0.600     -    L2
  ...
```

### Playoffs

```
🏒 NHL Playoffs — 2026-05-11

  🏒 Avalanche vs Wild
    G?  2026-05-11  Avalanche --- Wild  (Upcoming)
    G?  2026-05-13  Wild --- Avalanche  (Upcoming)
    G?  2026-05-15  Avalanche --- Wild  (Upcoming)
    G?  2026-05-17  Wild --- Avalanche  (Upcoming)

  🏒 Sabres vs Canadiens
    G?  2026-05-12  Sabres --- Canadiens  (Upcoming)
    G?  2026-05-14  Canadiens --- Sabres  (Upcoming)
    G?  2026-05-16  Sabres --- Canadiens  (Upcoming)
  ...
```

---

## Database & Caching

All data is cached in a local SQLite database (`sports.db`). Remote APIs are only hit when data is missing or stale. This means:

- **First run** — fetches from remote (may take a few seconds)
- **Subsequent runs** — reads from cache (sub-100ms)
- **`--refresh`** — forces a fresh fetch, bypassing cache
- **`--watch`** — auto-refreshes scores at a configurable interval

### Cache Staleness

| Data | Fresh for | Reason |
|---|---|---|
| NHL/MLB scores | 1 hour | Live data changes during game days |
| NHL/MLB standings | 6 hours | Standings shift slowly |
| IndyCar schedule | 12 hours | Race results update after events |
| IndyCar standings | 6 hours | Points shift after each race |
| IndyCar drivers | 24 hours | Bios rarely change |

### Database Schema

```sql
-- IndyCar
indycar_seasons        -- year, fetched_at
indycar_races          -- year, slug, name, track, location, dates, winner, url
indycar_standings      -- year, rank, driver, team, engine, points, stats
indycar_engine_standings -- year, manufacturer, wins, poles, points
indycar_drivers        -- slug, name, given/family name, country, hometown, url

-- NHL
nhl_games              -- date, game_id, teams, scores, state
nhl_standings           -- date, division, team, GP, W/L/OT, points, GF/GA

-- MLB
mlb_games              -- date, game_id, teams, scores, state
mlb_standings           -- date, division, team, GP, W/L, pct, GB, streak
```

### Watch Mode

```bash
# NHL scores, refreshing every 30 seconds
python3 sports.py nhl scores --watch 30

# MLB scores, refreshing every 15 seconds
python3 sports.py mlb scores -w 15

# Specific date, refreshing every 60 seconds
python3 sports.py nhl scores --date 2026-05-14 --watch 60
```

Watch mode:
- Clears the terminal each refresh
- Shows timestamp of last update
- Minimum interval is 5 seconds
- `Ctrl+C` to stop
- Only works with `scores` (makes no sense for standings/schedule)

---

## IndyCar Data Sources

IndyCar does **not** have a public JSON API. Data is scraped from HTML pages on indycar.com:

| Data | Source | Method |
|---|---|---|
| Schedule | `/Schedule/{year}` + individual race pages | JSON-LD structured data (`SportsEvent`) + HTML cards for winners |
| Standings | `/Standings?type=driver&year={year}` | HTML table parsing |
| Driver bios | `/Drivers` + `/Drivers/{slug}` | JSON-LD (`Person`) for name/hometown, link discovery from listing page |
| Race results | Schedule data (winner info) | No full lap-by-lap results available without browser automation |

**Available seasons:**
- **2024**: 17 races (full season)
- **2025**: 16 races
- **2026**: 18 races (6 completed as of May 2026)

Past year schedules are discovered by probing known race slugs against individual race pages (the main schedule page 404s for past years). Standings support `?year=` parameter for historical data.

**Limitations:**
- Race results only show winner info (not full finishing order/lap times) — indycar.com loads results dynamically via JavaScript
- Driver bios don't include car number or team from the profile page — that data comes from standings tables
- Schedule data for past years takes ~5-7s on first fetch (17+ HTTP requests), but is cached afterward

---

## Using as a Library

SportsFetch is designed to be used as a standalone CLI **or** imported as a Python library. All data classes expose `fetch()`, `format()`, and convenience methods.

### Import

```python
from sportslib import (
    NHLScores, NHLStandings, NHLPlayoffs, NHLDB,
    MLBScores, MLBStandings, MLBDB,
    IndyCarSchedule, IndyCarStandings, IndyCarResults, IndyCarDB,
    get_db,
)
```

### NHL

```python
# Raw data — returns list of game dicts from the NHL API
games = NHLScores.fetch("2026-05-09")

# Formatted output — returns list of strings
lines = NHLScores.for_date("2026-05-09")
for line in lines:
    print(line)

# Recent scores — last N days, skips days with no games
lines = NHLScores.recent(days=3)
lines = NHLScores.recent(days=3, end_date="2026-05-10")

# Database-backed (reads cache first, fetches if stale)
games = NHLDB.get_games("2026-05-09")
standings = NHLDB.get_standings("2026-05-09")

# Force refresh
NHLDB.refresh_games("2026-05-09", force=True)
```

### MLB

```python
# Raw data
games = MLBScores.fetch("2026-05-10")

# Formatted
lines = MLBScores.for_date("2026-05-10")
lines = MLBScores.recent(days=2)

# Database-backed
games = MLBDB.get_games("2026-05-10")
standings = MLBDB.get_standings()
```

### IndyCar

```python
# Schedule (fetches from indycar.com, caches in DB)
races = IndyCarDB.get_schedule(2026)
races = IndyCarDB.get_schedule(2024)  # past season

# Standings (database-backed)
rows = IndyCarDB.get_standings(2026, standings_type="driver")

# Single race
race = IndyCarDB.get_race("St-Petersburg", 2026)
lines = IndyCarResults.format(race)

# Driver bios
drivers = IndyCarDB.get_drivers()

# Force refresh
races = IndyCarDB.refresh_schedule(2026, force=True)
drivers = IndyCarDB.refresh_drivers(force=True)

# Direct API access (no DB — hits remote every time)
races = IndyCarSchedule.fetch(2026)       # 17+ HTTP requests for schedule
results, headers = IndyCarStandings.fetch("driver", year=2026)
```

### Database

```python
from sportslib.db import get_db

db = get_db()  # creates schema if needed

# Query directly
races = db.execute("SELECT * FROM indycar_races WHERE year=2026 ORDER BY start_date").fetchall()
for race in races:
    print(dict(race))

db.close()
```

---

## Testing

```bash
# Run all tests
python3 -m pytest test_sports.py -v

# Or with unittest
python3 -m unittest test_sports -v
```

**42 tests** covering:

| Test class | What it tests | Count |
|---|---|---|
| `TestDB` | Schema creation, inserts, unique constraints | 5 |
| `TestIndyCarFormat` | Schedule/results/standings formatting (nested & flat winners, upcoming, not found) | 9 |
| `TestNHLFormat` | Game/standings formatting | 4 |
| `TestMLBFormat` | Game/standings formatting | 2 |
| `TestIndyCarDBStaleness` | Cache staleness logic (none, empty, recent, old, invalid) | 5 |
| `TestNHLDBStaleness` | Cache staleness | 2 |
| `TestMLBDBStaleness` | Cache staleness | 2 |
| `TestHTMLParsing` | JSON-LD extraction, table parsing, HTML entities | 5 |
| `TestConfig` | Paths, game types, known slugs | 4 |
| `TestIndyCarSlugs` | Year coverage (2024 Iowa, 2025 Thermal, 2026 Markham) | 4 |

Tests use temp databases (no side effects on `sports.db`), mock HTML for parsing, and in-memory data for formatting. No network calls required.

---

## Project Structure

```
SportsFetch/
├── sports.py              # CLI entry point — argument parsing, routing, output
├── test_sports.py         # Unit tests (42 tests)
├── sports.db              # SQLite cache (auto-created, committed)
├── .gitignore
├── README.md
└── sportslib/
    ├── __init__.py         # Public API — re-exports all classes
    ├── config.py           # All configuration constants (API URLs, game types, slugs, etc.)
    ├── db.py               # SQLite schema + connection factory
    ├── nhl.py              # NHL API client (NHLScores, NHLStandings, NHLPlayoffs)
    ├── nhl_db.py           # NHL database cache layer (NHLDB)
    ├── mlb.py              # MLB API client (MLBScores, MLBStandings)
    ├── mlb_db.py           # MLB database cache layer (MLBDB)
    └── indycar.py          # IndyCar scraper + DB cache (IndyCarSchedule, IndyCarStandings, IndyCarResults, IndyCarDB)
```

---

## Code Architecture

### `sports.py` — CLI Entry Point

The CLI is a thin routing layer. It parses arguments, delegates to the appropriate library class, and prints the output. No business logic lives here.

**Argument parsing:**
- `league` — `nhl`, `mlb`, or `indycar`
- `command` — `scores`, `standings`, `playoffs`, `schedule`, `results`, `races`, `drivers`
- `--date` / `-d` — override the target date (default: today)
- `--last` / `-n` — for `scores` only: look back N days for completed games
- `--year` / `-y` — season year for IndyCar (default: 2026)
- `--type` / `-t` — IndyCar standings type (driver, entrants, rookie, EngineManufacturer)
- `--refresh` / `-r` — force fresh fetch from remote, bypassing cache
- `--watch` / `-w` — live mode: auto-refresh every N seconds

The `--last` and `--watch` flags are validated — `--last` only works with `scores`, `--watch` only works with `scores`. The script exits with an error if used incorrectly.

Watch mode clears the terminal each refresh and shows a status bar with the refresh interval and timestamp. Minimum interval is 5 seconds. `Ctrl+C` to stop.

Output is always a list of strings returned by the library, printed line by line.

### `sportslib/config.py` — Configuration

All hardcoded values live here. This is the single place to change endpoints, timeouts, labels, or ordering without touching logic.

| Constant | Purpose |
|---|---|
| `NHL_BASE` | NHL API base URL (`https://api-web.nhle.com/v1`) |
| `MLB_BASE` | MLB API base URL (`https://statsapi.mlb.com/api/v1`) |
| `INDYCAR_BASE` | IndyCar website base URL (`https://www.indycar.com`) |
| `DB_PATH` | SQLite database path (auto-detected relative to project root) |
| `REQUEST_TIMEOUT` | HTTP request timeout in seconds (15) |
| `USER_AGENT` | User-Agent header for requests (`SportsFetch/1.0`) |
| `NHL_GAME_TYPES` | Map NHL game type codes to labels (`"2"` → `REG`, `"3"` → `PO`) |
| `NHL_GAME_STATES` | Map NHL game states to labels (`FUT` → `Upcoming`, `OFF` → `Final`, etc.) |
| `MLB_GAME_TYPES` | Map MLB game type codes to labels (`R` → `REG`, `P` → `PO`, `W` → `WS`, etc.) |
| `MLB_LEAGUE_IDS` | Comma-separated league IDs for standings queries (`103` = AL, `104` = NL) |
| `MLB_DIVISION_ORDER` | Ordered list of MLB division names for display |
| `NHL_DIVISION_ORDER` | Ordered list of NHL division names for display |
| `INDYCAR_SCHEDULE_SLUGS_2026` | Known race URL slugs for 2026 season |
| `INDYCAR_EMOJI` | 🏎️ |

### `sportslib/db.py` — Database Layer

Creates the SQLite schema lazily on first connection. All 10 tables use `CREATE TABLE IF NOT EXISTS`. The `get_db()` function returns a `sqlite3.Connection` with `Row` factory for dict-like access.

### `sportslib/nhl.py` — NHL Client

**Internal helpers:**

- `_fetch(url)` — Makes an HTTP GET request with the configured user agent and timeout. Returns parsed JSON. Raises `RuntimeError` on HTTP or connection errors.
- `_fmt_score(a, h)` — Formats an away/home score pair. Missing scores render as `-`.
- `_game_state_label(state)` — Translates NHL API state codes to human-readable labels.
- `_game_type_label(gt)` — Translates NHL game type codes to labels.

**NHLScores**

| Method | Returns | Description |
|---|---|---|
| `fetch(date_str)` | `list[dict]` | Raw game list from the NHL schedule API for a given date. Navigates the `gameWeek` structure to find the matching date. |
| `format_games(games)` | `list[str]` | Formats each game: `[PO] Avalanche 1-5 Wild (Final)`. |
| `for_date(date_str)` | `list[str]` | Convenience: fetch + format. Returns "No NHL games" if empty. |
| `recent(days, end_date)` | `list[str]` | Looks back N days. Skips days with no games. Adds date headers. |

**NHLStandings**

| Method | Returns | Description |
|---|---|---|
| `fetch(date_str)` | `list[dict]` | Raw standings. Falls back to `/standings/now` during playoffs when date-specific endpoints return empty. |
| `format(teams)` | `list[str]` | Groups by division, sorts by rank, formats aligned table. |
| `for_date(date_str)` | `list[str]` | Convenience: fetch + format. |

**NHLPlayoffs**

| Method | Returns | Description |
|---|---|---|
| `fetch(date_str)` | `dict[tuple, dict]` | Filters schedule for playoff games (`gameType == 3`). Groups into series keyed by sorted team abbreviation tuples. |
| `format(series)` | `list[str]` | Formats each series with header and game lines. |
| `current()` | `list[str]` | Convenience: fetch (today) + format. |

### `sportslib/nhl_db.py` — NHL Cache

| Method | Returns | Description |
|---|---|---|
| `refresh_games(date_str, force)` | `list[dict]` | Fetch games from API, upsert into `nhl_games` table. |
| `get_games(date_str)` | `list[dict]` | Read from cache, fetch if stale. |
| `refresh_standings(date_str, force)` | `list[dict]` | Fetch standings, upsert into `nhl_standings` table. |
| `get_standings(date_str)` | `list[dict]` | Read from cache, fetch if stale. |

### `sportslib/mlb.py` — MLB Client

Same pattern as NHL. Key differences:
- MLB uses `leagueRecord.wins` / `leagueRecord.losses` instead of top-level fields
- MLB standings don't support `--date` (API limitation)
- No MLB playoff class yet

### `sportslib/mlb_db.py` — MLB Cache

Same pattern as NHL cache. Standings always use today's date as the cache key since the API doesn't support historical snapshots.

### `sportslib/indycar.py` — IndyCar Client + Cache

The largest module — combines scraping, formatting, and database caching.

**Internal helpers:**

- `_fetch(url)` — HTTP GET, returns decoded HTML with `html.unescape()` applied.
- `_extract_json_ld(html)` — Finds all `<script type="application/ld+json">` blocks and parses them.
- `_extract_tables(html)` — Finds all `<table>` elements and extracts rows/cells into nested lists.
- `INDYCAR_SLUGS` — Known race URL slugs for 2024, 2025, 2026. Used as fallback when the schedule page isn't available (past years).

**IndyCarSchedule**

| Method | Returns | Description |
|---|---|---|
| `fetch(year)` | `list[dict]` | Fetches schedule page for the year (discovers slugs), then fetches JSON-LD from each race page. Extracts winners from schedule page HTML. |
| `format(races)` | `list[str]` | Formats races with date, name, location, and winner arrow. Supports both nested `winner` dict and flat `winner_driver` key (DB rows). |
| `current(year)` | `list[str]` | Convenience: fetch + format. |

**IndyCarStandings**

| Method | Returns | Description |
|---|---|---|
| `fetch(standings_type, year)` | `(list[dict], list[str])` | Scrapes HTML table from `/Standings?type={type}&year={year}`. Returns (rows, headers) tuple. |
| `format(data_headers)` | `list[str]` | Formats aligned table with truncated headers. |
| `current(standings_type, year)` | `list[str]` | Convenience: fetch + format. |

**IndyCarResults**

| Method | Returns | Description |
|---|---|---|
| `fetch(slug, year)` | `dict or None` | Looks up race in schedule data. Returns race dict with winner, or None. |
| `format(race)` | `list[str]` | Formats race summary: name, track, location, date, winner, URL. Shows "Upcoming" for future races. Supports both nested and flat winner formats. |
| `for_race(slug, year)` | `list[str]` | Convenience: fetch + format. |

**IndyCarDB** (database-backed)

| Method | Returns | Description |
|---|---|---|
| `refresh_schedule(year, force)` | `list[dict]` | Fetch from remote, upsert into `indycar_races`. Returns DB rows. |
| `get_schedule(year)` | `list[dict]` | Read from cache, fetch if stale. |
| `get_race(slug, year)` | `dict or None` | Single race from cache. Refreshes full schedule if missing. |
| `refresh_standings(year, type, force)` | `list[dict]` | Fetch standings, upsert into DB. Table name whitelisted. |
| `get_standings(year, type)` | `list[dict]` | Read from cache, fetch if stale. |
| `refresh_drivers(force)` | `list[dict]` | Fetch driver slugs from `/Drivers`, then JSON-LD from each profile. Upsert into `indycar_drivers`. |
| `get_drivers(force)` | `list[dict]` | Read from cache, fetch if stale. |
| `enrich_standings_with_drivers(year, type)` | `list[dict]` | Merges driver bio info (country, hometown) into standings rows. Not wired to CLI yet. |

---

## Data Sources

| League | API | Auth | Notes |
|---|---|---|---|
| NHL | `api-web.nhle.com` | None (free, public) | Replaced the old `statsapi.web.nhl.com` endpoint. Powers NHL.com. |
| MLB | `statsapi.mlb.com` | None (free, public) | Official MLB Advanced Media API. Powers MLB.com. |
| IndyCar | `www.indycar.com` | None (HTML scraping) | No public API. Data scraped from HTML pages + JSON-LD structured data. |

Both NHL and MLB APIs are rate-limited but generous for personal use. IndyCar has no rate limiting but should be used respectfully — data is cached to minimize requests.

---

## Limitations

- **NHL standings** during playoffs may fall back to `/standings/now` when date-specific endpoints return empty.
- **MLB standings** always return current data — the API doesn't support historical snapshots.
- **NHL playoff** data is inferred from the schedule (game type `3`). There's no dedicated bracket endpoint.
- **MLB playoffs** are not yet implemented.
- **IndyCar results** only show winner info — full lap-by-lap results require browser automation (indycar.com loads them via JavaScript).
- **IndyCar driver bios** don't include car number or team from profile pages — that data comes from standings tables.
- **Past IndyCar seasons** (2024, 2025) require probing known race slugs against individual race pages (~5-7s first fetch, then cached).
- Score data for games that haven't started shows `-` for both teams. Use `--last N` to see completed games.
- The NHL API returns `gameNumber` as `?` for some playoff games — this is an upstream issue.

---

## License

MIT — do whatever you want with it.