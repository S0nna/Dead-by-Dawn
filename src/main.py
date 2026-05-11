"""
Main bot application for DBD League Discord Bot.
"""

import discord
from discord.ext import commands
import asyncio
import os
import random
import sys

# Add the parent directory to sys.path to allow absolute imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.env import load_env_file

# Load local-only secrets if present (not committed).
# Priority: existing env > secrets/.env > .env
_repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_env_file(os.path.join(_repo_root, "secrets", ".env"))
load_env_file(os.path.join(_repo_root, ".env"))

from config.constants import (
    COMMISIONNER_ROLE_ID, INFO_CHANNEL_ID, PARENT_THREAD_ID, ROSTER_THREAD_ID,
    LEAGUEINFO_THREAD_ID, STREAMING_THREAD_ID, ANNOUNCE_CHANNEL_ID,
    SPORTSMANSHIP_THREAD_ID, PENALTIES_THREAD_ID, ANNOUNCE_TEST_CHANNEL_ID,
    MATCH_SETUP_THREAD_ID, SCORING_THREAD_ID, PING_INFO_CHANNEL_ID,
    KILLER_LIST_CHANNEL_ID, TWITCH_CLIENT_ID, TWITCH_CLIENT_SECRET,
    DISCORD_NOTIFICATION_CHANNEL_ID, PARTNERED_NOTIFICATION_CHANNEL_ID,
    CHANNELS_FILE, BACKGROUND_IMAGE_PATH, FONT_PATH,
    KILLER_IMAGE_PATH, SURVIVOR_IMAGE_PATH
)
from draft.manager import draft_manager
from draft.ui import DraftTypeView
from twitch.notifier import TwitchNotifier
from utils.message_utils import send_content
from utils.text_utils import normalize_team_name
from utils.image_generator import text_on_image
from data.manager import load_info_commands
from data.persistence import load_killer_data_from_file

# Token selection based on command line argument
if len(sys.argv) > 1:
    if sys.argv[1] == "1":
        # Test launch
        DISCORD_TOKEN = os.getenv("DISCORD_TOKEN_TEST") or os.getenv("DISCORD_TOKEN", "")
        print("Launching in TEST mode")
    elif sys.argv[1] == "2":
        # Live launch
        DISCORD_TOKEN = os.getenv("DISCORD_TOKEN_LIVE") or os.getenv("DISCORD_TOKEN", "")
        print("Launching in LIVE mode")
    else:
        print("Invalid argument. Use '1' for test or '2' for live.")
        sys.exit(1)
else:
    # Default to live if no argument provided
    DISCORD_TOKEN = os.getenv("DISCORD_TOKEN_LIVE") or os.getenv("DISCORD_TOKEN", "")
    print("No launch mode specified, defaulting to LIVE mode")

if not DISCORD_TOKEN:
    raise RuntimeError(
        "Missing Discord token. Set DISCORD_TOKEN_LIVE / DISCORD_TOKEN_TEST (or DISCORD_TOKEN) "
        "in your environment or in secrets/.env"
    )

# Initialize bot
intents = discord.Intents.default()
intents.messages = True
intents.message_content = True
intents.guilds = True

bot = discord.Bot(intents=intents)

# Initialize Twitch notifier
twitch_notifier = TwitchNotifier(bot)


@bot.event
async def on_ready():
    """Bot startup event."""
    print(f"{bot.user} is ready and online!")
    bot.loop.create_task(twitch_notifier.run_notifier())
    bot.loop.create_task(reload_killer_data_periodically())


async def reload_killer_data_periodically():
    """Periodically reload killer data from file to support dynamic updates from web UI."""
    await bot.wait_until_ready()
    print("Killer data auto-reload enabled (checks every 30 seconds)")
    
    while True:
        try:
            await asyncio.sleep(30)  # Check every 30 seconds
            load_killer_data_from_file()
        except Exception as e:
            print(f"Error reloading killer data: {e}")


# --- Autocomplete functions ---
async def killer_autocomplete(ctx: discord.AutocompleteContext):
    """Autocomplete for killer selection."""
    return draft_manager.get_killer_autocomplete(ctx)


async def map_autocomplete(ctx: discord.AutocompleteContext):
    """Autocomplete for map selection."""
    return draft_manager.get_map_autocomplete(ctx)


# --- Slash Commands ---

