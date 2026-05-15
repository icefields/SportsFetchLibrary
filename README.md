# SportsFetch

A Python library and CLI for fetching NHL, MLB, and IndyCar data from free public sources. No API keys required. Data is cached in a local SQLite database — remote fetches only happen when data is missing or stale.

No ads. No trackers. No bloated websites. Just the data.

---

## Requirements

- Python 3.10+
- No external dependencies — uses only the standard library (`urllib`, `json`, `argparse`, `datetime`, `sqlite3`)

---

## Quick Start

```bash
cd ~/Code/SportsFetch

# NHL
python3 sports.py nhl scores                        # today's games
python3 sports.py nhl scores --last 3                 # last 3 days of completed games
python3 sports.py nhl scores --date 2026-05-09        # specific date
python3 sports.py nhl standings --date 2026-03-01     # standings as of a date
python3 sports.py nhl playoffs                        # current playoff matchups

# MLB
python3 sports.py mlb scores                         # today's games
python3 sports.py mlb scores --last 2                 # last 2 days of completed games
python3 sports.py mlb scores --date 2026-05-10        # specific date
python3 sports.py mlb standings                        # current standings

# IndyCar
python3 sports.py indycar schedule                     # 2026 season schedule (with winners)
python3 sports.py indycar standings                    # driver standings
python3 sports.py indycar standings -t EngineManufacturer  # engine manufacturer standings
python3 sports.py indycar results St-Petersburg        # race result summary
python3 sports.py indycar races                        # list available race slugs
python3 sports.py indycar schedule --refresh           # force refresh from remote
```

---

## CLI Reference

```
python3 sports.py <league> <command> [options]

Leagues:    nhl, mlb, indycar
Commands:    scores, standings, playoffs, schedule, results, races

Options:
  --date, -d YYYY-MM-DD    Query a specific date (default: today)
  --last, -n N             Show scores from the last N days (scores only)
  --year, -y YEAR          Season year (default: 2026, IndyCar only)
  --type, -t TYPE          Standings type: driver, entrants, rookie, EngineManufacturer
  --refresh, -r            Force refresh from remote (bypass cache)
```

### Examples

```bash
# Today's NHL schedule (upcoming + in-progress + final)
python3 sports.py nhl scores

# Yesterday's completed NHL games
python3 sports.py nhl scores --last 1

# Last week of NHL results
python3 sports.py nhl scores --last 7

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

  🏒 Ducks vs Golden Knights
    G?  2026-05-12  Ducks --- Golden Knights  (Upcoming)
    G?  2026-05-14  Golden Knights --- Ducks  (Upcoming)
    G?  2026-05-16  Ducks --- Golden Knights  (Upcoming)
```

---

## Using as a Library

SportsFetch is designed to be used as a standalone CLI **or** imported as a Python library. All data classes expose `fetch()`, `format()`, and convenience methods.

### Import

```python
from sportslib import NHLScores, NHLStandings, NHLPlayoffs
from sportslib import MLBScores, MLBStandings
```

### NHLScores

```python
# Raw data — returns list of game dicts from the NHL API
games = NHLScores.fetch("2026-05-09")

# Formatted output — returns list of strings
lines = NHLScores.for_date("2026-05-09")
for line in lines:
    print(line)

# Recent scores — last N days, skips days with no games
lines = NHLScores.recent(days=3)
lines = NHLScores.recent(days=3, end_date="2026-05-10")  # relative to a date

# Format your own game list
lines = NHLScores.format_games(games)
```

### NHLStandings

```python
# Raw data — returns list of team dicts
teams = NHLStandings.fetch("2026-03-01")

# Formatted output — division-grouped table
lines = NHLStandings.for_date("2026-03-01")

# Format your own team list
lines = NHLStandings.format(teams)
```

### NHLPlayoffs

```python
# Raw data — returns dict of series (keyed by sorted team abbrev tuple)
series = NHLPlayoffs.fetch()                   # today
series = NHLPlayoffs.fetch("2026-05-15")       # specific date

# Formatted output
lines = NHLPlayoffs.current()
lines = NHLPlayoffs.format(series)
```

### MLBScores

```python
# Raw data
games = MLBScores.fetch("2026-05-10")

# Formatted
lines = MLBScores.for_date("2026-05-10")
lines = MLBScores.recent(days=2)
lines = MLBScores.format_games(games)
```

