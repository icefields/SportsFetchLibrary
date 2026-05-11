"""SportsFetch configuration."""

NHL_BASE = "https://api-web.nhle.com/v1"
MLB_BASE = "https://statsapi.mlb.com/api/v1"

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