@bot.slash_command(description="Check the bot's latency.")
async def ping(ctx):
    """Check bot latency."""
    latency_ms = bot.latency * 1000  # Convert seconds to milliseconds
    await ctx.respond(f"Pong! Latency: {latency_ms:.2f} ms")


@bot.slash_command(description="Start a draft in this channel")
async def startdraft(ctx):
    """Start a draft in the current channel."""
    interaction_ok = True
    try:
        await ctx.defer(ephemeral=False)
    except discord.NotFound:
        interaction_ok = False

    async def _send_startdraft_message(content: str, *, ephemeral: bool = False, view=None, wait: bool = False):
        if interaction_ok:
            return await ctx.followup.send(content, ephemeral=ephemeral, view=view, wait=wait)
        if not ephemeral:
            return await ctx.channel.send(content, view=view)
        return None

    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if staff_role not in ctx.author.roles:
        await _send_startdraft_message("You must have the **Staff** role to use this command.", ephemeral=True)
        return

    channel_name = ctx.channel.name
    teams = channel_name.split("-vs-")
    if len(teams) != 2:
        await _send_startdraft_message("Invalid channel name format. Must be 'teama-vs-teamb'", ephemeral=True)
        return

    random.shuffle(teams)
    team_a, team_b = normalize_team_name(teams[0]), normalize_team_name(teams[1])
    guild = ctx.guild

    team_a_role = next((role for role in guild.roles if normalize_team_name(role.name) == team_a), None)
    team_b_role = next((role for role in guild.roles if normalize_team_name(role.name) == team_b), None)

    if not team_a_role or not team_b_role:
        missing = []
        if not team_a_role:
            missing.append(f"Team A role matching '{teams[0]}'")
        if not team_b_role:
            missing.append(f"Team B role matching '{teams[1]}'")
        await _send_startdraft_message(f"One or both team roles do not exist! Missing: {', '.join(missing)}", ephemeral=True)
        return

    view = DraftTypeView(ctx, team_a, team_b, team_a_role, team_b_role, draft_manager)
    draft_manager.active_views[ctx.channel.id] = view
    msg = await _send_startdraft_message(
        "Select the draft type for this match:",
        view=view,
        ephemeral=False,
        wait=True,
    )
    if msg is not None:
        view.message = msg


