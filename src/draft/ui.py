"""
UI components for draft selection.
"""

import discord
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from draft.manager import DraftManager


class RoundSelect(discord.ui.Select):
    """Select component for choosing draft round."""

    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role, draft_manager: 'DraftManager'):
        from data.killers import ROUND_SYSTEM
        options = [
            discord.SelectOption(
                label=f"Round {round_num}",
                value=str(round_num),
                description=f"{len(ROUND_SYSTEM[round_num])} killers"
            )
            for round_num in sorted(ROUND_SYSTEM.keys())
        ]
        super().__init__(
            placeholder="Select round...",
            min_values=1,
            max_values=1,
            options=options
        )
        self.ctx = ctx
        self.team_a = team_a
        self.team_b = team_b
        self.team_a_role = team_a_role
        self.team_b_role = team_b_role
        self.draft_manager = draft_manager

    async def callback(self, interaction: discord.Interaction):
        from data.killers import ROUND_SYSTEM, killer_map_pools
        from draft.states import DraftState

        try:
            round_num = int(self.values[0])
            available_killers = ROUND_SYSTEM[round_num].copy()
            lines = []
            for killer in available_killers:
                if killer in killer_map_pools:
                    maps = ", ".join(killer_map_pools[killer])
                    lines.append(f"{killer} ({maps})")
                else:
                    lines.append(f"{killer} (maps not found)")
            killers_str = "\n".join(lines)
            draft_state = DraftState(
                self.team_a, self.team_b, self.team_a_role, self.team_b_role, available_killers
            )
            self.draft_manager.set_state(self.ctx, draft_state)
            await interaction.response.edit_message(
                content=(
                    f"Draft started with **Round {round_num}**!\n"
                    f"{self.team_a_role.mention} is Team A, {self.team_b_role.mention} is Team B.\n"
                    f"Team A ({self.team_a_role.mention}): Please ban a killer using `/bankiller killer:`\n"
                    f"## Available killers:\n{killers_str}"
                ),
                view=None
            )
            self.view.stop()
            self.draft_manager.active_views.pop(self.ctx.channel.id, None)
        except Exception as e:
            await interaction.response.edit_message(
                content=f"Error starting draft: {str(e)}",
                view=None
            )
            self.view.stop()
            self.draft_manager.active_views.pop(self.ctx.channel.id, None)


class StarSelect(discord.ui.Select):
    """Select component for choosing killer star rating."""

    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role, draft_manager: 'DraftManager'):
        from data.killers import KILLERS_BY_STAR, ALL_KILLERS_LIST, killer_map_pools
        options = [
            discord.SelectOption(
                label=f"{stars} Star",
                value=str(stars),
                description=f"{len(KILLERS_BY_STAR[stars])} killers"
            )
            for stars in sorted(KILLERS_BY_STAR.keys(), reverse=True)
        ]
        options.append(
            discord.SelectOption(
                label="All Killers",
                value="all",
                description=f"All available killers"
            )
        )
        super().__init__(
            placeholder="Select killer star rating...",
            min_values=1,
            max_values=1,
            options=options
        )
        self.ctx = ctx
        self.team_a = team_a
        self.team_b = team_b
        self.team_a_role = team_a_role
        self.team_b_role = team_b_role
        self.draft_manager = draft_manager

    async def callback(self, interaction: discord.Interaction):
        from data.killers import KILLERS_BY_STAR, ALL_KILLERS_LIST, killer_map_pools
        from draft.states import DraftState

        if self.values[0] == "all":
            available_killers = ALL_KILLERS_LIST.copy()
            lines = []
            for killer in available_killers:
                maps = ", ".join(killer_map_pools[killer])
                lines.append(f"{killer} ({maps})")
            killers_str = "\n".join(lines)
            draft_state = DraftState(
                self.team_a, self.team_b, self.team_a_role, self.team_b_role, available_killers
            )
            self.draft_manager.set_state(self.ctx, draft_state)
            await interaction.response.edit_message(
                content=(
                    f"Draft started with **All Killers**!\n"
                    f"{self.team_a_role.mention} is Team A, {self.team_b_role.mention} is Team B.\n"
                    f"Team A ({self.team_a_role.mention}): Please ban a killer using `/bankiller killer:`\n"
                    f"## Available killers:\n{killers_str}"
                ),
                view=None
            )
        else:
            star_rating = int(self.values[0])
            available_killers = [k["name"] for k in KILLERS_BY_STAR[star_rating]]
            lines = []
            for k in KILLERS_BY_STAR[star_rating]:
                maps = ", ".join(k["maps"])
                lines.append(f"{k['name']} ({maps})")
            killers_str = "\n".join(lines)
            draft_state = DraftState(
                self.team_a, self.team_b, self.team_a_role, self.team_b_role, available_killers
            )
            self.draft_manager.set_state(self.ctx, draft_state)
            await interaction.response.edit_message(
                content=(
                    f"Draft started with {star_rating}⭐ killers!\n"
                    f"{self.team_a_role.mention} is Team A, {self.team_b_role.mention} is Team B.\n"
                    f"Team A ({self.team_a_role.mention}): Please ban a killer using `/bankiller killer:`\n"
                    f"## Available killers:\n{killers_str}"
                ),
                view=None
            )
        self.view.stop()
        self.draft_manager.active_views.pop(self.ctx.channel.id, None)


class DraftTypeSelect(discord.ui.Select):
    """Select component for choosing draft type."""

    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role, draft_manager: 'DraftManager'):
        options = [
            discord.SelectOption(
                label="Star System",
                value="star",
                description="Select star rating directly"
            ),
        ]
        super().__init__(
            placeholder="Select draft type...",
            min_values=1,
            max_values=1,
            options=options
        )
        self.ctx = ctx
        self.team_a = team_a
        self.team_b = team_b
        self.team_a_role = team_a_role
        self.team_b_role = team_b_role
        self.draft_manager = draft_manager

    async def callback(self, interaction: discord.Interaction):
        if self.values[0] == "star":
            star_view = StarSelectView(self.ctx, self.team_a, self.team_b, self.team_a_role, self.team_b_role, self.draft_manager)
            await interaction.response.edit_message(
                content="Select the killer star rating group for this draft:",
                view=star_view
            )
            star_view.message = await interaction.original_response()
            self.draft_manager.active_views[self.ctx.channel.id] = star_view
        self.view.stop()


class DraftTypeView(discord.ui.View):
    """View for draft type selection."""

    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role, draft_manager: 'DraftManager'):
        super().__init__(timeout=60)
        self.add_item(DraftTypeSelect(ctx, team_a, team_b, team_a_role, team_b_role, draft_manager))
        self.message = None
        self.draft_manager = draft_manager

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message:
            try:
                await self.message.edit(content="Draft type selection timed out. Please run /startdraft again.", view=self)
            except Exception:
                pass
        self.draft_manager.active_views.pop(self.message.channel.id, None)


class StarSelectView(discord.ui.View):
    """View for star rating selection."""

    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role, draft_manager: 'DraftManager'):
        super().__init__(timeout=60)
        self.add_item(StarSelect(ctx, team_a, team_b, team_a_role, team_b_role, draft_manager))
        self.message = None
        self.draft_manager = draft_manager

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message:
            try:
                await self.message.edit(content="Draft selection timed out. Please run /startdraft again.", view=self)
            except Exception:
                pass
        self.draft_manager.active_views.pop(self.message.channel.id, None)