### MLBStandings

```python
# Raw data — returns list of division record dicts
records = MLBStandings.fetch()

# Formatted
lines = MLBStandings.current()
lines = MLBStandings.format(records)
```

---

## Project Structure

```
SportsFetch/
├── sports.py              # CLI entry point — argument parsing, routing, output
├── README.md
└── sportslib/
    ├── __init__.py         # Public API — re-exports all classes
    ├── config.py           # All configuration constants
    ├── nhl.py              # NHL API client (NHLScores, NHLStandings, NHLPlayoffs)
    └── mlb.py              # MLB API client (MLBScores, MLBStandings)
```

---

## Code Architecture

### `sports.py` — CLI Entry Point

The CLI is a thin routing layer. It parses arguments, delegates to the appropriate library class, and prints the output. No business logic lives here.

**Argument parsing:**
- `league` — `nhl` or `mlb`
- `command` — `scores`, `standings`, or `playoffs`
- `--date` / `-d` — override the target date (default: today)
- `--last` / `-n` — for `scores` only: look back N days for completed games

The `--last` flag is validated — it only works with `scores`, and the script exits with an error if used with `standings` or `playoffs`.

Output is always a list of strings returned by the library, printed line by line.

### `sportslib/config.py` — Configuration

All hardcoded values live here. This is the single place to change endpoints, timeouts, labels, or ordering without touching logic.

| Constant | Purpose |
|---|---|
| `NHL_BASE` | NHL API base URL (`https://api-web.nhle.com/v1`) |
| `MLB_BASE` | MLB API base URL (`https://statsapi.mlb.com/api/v1`) |
| `DEFAULT_LEAGUE` | Default league if none specified |
| `DEFAULT_DAYS_BACK` | Default number of days for `--last` |
| `REQUEST_TIMEOUT` | HTTP request timeout in seconds |
| `USER_AGENT` | User-Agent header for requests |
| `NHL_GAME_TYPES` | Map NHL game type codes to labels (`"2"` → `REG`, `"3"` → `PO`) |
| `NHL_GAME_STATES` | Map NHL game states to labels (`FUT` → `Upcoming`, `OFF` → `Final`, etc.) |
| `MLB_GAME_TYPES` | Map MLB game type codes to labels (`R` → `REG`, `P` → `PO`, `W` → `WS`, etc.) |
| `MLB_LEAGUE_IDS` | Comma-separated league IDs for standings queries (`103` = AL, `104` = NL) |
| `MLB_DIVISION_ORDER` | Ordered list of MLB division names for display |
| `NHL_DIVISION_ORDER` | Ordered list of NHL division names for display |

### `sportslib/nhl.py` — NHL Client

**Internal helpers:**

- `_fetch(url)` — Makes an HTTP GET request with the configured user agent and timeout. Returns parsed JSON. Raises `RuntimeError` on HTTP or connection errors.
- `_fmt_score(a, h)` — Formats an away/home score pair. Missing scores (games not yet played) render as `-`.
- `_game_state_label(state)` — Translates NHL API state codes to human-readable labels using `NHL_GAME_STATES`.
- `_game_type_label(gt)` — Translates NHL game type codes to labels using `NHL_GAME_TYPES`.

**NHLScores**

| Method | Returns | Description |
|---|---|---|
| `fetch(date_str)` | `list[dict]` | Raw game list from the NHL schedule API for a given date. Navigates the `gameWeek` structure to find the matching date. |
| `format_games(games)` | `list[str]` | Takes a list of game dicts and formats each into a readable line: `[PO] Avalanche 1-5 Wild (Final)`. Includes game type, team names, score, and state. |
| `for_date(date_str)` | `list[str]` | Convenience method: fetch + format for a single date. Returns "No NHL games" message if empty. |
| `recent(days, end_date)` | `list[str]` | Looks back N days from `end_date` (default: now). Skips days with no games. Adds date headers and notes when no games are completed. |

The `recent()` method iterates backward from the end date, calling `for_date()` for each day. It skips days that have no scheduled games entirely (off-days, All-Star break) and annotates days where games are scheduled but none have completed yet.

**NHLStandings**