@bot.slash_command(description="Pick a killer for your team")
@discord.option("killer", description="Killer to pick", autocomplete=killer_autocomplete)
async def pick(ctx, killer: str):
    """Pick a killer for your team."""
    state = draft_manager.get_state(ctx)
    if not state:
        await ctx.respond("No draft in progress!", ephemeral=False)
        return

    # Import here to avoid circular imports
    from draft.states import FinalsDraftState, WorstOfTheWorstDraftState
    from data.killers import killer_map_pools

    # Handle Finals draft system
    if isinstance(state, FinalsDraftState):
        if not draft_manager.user_has_team_role(ctx, state):
            await ctx.respond("You do not have permission to pick for your team right now.", ephemeral=False)
            return

        if killer not in state.remaining_killers:
            await ctx.respond("Invalid killer selection!", ephemeral=False)
            return

        team = state.current_turn

        # Check if we're in the picking phase
        if state.phase in ["team_a_pick", "team_b_pick"]:
            state.remaining_killers.remove(killer)
            state.picked_killers[team].append(killer)
            state.pick_count[team] += 1
            await ctx.respond(f"Team {team} has picked {killer}! ({state.pick_count[team]}/2 picks)", ephemeral=False)

            if state.pick_count[team] == 2:
                if team == "A":
                    # Team A finished picking, Team B starts
                    state.phase = "team_b_pick"
                    state.current_turn = "B"
                    await ctx.channel.send(
                        f"{state.team_b_role.mention}: Please pick your killers using `/pick killer:` (0/2 picks)\n"
                        f"Remaining killers: {', '.join(state.remaining_killers)}"
                    )
                else:
                    # Both teams finished picking, start final banning
                    state.phase = "final_banning"
                    state.current_turn = "A"
                    await ctx.channel.send(
                        f"Picking phase complete!\n"
                        f"Team A picks: {', '.join(state.picked_killers['A'])}\n"
                        f"Team B picks: {', '.join(state.picked_killers['B'])}\n\n"
                        f"Now banning until tiebreaker!\n"
                        f"{state.team_a_role.mention}: Ban a killer using `/bankiller killer:`\n"
                        f"Remaining killers: {', '.join(state.remaining_killers)}"
                    )
            else:
                # Same team continues picking
                await ctx.channel.send(
                    f"{draft_manager.get_team_role_mention(state, team)}: Please pick another killer using `/pick killer:` ({state.pick_count[team]}/2 picks)\n"
                    f"Remaining killers: {', '.join(state.remaining_killers)}"
                )
        else:
            await ctx.respond("Not in picking phase!", ephemeral=False)
        return

    # Handle Worst of the Worst draft system
    if isinstance(state, WorstOfTheWorstDraftState):
        if state.phase not in ["team_a_pick", "team_b_pick"]:
            await ctx.respond("Not in picking phase!", ephemeral=False)
            return

        if state.current_turn == "A" and state.phase != "team_a_pick":
            await ctx.respond("It's not Team A's turn to pick!", ephemeral=False)
            return
        if state.current_turn == "B" and state.phase != "team_b_pick":
            await ctx.respond("It's not Team B's turn to pick!", ephemeral=False)
            return

        if not draft_manager.user_has_team_role(ctx, state):
            await ctx.respond("You do not have permission to pick for your team right now.", ephemeral=False)
            return

        team = state.current_turn
        team_mention = draft_manager.get_team_role_mention(state, team)

        if killer not in state.remaining_killers:
            await ctx.respond("Invalid killer selection!", ephemeral=False)
            return

        state.picked_killers[team] = killer
        state.remaining_killers.remove(killer)

        if state.phase == "team_a_pick":
            # Team A picked, now Team B picks
            state.phase = "team_b_pick"
            state.current_turn = "B"
            await ctx.respond(
                f"{team_mention} has picked {killer}!\n"
                f"{state.team_b_role.mention}: Please pick your killer using `/pick killer:`",
                ephemeral=False
            )
        else:
            # Team B picked, now start banning phase
            state.phase = "banning"
            state.current_turn = "A"  # Team A starts banning
            await ctx.respond(
                f"{team_mention} has picked {killer}!\n\n"
                f"**Both teams have picked!**\n"
                f"{state.team_a_role.mention} pick: {state.picked_killers['A']}\n"
                f"{state.team_b_role.mention} pick: {state.picked_killers['B']}\n\n"
                f"Now starting the banning phase!\n"
                f"Remaining killers: {', '.join(state.remaining_killers)}\n"
                f"{state.team_a_role.mention}: Ban a killer using `/bankiller killer:`",
                ephemeral=False
            )
        return

    # Handle regular draft system
    if state.phase != "picking":
        await ctx.respond("Not in picking phase!", ephemeral=False)
        return
    if not draft_manager.user_has_team_role(ctx, state):
        await ctx.respond("You do not have permission to pick for your team right now.", ephemeral=False)
        return
    team = state.current_turn
    team_mention = draft_manager.get_team_role_mention(state, team)
    if killer not in state.remaining_killers:
        await ctx.respond("Invalid killer selection!", ephemeral=False)
        return
    state.picked_killers[team] = killer
    state.remaining_killers.remove(killer)
    # Set up map picking phase
    state.phase = "map_picking"
    state.remaining_maps = killer_map_pools[killer].copy()
    await ctx.respond(
        f"{team_mention} has picked {killer}!\n"
        f"Now pick a map from: {', '.join(state.remaining_maps)} using `/pickmap map_name:`",
        ephemeral=False
    )


