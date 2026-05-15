"""SportsFetch configuration."""

import os

NHL_BASE = "https://api-web.nhle.com/v1"
MLB_BASE = "https://statsapi.mlb.com/api/v1"
INDYCAR_BASE = "https://www.indycar.com"

# Database path (shared across all leagues)
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sports.db")

# Default values
DEFAULT_LEAGUE = "nhl"
DEFAULT_DAYS_BACK = 3
REQUEST_TIMEOUT = 15
USER_AGENT = "SportsFetch/1.0"

# NHL game type codes
NHL_GAME_TYPES = {"2": "REG", "3": "PO"}

# NHL game state labels
NHL_GAME_STATES = {"FUT": "Upcoming", "LIVE": "LIVE", "OFF": "Final", "CRIT": "Critical"}

# MLB game type codes
MLB_GAME_TYPES = {"R": "REG", "P": "PO", "F": "WC", "D": "DIV", "L": "LCS", "W": "WS"}

# MLB league IDs (AL=103, NL=104)
MLB_LEAGUE_IDS = "103,104"

# MLB standings division order
MLB_DIVISION_ORDER = [
    "American League East", "American League Central", "American League West",
    "National League East", "National League Central", "National League West",
]

# NHL standings division order
NHL_DIVISION_ORDER = ["Metropolitan", "Atlantic", "Central", "Pacific"]

# IndyCar schedule slugs (URL path components for each race event)
# These map to /Schedule/{year}/{slug} pages on indycar.com
# The slugs are stable year-to-year but may change between seasons
INDYCAR_SCHEDULE_SLUGS_2026 = [
    "St-Petersburg",       # Firestone Grand Prix of St. Petersburg
    "Barber",              # Children's of Alabama Indy Grand Prix
    "Long-Beach",          # Acura Grand Prix of Long Beach
    "Indianapolis",        # Sonsio Grand Prix (IMS Road Course)
    "Indianapolis-500",    # 110th Running of the Indianapolis 500
    "Detroit",             # Chevrolet Detroit Grand Prix
    "Arlington",           # Java House Grand Prix of Arlington
    "Road-America",        # XPEL Grand Prix at Road America
    "Mid-Ohio",            # Honda Indy 200 at Mid-Ohio
    "Nashville",           # Music City Grand Prix
    "Portland",            # OnlyBulls Grand Prix of Portland
    "Laguna-Seca",         # WeatherTech Raceway Laguna Seca
    "WWTR",                # Bommarito Automotive Group 500
    "Washington-DC",        # Freedom 250 Grand Prix of Washington, D.C.
    "Milwaukee-Race1",    # Snap-on Makers and Fixers 250
    "Milwaukee-Race2",    # Snap-on Milwaukee Mile 250
    "Phoenix",             # Good Ranchers 250
    "Markham",             # Ontario Honda Dealers Indy at Markham
]

# IndyCar standings column mapping (from HTML table headers)
INDYCAR_STANDINGS_COLUMNS = [
    "rank", "car_number", "driver", "team", "engine",
    "points", "behind", "starts", "wins", "poles", "top_5", "top_10", "laps_led",
]

# IndyCar emoji
INDYCAR_EMOJI = "🏎️"