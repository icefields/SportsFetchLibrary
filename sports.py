#!/usr/bin/env python3
"""SportsFetch — NHL, MLB & IndyCar scores, standings, and schedule from the CLI.

Usage:
    python3 sports.py nhl scores [--date YYYY-MM-DD] [--last N] [--watch SECS]
    python3 sports.py nhl standings [--date YYYY-MM-DD]
    python3 sports.py nhl playoffs
    python3 sports.py mlb scores [--date YYYY-MM-DD] [--last N] [--watch SECS]
    python3 sports.py mlb standings
    python3 sports.py indycar schedule [--year YEAR]
    python3 sports.py indycar standings [--type TYPE] [--year YEAR]
    python3 sports.py indycar results RACE_SLUG [--year YEAR]
    python3 sports.py indycar races
    python3 sports.py indycar drivers

Examples:
    python3 sports.py nhl scores                    # today's games
    python3 sports.py nhl scores --last 3            # last 3 days with completed games
    python3 sports.py nhl scores --watch 30          # live mode, refresh every 30s
    python3 sports.py nhl scores --date 2026-05-09   # specific date
    python3 sports.py nhl standings --date 2026-03-01
    python3 sports.py nhl playoffs
    python3 sports.py mlb scores --last 2
    python3 sports.py mlb standings
    python3 sports.py indycar schedule              # 2026 schedule (default)
    python3 sports.py indycar schedule --year 2024  # past season
    python3 sports.py indycar standings             # driver standings
    python3 sports.py indycar standings --year 2024 # 2024 final standings
    python3 sports.py indycar results St-Petersburg  # race results by slug
    python3 sports.py indycar drivers              # driver bio info
    python3 sports.py indycar races                # list available race slugs
"""

import argparse
import sys
from datetime import datetime

from sportslib.nhl import NHLScores, NHLStandings, NHLPlayoffs
from sportslib.nhl_db import NHLDB
from sportslib.mlb import MLBScores, MLBStandings
from sportslib.mlb_db import MLBDB
from sportslib.indycar import IndyCarSchedule, IndyCarStandings, IndyCarResults, IndyCarDB
from sportslib.config import NHL_GAME_TYPES, NHL_GAME_STATES, MLB_GAME_TYPES