@bot.slash_command(description="Pick a map for your team")
@discord.option("map_name", description="Map to pick", autocomplete=map_autocomplete)
async def pickmap(ctx, map_name: str):
    """Pick a map for your team."""
    state = draft_manager.get_state(ctx)
    if not state or state.phase != "map_picking":
        await ctx.respond("Not in map picking phase!", ephemeral=False)
        return
    if not draft_manager.user_has_team_role(ctx, state):
        await ctx.respond("You do not have permission to pick a map for your team right now.", ephemeral=False)
        return
    team = state.current_turn
    killer = state.picked_killers[team]
    valid_maps = killer_map_pools[killer]
    if map_name not in valid_maps:
        await ctx.respond(f"Invalid map selection! Choose from: {', '.join(valid_maps)}", ephemeral=False)
        return
    state.picked_maps[team] = map_name
    await ctx.respond(f"{draft_manager.get_team_role_mention(state, team)} has picked map: {map_name}", ephemeral=False)
    if state.current_turn == "A":
        # Team B picks killer next
        state.phase = "picking"
        state.current_turn = "B"
        await ctx.channel.send(
            f"{state.team_b_role.mention}: Please pick your killer using `/pick killer:`"
        )
    else:
        # Both picks done, move to tiebreaker phase
        state.phase = "tiebreaker"
        state.current_turn = "A"
        await ctx.channel.send(
            f"Both teams have picked!\n"
            f"{state.team_a_role.mention} pick: {state.picked_killers['A']} : {state.picked_maps['A']}\n"
            f"{state.team_b_role.mention} pick: {state.picked_killers['B']} : {state.picked_maps['B']}\n"
            f"---\n"
            f"Starting tiebreaker killer banning phase!\n"
            f"Remaining killers: {', '.join(state.remaining_killers)}\n"
            f"{state.team_a_role.mention}: Ban a killer using `/bankiller killer:`"
        )


