"""SportsFetch database layer.

SQLite database for caching sports data. Tables are created lazily on first use.
Data is fetched from remote APIs only when missing from the database.
"""

import sqlite3
from pathlib import Path

from .config import DB_PATH

# ── Schema ──────────────────────────────────────────────────────────────────
# All CREATE TABLE statements. Run via _ensure_tables() on first connection.

SCHEMA_SQL = """
-- IndyCar seasons
CREATE TABLE IF NOT EXISTS indycar_seasons (
    year INTEGER PRIMARY KEY,
    fetched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- IndyCar races (one row per race event per season)
CREATE TABLE IF NOT EXISTS indycar_races (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    slug TEXT NOT NULL,
    name TEXT NOT NULL,
    track TEXT,
    location TEXT,
    start_date TEXT,
    end_date TEXT,
    winner_year TEXT,
    winner_driver TEXT,
    url TEXT,
    fetched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE(year, slug)
);

-- IndyCar driver standings snapshots (one row per driver per season snapshot)
CREATE TABLE IF NOT EXISTS indycar_standings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    rank INTEGER,
    car_number TEXT,
    driver TEXT NOT NULL,
    team TEXT,
    engine TEXT,
    points INTEGER,
    behind TEXT,
    starts INTEGER,
    wins INTEGER,
    poles INTEGER,
    top_5 INTEGER,
    top_10 INTEGER,
    laps_led INTEGER,
    fetched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE(year, driver)
);

-- IndyCar engine manufacturer standings
CREATE TABLE IF NOT EXISTS indycar_engine_standings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    rank INTEGER,
    manufacturer TEXT NOT NULL,
    wins INTEGER,
    poles INTEGER,
    points INTEGER,
    fetched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE(year, manufacturer)
);

-- IndyCar drivers (bio info from driver profile pages)
CREATE TABLE IF NOT EXISTS indycar_drivers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    given_name TEXT,
    family_name TEXT,
    car_number TEXT,
    team TEXT,
    engine TEXT,
    country TEXT,
    hometown TEXT,
    url TEXT,
    fetched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- NHL games (one row per game per date)
CREATE TABLE IF NOT EXISTS nhl_games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_date TEXT NOT NULL,
    game_id TEXT UNIQUE,
    game_type TEXT,
    away_team TEXT,
    away_score INTEGER,
    home_team TEXT,
    home_score INTEGER,
    state TEXT,
    fetched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- NHL standings snapshots
CREATE TABLE IF NOT EXISTS nhl_standings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    conference TEXT,
    division TEXT,
    rank INTEGER,
    team TEXT NOT NULL,
    gp INTEGER,
    wins INTEGER,
    losses INTEGER,
    ot INTEGER,
    points INTEGER,
    gf INTEGER,
    ga INTEGER,
    diff INTEGER,
    fetched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE(date, team)
);

-- MLB games (one row per game per date)
CREATE TABLE IF NOT EXISTS mlb_games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_date TEXT NOT NULL,
    game_id TEXT UNIQUE,
    game_type TEXT,
    away_team TEXT,
    away_score INTEGER,
    home_team TEXT,
    home_score INTEGER,
    state TEXT,
    fetched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- MLB standings snapshots
CREATE TABLE IF NOT EXISTS mlb_standings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    division TEXT,
    rank INTEGER,
    team TEXT NOT NULL,
    gp INTEGER,
    wins INTEGER,
    losses INTEGER,
    pct TEXT,
    gb TEXT,
    streak TEXT,
    fetched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE(date, team)
);
"""


def get_db():
    """Get a connection to the sports database, creating tables if needed."""
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA_SQL)
    db.commit()
    return db


def db_path():
    """Return the database file path."""
    return DB_PATH