def main():
    parser = argparse.ArgumentParser(description="SportsFetch — NHL, MLB & IndyCar from the CLI")
    parser.add_argument(
        "league",
        choices=["nhl", "mlb", "indycar"],
        help="League to query (nhl, mlb, indycar)",
    )
    parser.add_argument(
        "command",
        choices=["scores", "standings", "playoffs", "schedule", "results", "races", "drivers"],
        help="What to fetch (races = list slugs, drivers = driver bio info)",
    )
    parser.add_argument("--date", "-d", default=None, help="Date (YYYY-MM-DD), default: today")
    parser.add_argument("--last", "-n", type=int, default=None, help="Show scores from the last N days")
    parser.add_argument("--year", "-y", type=int, default=2026, help="Season year (default: 2026)")
    parser.add_argument("--type", "-t", default="driver", help="IndyCar standings type: driver, entrants, rookie, EngineManufacturer")
    parser.add_argument("--refresh", "-r", action="store_true", help="Force refresh from remote (bypass cache)")
    parser.add_argument("--watch", "-w", type=int, default=None, metavar="SECS", help="Auto-refresh every N seconds (live mode)")

    # IndyCar results needs a race slug argument
    parser.add_argument("slug", nargs="?", default=None, help="IndyCar race slug (e.g. St-Petersburg, Long-Beach)")

    args = parser.parse_args()

    # Validate combos
    if args.last and args.command != "scores":
        print("--last only works with scores", file=sys.stderr)
        sys.exit(1)

    if args.league == "indycar" and args.command == "results" and not args.slug:
        # No slug provided — show available races and exit
        print("🏎️ Specify a race slug. Use `indycar races` to see available slugs.", file=sys.stderr)
        print("\nUsage: python3 sports.py indycar results <slug>", file=sys.stderr)
        print("Example: python3 sports.py indycar results St-Petersburg", file=sys.stderr)
        sys.exit(1)

    if args.league != "indycar" and args.command in ("schedule", "results"):
        print(f"{args.command} is only available for IndyCar", file=sys.stderr)
        sys.exit(1)

    date_str = args.date or datetime.now().strftime("%Y-%m-%d")

    if args.watch is not None and args.command != "scores":
        print("--watch only works with scores", file=sys.stderr)
        sys.exit(1)

    def run_query(force_refresh=False):
        """Run a single query and return (header, lines)."""
        header = ""
        lines = []

        if args.league == "nhl":
            if args.command == "scores":
                if args.last:
                    header = f"🏒 NHL Scores — last {args.last} day(s)"
                    lines = NHLScores.recent(days=args.last)
                else:
                    header = f"🏒 NHL Scores — {date_str}"
                    if force_refresh:
                        NHLScores.fetch(date_str)  # prime cache
                    # Always fetch live for scores (data changes during games)
                    games = NHLScores.fetch(date_str)
                    if games:
                        lines = NHLScores.format_games(games)
                    else:
                        lines = [f"  No NHL games on {date_str}"]
            elif args.command == "standings":
                header = f"🏆 NHL Standings — {date_str}"
                if force_refresh:
                    NHLDB.refresh_standings(date_str, force=True)
                teams = NHLStandings.fetch(date_str)
                lines = NHLStandings.format(teams)
            elif args.command == "playoffs":
                header = f"🏒 NHL Playoffs — {date_str}"
                lines = NHLPlayoffs.current()

        elif args.league == "mlb":
            if args.command == "scores":
                if args.last:
                    header = f"⚾ MLB Scores — last {args.last} day(s)"
                    lines = MLBScores.recent(days=args.last)
                else:
                    header = f"⚾ MLB Scores — {date_str}"
                    if force_refresh:
                        MLBScores.fetch(date_str)  # prime cache
                    games = MLBScores.fetch(date_str)
                    if games:
                        lines = MLBScores.format_games(games)
                    else:
                        lines = [f"  No MLB games on {date_str}"]
            elif args.command == "standings":
                header = "🏆 MLB Standings"
                if force_refresh:
                    MLBDB.refresh_standings(force=True)
                records = MLBStandings.fetch()
                lines = MLBStandings.format(records)
            elif args.command == "playoffs":
                print("⚾ MLB playoff data not yet available")
                return "", []

        elif args.league == "indycar":
            if args.command == "schedule":
                header = f"🏎️ IndyCar Schedule — {args.year}"
                if force_refresh:
                    races = IndyCarDB.refresh_schedule(args.year, force=True)
                else:
                    races = IndyCarDB.get_schedule(args.year)
                lines = IndyCarSchedule.format(races)
            elif args.command == "standings":
                standings_type = args.type
                type_labels = {
                    "driver": "Driver", "entrants": "Entrant", "rookie": "Rookie",
                    "EngineManufacturer": "Engine Manufacturer",
                    "FirestonePitStopPerformanceAward": "Pit Stop Performance",
                }
                label = type_labels.get(standings_type, standings_type)
                header = f"🏆 IndyCar {label} Standings — {args.year}"
                if force_refresh:
                    IndyCarDB.refresh_standings(args.year, standings_type, force=True)
                data = IndyCarStandings.fetch(standings_type, year=args.year)
                lines = IndyCarStandings.format(data)
            elif args.command == "results":
                race = IndyCarDB.get_race(args.slug, args.year)
                if not race or force_refresh:
                    IndyCarDB.refresh_schedule(args.year, force=True)
                    race = IndyCarDB.get_race(args.slug, args.year)
                if not race:
                    return "", []
                header = f"🏎️ IndyCar Results — {args.slug} ({args.year})"
                lines = IndyCarResults.format(race)
            elif args.command == "drivers":
                header = f"🏎️ IndyCar Drivers — {args.year}"
                drivers = IndyCarDB.get_drivers(force=force_refresh)
                if not drivers:
                    return header, ["  No driver data available"]
                max_name = max(len(d["name"]) for d in drivers)
                max_hometown = max(len(d.get("hometown") or "") for d in drivers)
                lines = [f"  {'Name':<{max_name}}  {'Country':<20}  {'Hometown':<{max_hometown}}"]
                lines.append(f"  {'─' * max_name}  {'─' * 20}  {'─' * max_hometown}")
                for d in drivers:
                    name = d["name"]
                    country = d.get("country") or ""
                    hometown = d.get("hometown") or ""
                    lines.append(f"  {name:<{max_name}}  {country:<20}  {hometown:<{max_hometown}}")
                return header, lines

        return header, lines

    # --watch mode: loop with auto-refresh
    if args.watch is not None:
        import time
        interval = max(args.watch, 5)  # minimum 5 seconds
        emoji = {"nhl": "🏒", "mlb": "⚾", "indycar": "🏎️"}.get(args.league, "")
        while True:
            header, lines = run_query(force_refresh=True)
            # Clear screen and print
            print(f"\033[2J\033[H", end="")  # clear screen, cursor to top
            print(header)
            for line in lines:
                print(line)
            print(f"\n  Refreshing every {interval}s  |  {datetime.now().strftime('%H:%M:%S')}  |  Ctrl+C to stop")
            try:
                time.sleep(interval)
            except KeyboardInterrupt:
                print("\n  Stopped.")
                break
        return

    # Single-shot mode
    header, lines = run_query(force_refresh=args.refresh)
    if header:
        print(header)
    for line in lines:
        print(line)


if __name__ == "__main__":
    main()