@bot.slash_command(description="Ban a killer from the remaining pool")
@discord.option("killer", description="Killer to ban", autocomplete=killer_autocomplete)
async def bankiller(ctx, killer: str):
    """Ban a killer from the remaining pool."""
    state = draft_manager.get_state(ctx)
    if not state:
        await ctx.respond("No draft in progress.", ephemeral=False)
        return

    from draft.states import FinalsDraftState, WorstOfTheWorstDraftState

    # Handle Finals draft system
    if isinstance(state, FinalsDraftState):
        if not draft_manager.user_has_team_role(ctx, state):
            await ctx.respond("You do not have permission to ban a killer for your team right now.", ephemeral=False)
            return

        if killer not in state.remaining_killers:
            await ctx.respond("Invalid killer selection!", ephemeral=False)
            return

        team = state.current_turn

        # Check if we're in the initial banning phase (3 bans each)
        if state.phase in ["team_a_ban", "team_b_ban"]:
            state.remaining_killers.remove(killer)
            state.banned_killers[team].append(killer)
            state.ban_count[team] += 1
            await ctx.respond(f"Team {team} has banned {killer}! ({state.ban_count[team]}/3 bans)", ephemeral=False)

            if state.ban_count[team] == 3:
                if team == "A":
                    # Team A finished banning, Team B starts
                    state.phase = "team_b_ban"
                    state.current_turn = "B"
                    await ctx.channel.send(
                        f"{state.team_b_role.mention}: Please ban your killers using `/bankiller killer:` (0/3 bans)\n"
                        f"Remaining killers: {', '.join(state.remaining_killers)}"
                    )
                else:
                    # Both teams finished banning, start picking
                    state.phase = "team_a_pick"
                    state.current_turn = "A"
                    await ctx.channel.send(
                        f"Banning phase complete!\n"
                        f"Team A banned: {', '.join(state.banned_killers['A'])}\n"
                        f"Team B banned: {', '.join(state.banned_killers['B'])}\n\n"
                        f"{state.team_a_role.mention}: Please pick your first killer using `/pick killer:`\n"
                        f"Remaining killers: {', '.join(state.remaining_killers)}"
                    )
            else:
                # Same team continues banning
                await ctx.channel.send(
                    f"{draft_manager.get_team_role_mention(state, team)}: Please ban another killer using `/bankiller killer:` ({state.ban_count[team]}/3 bans)\n"
                    f"Remaining killers: {', '.join(state.remaining_killers)}"
                )

        # Handle final banning phase (ban till tiebreaker)
        elif state.phase == "final_banning":
            state.remaining_killers.remove(killer)
            state.banned_killers[team].append(killer)
            await ctx.respond(f"Team {team} has banned {killer}!", ephemeral=False)

            if len(state.remaining_killers) == 1:
                # Only one killer left, assign as tiebreaker
                state.tiebreaker_killer = state.remaining_killers[0]
                state.phase = "done"
                summary_msg = await ctx.channel.send(
                    f"--- Finals Draft Results ---\n"
                    f"Team A picks: {', '.join(state.picked_killers['A'])}\n"
                    f"Team B picks: {', '.join(state.picked_killers['B'])}\n"
                    f"Tiebreaker: {state.tiebreaker_killer}"
                )
                await summary_msg.pin()
            else:
                # Alternate teams for next ban
                state.current_turn = "B" if state.current_turn == "A" else "A"
                current_team_mention = draft_manager.get_team_role_mention(state, state.current_turn)
                await ctx.channel.send(
                    f"{current_team_mention}: Ban a killer from the remaining pool using `/bankiller killer:`\n"
                    f"Remaining killers: {', '.join(state.remaining_killers)}"
                )
        else:
            await ctx.respond("Not in killer banning phase.", ephemeral=False)
        return

    # Handle Worst of the Worst draft system
    if isinstance(state, WorstOfTheWorstDraftState):
        if state.phase != "banning":
            await ctx.respond("Not in killer banning phase.", ephemeral=False)
            return

        if not draft_manager.user_has_team_role(ctx, state):
            await ctx.respond("You do not have permission to ban a killer for your team right now.", ephemeral=False)
            return

        if killer not in state.remaining_killers:
            await ctx.respond("Invalid killer selection!", ephemeral=False)
            return

        state.remaining_killers.remove(killer)
        state.banned_killers.append(killer)
        await ctx.respond(f"Killer {killer} has been banned!", ephemeral=False)

        # Check if only one killer remains
        if len(state.remaining_killers) == 1:
            # Only one killer left, assign as tiebreaker
            state.tiebreaker_killer = state.remaining_killers[0]
            state.phase = "done"
            summary_msg = await ctx.channel.send(
                f"--- Worst of the Worst Draft Results ---\n"
                f"{state.team_a_role.mention} pick: {state.picked_killers['A']}\n"
                f"{state.team_b_role.mention} pick: {state.picked_killers['B']}\n"
                f"Tiebreaker: {state.tiebreaker_killer}"
            )
            await summary_msg.pin()
        else:
            # Alternate teams for next ban
            state.current_turn = "B" if state.current_turn == "A" else "A"
            current_team_mention = draft_manager.get_team_role_mention(state, state.current_turn)
            await ctx.channel.send(
                f"{current_team_mention}: Ban a killer from the remaining pool using `/bankiller killer:`\n"
                f"Remaining killers: {', '.join(state.remaining_killers)}"
            )
        return

    # Handle regular draft system
    if state.phase not in ["banning", "tiebreaker"]:
        await ctx.respond("Not in killer banning phase.", ephemeral=False)
        return
    if not draft_manager.user_has_team_role(ctx, state):
        await ctx.respond("You do not have permission to ban a killer for your team right now.", ephemeral=False)
        return
    if killer not in state.remaining_killers:
        await ctx.respond("Invalid killer selection!", ephemeral=False)
        return
    state.remaining_killers.remove(killer)
    state.banned_killers.append(killer)
    await ctx.respond(f"Killer {killer} has been banned!", ephemeral=False)

    if state.phase == "banning":
        state.ban_round += 1
        if state.ban_round <= 4:
            # Alternate teams
            state.current_turn = "B" if state.current_turn == "A" else "A"
            current_team_mention = draft_manager.get_team_role_mention(state, state.current_turn)
            await ctx.channel.send(
                f"{current_team_mention}: Ban a killer from the remaining pool using `/bankiller killer:`\n"
                f"Remaining killers: {', '.join(state.remaining_killers)}"
            )
        else:
            # Move to picking phase
            state.phase = "picking"
            state.current_turn = "A"
            await ctx.channel.send(
                f"Banning complete!\n"
                f"{state.team_a_role.mention}: Please pick your killer using `/pick killer:`\n"
                f"Remaining killers: {', '.join(state.remaining_killers)}"
            )
    elif state.phase == "tiebreaker":
        if len(state.remaining_killers) > 1:
            # Alternate teams
            state.current_turn = "B" if state.current_turn == "A" else "A"
            current_team_mention = draft_manager.get_team_role_mention(state, state.current_turn)
            await ctx.channel.send(
                f"{current_team_mention}: Ban a killer from the remaining pool using `/bankiller killer:`\n"
                f"Remaining killers: {', '.join(state.remaining_killers)}"
            )
        else:
            # Only one killer left, assign as tiebreaker
            state.tiebreaker_killer = state.remaining_killers[0]
            state.phase = "done"
            summary_msg = await ctx.channel.send(
                f"--- Draft Results ---\n"
                f"{state.team_a_role.mention} pick: {state.picked_killers['A']} : {state.picked_maps['A']}\n"
                f"{state.team_b_role.mention} pick: {state.picked_killers['B']} : {state.picked_maps['B']}\n"
                f"Tiebreaker pick: {state.tiebreaker_killer}"
            )
            await summary_msg.pin()


