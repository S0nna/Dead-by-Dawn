"""
Message fetching and caching utilities.
"""

import discord
from typing import Union, List, Optional
from data.manager import message_cache, format_content


async def fetch_and_cache_message(bot, message_id: int, guild: Optional[discord.Guild] = None) -> Union[str, List[str]]:
    """Fetch a message by ID and cache it - search through all channels, threads, and forum posts."""
    # Search in the provided guild, or all guilds if none provided
    guilds_to_search = [guild] if guild else bot.guilds

    for guild_obj in guilds_to_search:
        if guild_obj is None:
            continue

        # Search all text channels
        for channel in guild_obj.text_channels:
            try:
                message = await channel.fetch_message(message_id)
                content = message.content or "*No text content found in the message.*"
                formatted = format_content(content)
                message_cache[message_id] = formatted
                return formatted
            except (discord.NotFound, discord.Forbidden):
                continue

        # Search all active threads
        for thread in guild_obj.threads:
            try:
                message = await thread.fetch_message(message_id)
                content = message.content or "*No text content found in the message.*"
                formatted = format_content(content)
                message_cache[message_id] = formatted
                return formatted
            except (discord.NotFound, discord.Forbidden):
                continue

        # Search forum channels and their threads (including archived)
        for channel in guild_obj.channels:
            if isinstance(channel, discord.ForumChannel):
                try:
                    # Try active threads in forum
                    for thread in channel.threads:
                        try:
                            message = await thread.fetch_message(message_id)
                            content = message.content or "*No text content found in the message.*"
                            formatted = format_content(content)
                            message_cache[message_id] = formatted
                            return formatted
                        except (discord.NotFound, discord.Forbidden):
                            continue

                    # Try archived threads (older posts)
                    async for thread in channel.archived_threads(limit=None):
                        try:
                            message = await thread.fetch_message(message_id)
                            content = message.content or "*No text content found in the message.*"
                            formatted = format_content(content)
                            message_cache[message_id] = formatted
                            return formatted
                        except (discord.NotFound, discord.Forbidden):
                            continue
                except (discord.Forbidden, AttributeError, TypeError):
                    pass

    return f"Error: Message with ID {message_id} not found."


async def fetch_message_by_id(bot, message_id: int, guild: Optional[discord.Guild] = None) -> Union[str, List[str]]:
    """Fetch a message by ID - check cache first, then fetch if needed."""
    # Check cache first
    if message_id in message_cache:
        return message_cache[message_id]

    # Not in cache, fetch and cache it
    return await fetch_and_cache_message(bot, message_id, guild)


async def send_content(ctx, content: Union[str, List[str]]):
    """Helper to send content, handling length limits by splitting into multiple messages."""
    if isinstance(content, list):
        # Multiple chunks - send first as followup, rest as regular messages
        await ctx.followup.send(content[0], ephemeral=False)
        # Send remaining chunks as regular messages
        for chunk in content[1:]:
            await ctx.channel.send(chunk)
    else:
        # Single message
        await ctx.followup.send(content, ephemeral=False)