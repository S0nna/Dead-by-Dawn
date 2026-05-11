"""
Twitch integration for live stream notifications.
"""

import asyncio
import aiohttp
import datetime
from typing import Dict, Optional
from config.constants import (
    TWITCH_CLIENT_ID, TWITCH_CLIENT_SECRET,
    DISCORD_NOTIFICATION_CHANNEL_ID, PARTNERED_NOTIFICATION_CHANNEL_ID
)


class TwitchNotifier:
    """Handles Twitch live stream notifications."""

    def __init__(self, bot):
        self.bot = bot
        self.oauth_token: Optional[str] = None
        self.oauth_expiry: float = 0
        self.live_status: Dict[str, bool] = {}  # {channel_name: bool}
        self.last_notified: Dict[str, datetime.datetime] = {}  # {channel_name: datetime}

    async def get_oauth_token(self):
        """Refresh Twitch OAuth token."""
        url = "https://id.twitch.tv/oauth2/token"
        data = {
            "client_id": TWITCH_CLIENT_ID,
            "client_secret": TWITCH_CLIENT_SECRET,
            "grant_type": "client_credentials"
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=data) as resp:
                if resp.status == 200:
                    result = await resp.json()
                    self.oauth_token = result["access_token"]
                    self.oauth_expiry = asyncio.get_event_loop().time() + result["expires_in"] - 60
                    print(f"Twitch OAuth token refreshed, expires in {result['expires_in']}s")
                else:
                    error_text = await resp.text()
                    print(f"Failed to get Twitch OAuth token: {resp.status} {error_text}")
                    self.oauth_token = None
                    self.oauth_expiry = 0

    async def check_stream_status(self, channel_name: str) -> bool:
        """Check if a Twitch channel is currently live."""
        if not self.oauth_token or asyncio.get_event_loop().time() > self.oauth_expiry:
            await self.get_oauth_token()

        url = "https://api.twitch.tv/helix/streams"
        headers = {
            "Client-ID": TWITCH_CLIENT_ID,
            "Authorization": f"Bearer {self.oauth_token}"
        }
        params = {"user_login": channel_name}

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, params=params) as resp:
                if resp.status != 200:
                    print(f"Failed to fetch Twitch data for {channel_name}: {resp.status}")
                    return False
                data = await resp.json()
                streams = data.get("data", [])
                return bool(streams)

    async def get_stream_info(self, channel_name: str) -> Optional[Dict]:
        """Get stream information for a live channel."""
        if not self.oauth_token or asyncio.get_event_loop().time() > self.oauth_expiry:
            await self.get_oauth_token()

        url = "https://api.twitch.tv/helix/streams"
        headers = {
            "Client-ID": TWITCH_CLIENT_ID,
            "Authorization": f"Bearer {self.oauth_token}"
        }
        params = {"user_login": channel_name}

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, params=params) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                streams = data.get("data", [])
                return streams[0] if streams else None

    async def notify_live_stream(self, channel_name: str, stream_info: Dict):
        """Send notification for a live stream."""
        game = stream_info.get("game_name", "Unknown Game")
        title = stream_info.get("title", "")
        now = datetime.datetime.now()

        # Determine target channel
        if channel_name.lower() == "deadbydawnofficial":
            target_channel = self.bot.get_channel(DISCORD_NOTIFICATION_CHANNEL_ID)
            ping = "@everyone "
        else:
            target_channel = self.bot.get_channel(PARTNERED_NOTIFICATION_CHANNEL_ID)
            ping = ""

        if target_channel:
            message = (
                f":red_circle: {ping}**{channel_name}** is live playing **{game}**!\n"
                f"Title: {title}\n"
                f"https://twitch.tv/{channel_name}"
            )
            await target_channel.send(message)
            self.last_notified[channel_name] = now

    async def run_notifier(self):
        """Main notification loop."""
        await self.bot.wait_until_ready()
        channel = self.bot.get_channel(DISCORD_NOTIFICATION_CHANNEL_ID)
        if not channel:
            print(f"Error: Discord channel {DISCORD_NOTIFICATION_CHANNEL_ID} not found!")
            return

        while not self.bot.is_closed():
            try:
                from data.manager import load_channels
                current_channels = load_channels()

                # Remove channels no longer in the list
                for ch in list(self.live_status.keys()):
                    if ch not in current_channels:
                        self.live_status.pop(ch, None)
                        self.last_notified.pop(ch, None)

                for channel_name in current_channels:
                    is_live = await self.check_stream_status(channel_name)
                    was_live = self.live_status.get(channel_name, False)
                    last_time = self.last_notified.get(channel_name)

                    if is_live and not was_live:
                        if not last_time or (datetime.datetime.now() - last_time).total_seconds() > 3600:
                            stream_info = await self.get_stream_info(channel_name)
                            if stream_info:
                                await self.notify_live_stream(channel_name, stream_info)

                    self.live_status[channel_name] = is_live

                await asyncio.sleep(60)
            except Exception as e:
                print(f"Twitch monitoring error: {str(e)}")
                await asyncio.sleep(30)