@bot.slash_command(description="Show the current draft status")
async def status(ctx):
    """Show the current draft status."""
    state = draft_manager.get_state(ctx)
    if not state:
        await ctx.respond("No draft in progress.", ephemeral=True)
        return
    embed = discord.Embed(title="Draft Status")
    embed.add_field(name="Phase", value=state.phase.capitalize())
    embed.add_field(name="Current Turn", value=draft_manager.get_team_role_mention(state, state.current_turn))

    from draft.states import FinalsDraftState

    # Handle Finals draft format
    if isinstance(state, FinalsDraftState):
        embed.add_field(
            name="Picked Killers",
            value=f"{state.team_a_role.mention}: {', '.join(state.picked_killers['A']) if state.picked_killers['A'] else 'None'}\n{state.team_b_role.mention}: {', '.join(state.picked_killers['B']) if state.picked_killers['B'] else 'None'}",
            inline=False
        )
        embed.add_field(
            name="Banned Killers",
            value=f"{state.team_a_role.mention}: {', '.join(state.banned_killers['A']) if state.banned_killers['A'] else 'None'}\n{state.team_b_role.mention}: {', '.join(state.banned_killers['B']) if state.banned_killers['B'] else 'None'}",
            inline=False
        )
        embed.add_field(
            name="Ban/Pick Progress",
            value=f"Team A: {state.ban_count['A']}/3 bans, {state.pick_count['A']}/2 picks\nTeam B: {state.ban_count['B']}/3 bans, {state.pick_count['B']}/2 picks",
            inline=False
        )
    else:
        # Handle regular draft formats
        embed.add_field(
            name="Picked Killers",
            value=f"{state.team_a_role.mention}: {state.picked_killers['A']}\n{state.team_b_role.mention}: {state.picked_killers['B']}",
            inline=False
        )
        if hasattr(state, 'picked_maps'):
            embed.add_field(
                name="Picked Maps",
                value=f"{state.team_a_role.mention}: {state.picked_maps['A']}\n{state.team_b_role.mention}: {state.picked_maps['B']}",
                inline=False
            )

    embed.add_field(name="Remaining Killers", value=", ".join(state.remaining_killers), inline=False)
    if hasattr(state, 'remaining_maps') and state.remaining_maps:
        embed.add_field(name="Remaining Maps", value=", ".join(state.remaining_maps), inline=False)
    if state.tiebreaker_killer:
        if hasattr(state, 'tiebreaker_map') and state.tiebreaker_map:
            embed.add_field(
                name="Tiebreaker",
                value=f"{state.tiebreaker_killer} : {state.tiebreaker_map}",
                inline=False
            )
        else:
            embed.add_field(
                name="Tiebreaker",
                value=f"{state.tiebreaker_killer}",
                inline=False
            )
    await ctx.respond(embed=embed, ephemeral=False)


@bot.slash_command(description="Reset the draft in this channel")
async def reset(ctx):
    """Reset the draft in this channel."""
    draft_manager.clear_state(ctx)
    await ctx.respond("Draft reset!", ephemeral=False)


# --- Information Commands ---

def get_info_command_markdown(command_key: str, title: str) -> str:
    """Load markdown content for an info command from web UI data."""
    info_commands = load_info_commands()
    content = info_commands.get(command_key, "").strip()
    if content:
        return content
    return (
        f"**{title}** has not been configured yet.\n"
        f"Use the Web UI **Info Commands** page to add markdown content for `/{command_key}`."
    )

@bot.slash_command(description="Show the official roster rules.")
async def rosterinfo(ctx):
    """Show roster information."""
    await ctx.defer(ephemeral=False)
    content = get_info_command_markdown("roster", "Roster info")
    await send_content(ctx, content)


@bot.slash_command(description="Show the official league info.")
async def leagueinfo(ctx):
    """Show league information."""
    await ctx.defer(ephemeral=False)
    content = get_info_command_markdown("leagueinfo", "League info")
    await send_content(ctx, content)


