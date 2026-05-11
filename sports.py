#!/usr/bin/env python3
"""SportsFetch — NHL & MLB scores, standings, and playoffs from the CLI.

Usage:
    python3 sports.py nhl scores [--date YYYY-MM-DD] [--last N]
    python3 sports.py nhl standings [--date YYYY-MM-DD]
    python3 sports.py nhl playoffs
    python3 sports.py mlb scores [--date YYYY-MM-DD] [--last N]
    python3 sports.py mlb standings

Examples:
    python3 sports.py nhl scores                    # today's games
    python3 sports.py nhl scores --last 3            # last 3 days with completed games
    python3 sports.py nhl scores --date 2026-05-09   # specific date
    python3 sports.py nhl standings --date 2026-03-01
    python3 sports.py nhl playoffs
    python3 sports.py mlb scores --last 2
    python3 sports.py mlb standings
"""

import argparse
import sys
from datetime import datetime

from sportslib.nhl import NHLScores, NHLStandings, NHLPlayoffs
from sportslib.mlb import MLBScores, MLBStandings


def main():
    parser = argparse.ArgumentParser(description="SportsFetch — NHL & MLB from the CLI")
    parser.add_argument("league", choices=["nhl", "mlb"], help="League to query")
    parser.add_argument("command", choices=["scores", "standings", "playoffs"], help="What to fetch")
    parser.add_argument("--date", "-d", default=None, help="Date (YYYY-MM-DD), default: today")
    parser.add_argument("--last", "-n", type=int, default=None, help="Show scores from the last N days")

    args = parser.parse_args()

    if args.last and args.command != "scores":
        print("--last only works with scores", file=sys.stderr)
        sys.exit(1)

    date_str = args.date or datetime.now().strftime("%Y-%m-%d")

    if args.league == "nhl":
        if args.command == "scores":
            if args.last:
                print(f"🏒 NHL Scores — last {args.last} day(s)")
                lines = NHLScores.recent(days=args.last)
            else:
                print(f"🏒 NHL Scores — {date_str}")
                lines = NHLScores.for_date(date_str)
        elif args.command == "standings":
            print(f"🏆 NHL Standings — {date_str}")
            lines = NHLStandings.for_date(date_str)
        elif args.command == "playoffs":
            print(f"🏒 NHL Playoffs — {date_str}")
            lines = NHLPlayoffs.current()
    elif args.league == "mlb":
        if args.command == "scores":
            if args.last:
                print(f"⚾ MLB Scores — last {args.last} day(s)")
                lines = MLBScores.recent(days=args.last)
            else:
                print(f"⚾ MLB Scores — {date_str}")
                lines = MLBScores.for_date(date_str)
        elif args.command == "standings":
            print(f"🏆 MLB Standings")
            lines = MLBStandings.current()
        elif args.command == "playoffs":
            print("⚾ MLB playoff data not yet available")
            return

    for line in lines:
        print(line)


if __name__ == "__main__":
    main()