| Method | Returns | Description |
|---|---|---|
| `fetch(date_str)` | `list[dict]` | Raw standings from the NHL API for a given date. Each dict represents one team with full stats. |
| `format(teams)` | `list[str]` | Groups teams by division (using `NHL_DIVISION_ORDER`), sorts by conference rank, and formats into aligned tables. Columns: rank, team, GP, W, L, OT, Pts, GF, GA, Diff. |
| `for_date(date_str)` | `list[str]` | Convenience: fetch + format. |

The NHL standings API is date-aware — querying a past date returns standings as of that date, which is useful for historical snapshots.

**NHLPlayoffs**

| Method | Returns | Description |
|---|---|---|
| `fetch(date_str)` | `dict[tuple, dict]` | Fetches the schedule and filters for playoff games (`gameType == 3`). Groups games into series keyed by sorted team abbreviation tuples. Each series has a label and list of games with date, number, scores, and state. |
| `format(series)` | `list[str]` | Formats each series with a header and indented game lines: `G3  2026-05-15  Avalanche --- Wild (Upcoming)`. |
| `current()` | `list[str]` | Convenience: fetch (today) + format. |

The playoff data is derived from the schedule endpoint — there's no dedicated playoff bracket API. The `fetch()` method scans the current schedule week for playoff-type games and groups them by matchup. The series key is a sorted tuple of team abbreviations (e.g., `("COL", "MIN")`) so home/away order doesn't create duplicate series.

### `sportslib/mlb.py` — MLB Client

**Internal helpers:**

Same pattern as NHL — `_fetch()`, `_fmt_score()`, and `_game_type_label()` (using `MLB_GAME_TYPES`).

**MLBScores**

Identical API surface to `NHLScores`:

| Method | Returns | Description |
|---|---|---|
| `fetch(date_str)` | `list[dict]` | Raw game list from the MLB schedule API. Navigates the `dates` structure. |
| `format_games(games)` | `list[str]` | Formats games with MLB-specific fields. Team names come from `teams.away.team.name` / `teams.home.team.name`. Game state comes from `status.detailedState`. |
| `for_date(date_str)` | `list[str]` | Convenience: fetch + format. |
| `recent(days, end_date)` | `list[str]` | Same lookback logic as NHL version. |

**MLBStandings**

| Method | Returns | Description |
|---|---|---|
| `fetch()` | `list[dict]` | Raw division records from the MLB standings API. Uses `hydrate=division` to get division names in the response. |
| `format(records)` | `list[str]` | Groups by division (using `MLB_DIVISION_ORDER`), extracts `teamRecords` from each division, sorts by `divisionRank`. Columns: rank, team, GP, W, L, Pct, GB, Strk. |
| `current()` | `list[str]` | Convenience: fetch + format. |

The MLB standings API doesn't support historical dates — it always returns current standings. Win percentage is calculated from W/GP when the API doesn't provide it (it sometimes returns `0` or `None`). The `gamesBack` field is a string (`"-"` for first place, `"1.0"` etc.).

**Key differences from NHL:**
- MLB uses `leagueRecord.wins` / `leagueRecord.losses` instead of top-level `wins` / `losses`
- MLB standings don't support `--date` (API limitation)
- No MLB playoff class yet — the API structure for playoff data is different and will be added when the postseason approaches

---

## Data Sources

| League | API | Auth | Notes |
|---|---|---|---|
| NHL | `api-web.nhle.com` | None (free, public) | Replaced the old `statsapi.web.nhl.com` endpoint (now defunct). Data is the same that powers NHL.com. |
| MLB | `statsapi.mlb.com` | None (free, public) | Official MLB Advanced Media API. Powers MLB.com and the At Bat app. |

Both APIs are rate-limited but generous for personal use. No API keys, no registration, no accounts. Just `curl` and go.

---

## Limitations

- **NHL standings** require a date in the past during the season. Off-season dates return empty data. Use a date when games were being played.
- **MLB standings** always return current data regardless of date parameters — the API doesn't support historical snapshots.
- **NHL playoff** data is inferred from the schedule (game type `3`). There's no dedicated bracket endpoint. The schedule week window limits how many future games are visible.
- **MLB playoffs** are not yet implemented. Will be added during the postseason.
- Score data for games that haven't started yet shows `-` for both teams. Use `--last N` to see completed games.
- The NHL API returns `gameNumber` as `?` for some playoff games — this is an upstream issue.

---

## License

MIT — do whatever you want with it.