@bot.slash_command(description="Show the official streaming info.")
async def streaming(ctx):
    """Show streaming information."""
    await ctx.defer(ephemeral=False)
    content = get_info_command_markdown("streaming", "Streaming info")
    await send_content(ctx, content)


@bot.slash_command(description="Show the official player conduct rules.")
async def playerconduct(ctx):
    """Show player conduct rules."""
    await ctx.defer(ephemeral=False)
    content = get_info_command_markdown("playerconduct", "Player conduct")
    await send_content(ctx, content)


@bot.slash_command(description="Show the official penalities info.")
async def penalities(ctx):
    """Show penalties information."""
    await ctx.defer(ephemeral=False)
    content = get_info_command_markdown("penalities", "Penalties")
    await send_content(ctx, content)


@bot.slash_command(description="Show the official match setup info.")
async def setup(ctx):
    """Show match setup information."""
    await ctx.defer(ephemeral=False)
    content = get_info_command_markdown("setup", "Match setup")
    await send_content(ctx, content)


@bot.slash_command(description="Show the official match scoring rules.")
async def scoring(ctx):
    """Show scoring rules."""
    await ctx.defer(ephemeral=False)
    content = get_info_command_markdown("scoring", "Scoring")
    await send_content(ctx, content)


@bot.slash_command(description="Show the latest killer list message.")
async def killer_list(ctx):
    """Show the latest killer list message."""
    interaction_ok = True
    try:
        await ctx.defer(ephemeral=False)
    except discord.NotFound:
        interaction_ok = False

    async def _send_killer_list_message(content: str, *, ephemeral: bool = False):
        if interaction_ok:
            return await ctx.followup.send(content, ephemeral=ephemeral)
        if not ephemeral:
            return await ctx.channel.send(content)
        return None

    channel = bot.get_channel(KILLER_LIST_CHANNEL_ID)
    if channel is None:
        await _send_killer_list_message("Killer list channel not found.", ephemeral=True)
        return

    try:
        messages = [message async for message in channel.history(limit=1)]
        if not messages:
            await _send_killer_list_message("No messages found in the killer list channel.", ephemeral=True)
            return
        latest_message = messages[0]
        await _send_killer_list_message(latest_message.content or "*No text content found in the latest message.*", ephemeral=False)
    except Exception as e:
        await _send_killer_list_message(f"Error fetching message: {e}", ephemeral=True)


@bot.slash_command(description="Show the latest ping info from the ping rules channel.")
async def pinginfo(ctx):
    """Show ping information."""
    await ctx.defer(ephemeral=False)
    content = get_info_command_markdown("pinginfo", "Ping info")
    await send_content(ctx, content)


# --- Staff Commands ---

@bot.slash_command(description="Stop and reset the draft in this channel (Staff only)")
async def stopdraft(ctx):
    """Stop and reset the draft."""
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return
    draft_manager.clear_state(ctx)
    await ctx.respond("Draft has been stopped and reset by Staff.", ephemeral=False)


@bot.slash_command(description="Send an announcement to the announcements channel.")
async def announce(ctx, announcement: discord.Option(str, "The announcement to send")):
    """Send an announcement."""
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return

    channel = bot.get_channel(ANNOUNCE_CHANNEL_ID)
    if channel is None:
        await ctx.respond("Announcement channel not found.", ephemeral=True)
        return

    await channel.send(announcement)
    await ctx.respond("Announcement sent!", ephemeral=True)


@bot.slash_command(description="Send an announcement to the test announcements channel.")
async def announce_test(ctx, announcement: discord.Option(str, "The announcement to send")):
    """Send a test announcement."""
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return

    channel = bot.get_channel(ANNOUNCE_TEST_CHANNEL_ID)
    if channel is None:
        await ctx.respond("Test announcement channel not found.", ephemeral=True)
        return

    await channel.send(announcement)
    await ctx.respond("Test announcement sent!", ephemeral=True)


