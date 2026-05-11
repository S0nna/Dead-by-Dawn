"""
Draft manager for handling draft logic and state management.
"""

import discord
from typing import Dict, Optional, List
from .states import DraftState, WorstOfTheWorstDraftState, FinalsDraftState


class DraftManager:
    """Manages draft states across channels."""

    def __init__(self):
        self.draft_states: Dict[int, DraftState] = {}  # channel_id -> draft_state
        self.active_views: Dict[int, discord.ui.View] = {}  # channel_id -> view

    def get_state(self, ctx) -> Optional[DraftState]:
        """Get the draft state for a channel."""
        return self.draft_states.get(ctx.channel.id)

    def set_state(self, ctx, state: DraftState):
        """Set the draft state for a channel."""
        self.draft_states[ctx.channel.id] = state

    def clear_state(self, ctx):
        """Clear the draft state for a channel."""
        self.draft_states.pop(ctx.channel.id, None)
        self.active_views.pop(ctx.channel.id, None)

    def get_team_role_mention(self, state: DraftState, team_letter: str) -> str:
        """Get the mention string for a team role."""
        return state.team_a_role.mention if team_letter == "A" else state.team_b_role.mention

    def user_has_team_role(self, ctx, state: DraftState) -> bool:
        """Check if the user has the current team's role."""
        member = ctx.author
        if state.current_turn == "A":
            return state.team_a_role in member.roles
        else:
            return state.team_b_role in member.roles

    def get_killer_autocomplete(self, ctx) -> List[str]:
        """Get autocomplete options for killer selection."""
        state = self.get_state(ctx)
        if not state or not state.remaining_killers:
            return []
        return [
            killer for killer in state.remaining_killers
            if ctx.value.lower() in killer.lower()
        ]

    def get_map_autocomplete(self, ctx) -> List[str]:
        """Get autocomplete options for map selection."""
        state = self.get_state(ctx)
        if not state or not state.remaining_maps:
            return []
        return [
            map_name for map_name in state.remaining_maps
            if ctx.value.lower() in map_name.lower()
        ]


# Global draft manager instance
draft_manager = DraftManager()