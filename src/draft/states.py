"""
Draft state classes for managing different draft formats.
"""

from typing import Dict, List, Optional
import sys
import os

# Add the project root to sys.path for absolute imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from data.killers import FINALS


class DraftState:
    """Base draft state for standard draft formats."""

    def __init__(self, team_a, team_b, team_a_role, team_b_role, available_killers: Optional[List[str]] = None):
        self.phase = "banning"  # Start with banning phase
        self.ban_round = 1
        self.current_turn = "A"
        self.team_a = team_a
        self.team_b = team_b
        self.team_a_role = team_a_role
        self.team_b_role = team_b_role
        self.picked_killers: Dict[str, Optional[str]] = {"A": None, "B": None}
        self.picked_maps: Dict[str, Optional[str]] = {"A": None, "B": None}
        self.banned_killers: List[str] = []
        self.banned_maps: List[str] = []
        self.remaining_maps: List[str] = []
        self.remaining_killers = available_killers if available_killers is not None else []
        self.tiebreaker_killer: Optional[str] = None
        self.tiebreaker_map: Optional[str] = None
        self.pick_round = 1  # 1 for team_a, 2 for team_b


class WorstOfTheWorstDraftState:
    """Draft state for Worst of the Worst format."""

    def __init__(self, team_a, team_b, team_a_role, team_b_role, available_killers: Optional[List[str]] = None):
        self.phase = "team_a_pick"  # Start with Team A picking
        self.current_turn = "A"
        self.team_a = team_a
        self.team_b = team_b
        self.team_a_role = team_a_role
        self.team_b_role = team_b_role
        self.picked_killers: Dict[str, Optional[str]] = {"A": None, "B": None}
        self.banned_killers: List[str] = []
        self.remaining_killers = available_killers if available_killers is not None else []
        self.tiebreaker_killer: Optional[str] = None


class FinalsDraftState:
    """Draft state for Finals tournament format."""

    def __init__(self, team_a, team_b, team_a_role, team_b_role, available_killers: Optional[List[str]] = None):
        self.phase = "team_a_ban"  # Start with Team A banning 3 killers
        self.current_turn = "A"
        self.team_a = team_a
        self.team_b = team_b
        self.team_a_role = team_a_role
        self.team_b_role = team_b_role
        self.picked_killers: Dict[str, List[str]] = {"A": [], "B": []}  # Each team picks 2 killers
        self.banned_killers: Dict[str, List[str]] = {"A": [], "B": []}  # Each team bans 3 killers
        self.remaining_killers = available_killers if available_killers is not None else FINALS.copy()
        self.tiebreaker_killer: Optional[str] = None
        self.ban_count: Dict[str, int] = {"A": 0, "B": 0}
        self.pick_count: Dict[str, int] = {"A": 0, "B": 0}