@bot.slash_command(
    name="send_message_by_id",
    description="Send a message (by ID) from this channel to another channel."
)
@discord.option("message_id", str, description="The ID of the message to send")
@discord.option("channel", discord.TextChannel, description="The channel to send the message to")
async def send_message_by_id(
    ctx: discord.ApplicationContext,
    message_id: str,
    channel: discord.TextChannel
):
    """Send a message by ID to another channel."""
    try:
        message_id_int = int(message_id)
    except ValueError:
        await ctx.respond("❌ Please provide a valid message ID (numbers only).", ephemeral=True)
        return

    try:
        # Fetch the message from the current channel
        message = await ctx.channel.fetch_message(message_id_int)
    except discord.NotFound:
        await ctx.respond(f"❌ Message with ID `{message_id}` not found in this channel.", ephemeral=True)
        return

    await channel.send(
        f"{message.content}"
    )
    await ctx.respond(f"✅ Message sent to {channel.mention}", ephemeral=True)


@bot.slash_command(
    name="textimage",
    description="Generate an image with text and an optional killer/survivor image"
)
async def textimage(
    ctx: discord.ApplicationContext,
    text: discord.Option(str, "Your message", required=True),
    side_image: discord.Option(str, "Image to use", choices=["killer", "survivor", "none"], required=True, default="none"),
    side: discord.Option(str, "Side for the image", choices=["left", "right"], required=False, default="left")
):
    """Generate a text image."""
    output_path = f"/tmp/textimage_{ctx.author.id}.png"
    side_image_path = None
    if side_image == "killer":
        side_image_path = KILLER_IMAGE_PATH
    elif side_image == "survivor":
        side_image_path = SURVIVOR_IMAGE_PATH
    else:  # none
        side_image_path = None

    try:
        text_on_image(
            text=text,
            output_path=output_path,
            side_image_path=side_image_path,
            side=side,
        )
        await ctx.respond("Here's your image:", file=discord.File(output_path))
    except Exception as e:
        await ctx.respond(f"Failed to generate image: {e}", ephemeral=True)
    finally:
        if os.path.exists(output_path):
            os.remove(output_path)


@bot.slash_command(description="How picks and bans work in the draft system.")
async def howto(ctx):
    """Show draft instructions."""
    instructions = (
        "# How the Draft Picks and Bans Work:\n"
        "## 1. Star Rating Selection:\n"
        "   - A staff member starts the draft and selects the killer star rating group for this match.\n"
        "   - The available killers for that star rating will be shown.\n"
        "## 2. Team Assignment: \n"
        "   - Teams are assigned **FIRST** or **SECOND** pick randomly.\n"
        "## 3. Picks and Bans: \n"
        "   - The draft alternates between teams for picks and bans.\n"
        "   - When it's your team's turn, use `/pick killer: KillerName` to pick a killer for your team.\n"
        "   - If bans are enabled, use `/ban killer: KillerName` to ban a killer from being picked by either team.\n"
        "   - Once a killer is picked or banned, they are removed from the available pool.\\n"
        "## 4. Turn Order: \n"
        "   - The bot will tag your team when it's your turn to pick or ban.\n"
        "   - Follow the prompts and only pick or ban when it's your team's turn.\n"
        "## 5. Completion:\n"
        "   - The draft continues until all picks and bans are finished.\n"
        "   - The bot will display the final team lineups and banned killers.\n\n"
        "If you have questions, ask a staff member for help or use `/howto` again!"
    )
    await ctx.respond(instructions, ephemeral=True)


@bot.slash_command(description="Show the latest picks and bans message.")
async def picksandbans(ctx):
    """Show picks and bans information."""
    channel = bot.get_channel(1314633111971172352)
    if channel is None:
        await ctx.respond("Picks and bans channel not found.", ephemeral=True)
        return
    try:
        messages = [message async for message in channel.history(limit=1)]
        if not messages:
            await ctx.respond("No messages found in the picks and bans channel.", ephemeral=True)
            return
        latest_message = messages[0]
        await ctx.respond(latest_message.content or "*No text content found in the latest message.*", ephemeral=False)
    except Exception as e:
        await ctx.respond(f"Error fetching message: {e}", ephemeral=True)


# Optional: Owner-only shutdown command
@bot.slash_command(description="Shutdown the bot (owner only)")
async def shutdown(ctx):
    """Shutdown the bot."""
    if await bot.is_owner(ctx.author):
        await ctx.respond("Shutting down the bot...", ephemeral=True)
        await bot.close()
    else:
        await ctx.respond("Only the bot owner can use this command.", ephemeral=True)


# --- Run the bot ---
if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)