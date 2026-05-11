"""SportsFetch library — NHL & MLB data from free public APIs."""

from .nhl import NHLScores, NHLStandings, NHLPlayoffs
from .mlb import MLBScores, MLBStandings

__all__ = ["NHLScores", "NHLStandings", "NHLPlayoffs", "MLBScores", "MLBStandings"]