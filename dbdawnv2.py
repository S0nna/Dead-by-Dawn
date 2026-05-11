# -*- coding: utf-8 -*-
import discord
from discord import option
import asyncio, re, unicodedata, os, datetime, aiohttp, random, json
from collections import defaultdict
from PIL import Image, ImageDraw, ImageFont


intents = discord.Intents.default()
intents.messages = True
intents.message_content = True
intents.guilds = True  # Needed to fetch roles

bot = discord.Bot(intents=intents)

# --- PyCord Setup --- 
active_views = {}

# --- Discord IDs for Commands ---
COMMISIONNER_ROLE_ID = 1324552697206018098
INFO_CHANNEL_ID = 1366478329112428664
PARENT_THREAD_ID = 1445302974544089159  # Parent thread (always constant)
ROSTER_THREAD_ID = 1383170361591468092
LEAGUEINFO_THREAD_ID = 1383170523147800691
STREAMING_THREAD_ID = 1383170665934491851
ANNOUNCE_CHANNEL_ID = 1259620793239994459
SPORTSMANSHIP_THREAD_ID = 1383170206754406550
PENALTIES_THREAD_ID = 1383169765497110759
ANNOUNCE_TEST_CHANNEL_ID = 1341136670413819905
MATCH_SETUP_THREAD_ID = 1383169479865012344
SCORING_THREAD_ID = 1383169203237818529
PING_INFO_CHANNEL_ID = 1383182939461910649
KILLER_LIST_CHANNEL_ID = 1386851528899301488

# --- Message ID Storage ---
MESSAGE_IDS_FILE = "message_ids.json"

# Default message IDs (used as fallback if JSON file doesn't exist)
# These are the original thread IDs, but we'll treat them as message IDs
DEFAULT_MESSAGE_IDS = {
    "roster": ROSTER_THREAD_ID,
    "leagueinfo": LEAGUEINFO_THREAD_ID,
    "streaming": STREAMING_THREAD_ID,
    "playerconduct": SPORTSMANSHIP_THREAD_ID,
    "penalities": PENALTIES_THREAD_ID,
    "setup": MATCH_SETUP_THREAD_ID,
    "scoring": SCORING_THREAD_ID,
    "pinginfo": PING_INFO_CHANNEL_ID,
}

def load_message_ids():
    """Load message IDs from JSON file, or return defaults if file doesn't exist."""
    if os.path.exists(MESSAGE_IDS_FILE):
        try:
            with open(MESSAGE_IDS_FILE, "r") as f:
                data = json.load(f)
                # Merge with defaults to ensure all keys exist
                result = DEFAULT_MESSAGE_IDS.copy()
                result.update(data)
                return result
        except Exception as e:
            print(f"Error loading message IDs: {e}")
            return DEFAULT_MESSAGE_IDS.copy()
    else:
        # Create file with defaults
        save_message_ids(DEFAULT_MESSAGE_IDS.copy())
        return DEFAULT_MESSAGE_IDS.copy()

def save_message_ids(message_ids):
    """Save message IDs to JSON file."""
    try:
        with open(MESSAGE_IDS_FILE, "w") as f:
            json.dump(message_ids, f, indent=2)
    except Exception as e:
        print(f"Error saving message IDs: {e}")

# Load message IDs at startup
message_ids = load_message_ids()

# --- Message Content Cache ---
message_cache = {}  # {message_id: content (or list of chunks)}

# --- Twitch API Credentials and Settings ---
TWITCH_CLIENT_ID = os.getenv("TWITCH_CLIENT_ID", "")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET", "")
DISCORD_NOTIFICATION_CHANNEL_ID = 1327732829957656669  # <-- Replace with your Discord channel ID for notifications
PARTNERED_NOTIFICATION_CHANNEL_ID = 1483148235336974428  # Channel for partnered leagues

CHANNELS_FILE = "channels.txt"

def text_on_image(
    text,
    output_path,
    font_path="font.otf",
    font_size=80,
    text_color=(255, 255, 255, 255),
    box_color=(0, 0, 0, 128),
    box_shape="rounded_rectangle",
    corner_radius=20,
    padding_left=15,
    padding_right=15,
    padding_top=30,
    padding_bottom=40,
    side_image_path=None,
    side="left",
    side_image_scale=1.0,
    side_image_padding=20,
    image_text_spacing=20,
):
    background_path = "background.png"
    background = Image.open(background_path).convert("RGBA")
    bg_width, bg_height = background.size

    font = ImageFont.truetype("font.otf", font_size)
    dummy_draw = ImageDraw.Draw(background)
    text_bbox = dummy_draw.textbbox((0, 0), text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]

    # Double left/right padding if no icon
    if not side_image_path:
        padding_left *= 2
        padding_right *= 2

    extra_left = 0
    extra_right = 0
    side_img_resized = None
    side_img_width = 0

    if side_image_path:
        side_img = Image.open(side_image_path).convert("RGBA")
        target_height = int((text_height + padding_top + padding_bottom - 2 * side_image_padding) * side_image_scale)
        aspect_ratio = side_img.width / side_img.height
        side_img_resized = side_img.resize((int(target_height * aspect_ratio), target_height))
        side_img_width = side_img_resized.width
        if side == "left":
            extra_left = side_img_width + image_text_spacing + 2 * side_image_padding
        else:  # right
            extra_right = side_img_width + image_text_spacing + 2 * side_image_padding

    box_width = text_width + padding_left + padding_right + extra_left + extra_right
    box_height = text_height + padding_top + padding_bottom

    x = (bg_width - box_width) // 2
    y = (bg_height - box_height) // 2

    crop_left = max(x - padding_left, 0)
    crop_top = max(y - padding_top, 0)
    crop_right = min(x + box_width + padding_right, bg_width)
    crop_bottom = min(y + box_height + padding_bottom, bg_height)
    cropped_bg = background.crop((crop_left, crop_top, crop_right, crop_bottom))

    box_x = padding_left
    box_y = padding_top
    box_coords = [box_x, box_y, box_x + box_width, box_y + box_height]

    overlay = Image.new("RGBA", cropped_bg.size, (255, 255, 255, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    if box_shape == "ellipse":
        overlay_draw.ellipse(box_coords, fill=box_color)
    elif box_shape == "rounded_rectangle":
        overlay_draw.rounded_rectangle(box_coords, radius=corner_radius, fill=box_color)
    else:
        overlay_draw.rectangle(box_coords, fill=box_color)

    combined = Image.alpha_composite(cropped_bg, overlay)

    if side_img_resized:
        group_width = text_width + side_img_width + image_text_spacing
        content_x = box_x + ((box_width - padding_left - padding_right - group_width) // 2) + padding_left
        img_y = box_y + side_image_padding

        if side == "left":
            img_x = content_x
            text_x = img_x + side_img_width + image_text_spacing
        else:  # right
            text_x = content_x
            img_x = text_x + text_width + image_text_spacing

        combined.paste(side_img_resized, (img_x, img_y), side_img_resized)
    else:
        text_x = box_x + ((box_width - padding_left - padding_right - text_width) // 2) + padding_left

    text_y = box_y + padding_top
    combined_draw = ImageDraw.Draw(combined)
    combined_draw.text((text_x, text_y), text, font=font, fill=text_color)

    combined.save(output_path, format="PNG")

def load_channels():
    if not os.path.exists(CHANNELS_FILE):
        print(f"Warning: {CHANNELS_FILE} not found, no channels will be monitored.")
        return []
    with open(CHANNELS_FILE, "r") as f:
        return [line.strip().lower() for line in f if line.strip() and not line.startswith("#")]

twitch_oauth_token = None

twitch_oauth_expiry = 0

async def get_twitch_oauth_token():
    global twitch_oauth_token, twitch_oauth_expiry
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
                twitch_oauth_token = result["access_token"]
                twitch_oauth_expiry = asyncio.get_event_loop().time() + result["expires_in"] - 60
                print(f"Twitch OAuth token refreshed, expires in {result['expires_in']}s")
            else:
                error_text = await resp.text()
                print(f"Failed to get Twitch OAuth token: {resp.status} {error_text}")
                twitch_oauth_token = None
                twitch_oauth_expiry = 0

async def twitch_live_notifier(bot):
    await bot.wait_until_ready()
    channel = bot.get_channel(DISCORD_NOTIFICATION_CHANNEL_ID)
    if not channel:
        print(f"Error: Discord channel {DISCORD_NOTIFICATION_CHANNEL_ID} not found!")
        return
    live_status = {}  # {channel_name: bool}
    last_notified = {}  # {channel_name: datetime}
    while not bot.is_closed():
        try:
            current_channels = load_channels()
            for ch in list(live_status.keys()):
                if ch not in current_channels:
                    live_status.pop(ch, None)
                    last_notified.pop(ch, None)
            if not twitch_oauth_token or asyncio.get_event_loop().time() > twitch_oauth_expiry:
                await get_twitch_oauth_token()
            for channel_name in current_channels:
                url = "https://api.twitch.tv/helix/streams"
                headers = {
                    "Client-ID": TWITCH_CLIENT_ID,
                    "Authorization": f"Bearer {twitch_oauth_token}"
                }
                params = {"user_login": channel_name}
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=headers, params=params) as resp:
                        if resp.status != 200:
                            print(f"Failed to fetch Twitch data for {channel_name}: {resp.status}")
                            continue
                        data = await resp.json()
                        streams = data.get("data", [])
                        is_live = bool(streams)
                        now = datetime.datetime.now()
                        was_live = live_status.get(channel_name, False)
                        last_time = last_notified.get(channel_name)
                        if is_live and not was_live:
                            if not last_time or (now - last_time).total_seconds() > 3600:
                                stream = streams[0]
                                game = stream.get("game_name", "Unknown Game")
                                title = stream.get("title", "")
                                if channel_name.lower() == "deadbydawnofficial":
                                    target_channel = channel
                                    ping = "@everyone "
                                else:
                                    target_channel = bot.get_channel(PARTNERED_NOTIFICATION_CHANNEL_ID)
                                    ping = ""
                                message = (
                                    f":red_circle: {ping}**{channel_name}** is live playing **{game}**!\n"
                                    f"Title: {title}\n"
                                    f"https://twitch.tv/{channel_name}"
                                )
                                if target_channel:
                                    await target_channel.send(message)
                                last_notified[channel_name] = now
                        live_status[channel_name] = is_live
            await asyncio.sleep(60)
        except Exception as e:
            print(f"Twitch monitoring error: {str(e)}")
            await asyncio.sleep(30)


@bot.slash_command(description="Check the bot's latency.")
async def ping(ctx):
    latency_ms = bot.latency * 1000  # Convert seconds to milliseconds
    await ctx.respond(f"Pong! Latency: {latency_ms:.2f} ms")

# --- Updated KILLERS_BY_STAR with Season 4 killer list ---
KILLERS_BY_STAR = {
    5: [
        {"name": "Blight", "maps": ["Suffocation Pit I", "Blood Lodge"]},
        {"name": "Hillbilly", "maps": ["Blood Lodge", "Gas Heaven"]},
        {"name": "Nurse", "maps": ["Coal Tower I", "Father Campbell's Chapel"]},
        {"name": "Spirit", "maps": ["Wrecker's Yard", "Grim Pantry"]},
    ],
    4: [
        {"name": "Dark Lord", "maps": ["Wretched Shop", "Father Campbell's Chapel"]},
        {"name": "Deathslinger", "maps": ["Suffocation Pit I", "Azarov's Resting Place"]},
        {"name": "First", "maps": ["Suffocation Pit I", "Wretched Shop"]},
        {"name": "Krasue", "maps": ["Suffocation Pit I", "Blood Lodge"]},
        {"name": "Plague", "maps": ["Suffocaiton Pit I", "Azarov's Resting Place"]},
        {"name": "Singularity", "maps": ["Dead Dawg Saloon", "Azarov's Resting Place"]},
    ],
    3: [
        {"name": "Animatronic", "maps": ["Wrecker's Yard", "Dead Dawg Saloon"]},
        {"name": "Artist", "maps": ["Azarov's Resting Place", "Wrecker's Yard"]},
        {"name": "Clown", "maps": ["Wrecker's Yard", "Grim Pantry"]},
        {"name": "Ghoul", "maps": ["Blood Lodge", "Suffocation Pit I"]},
        {"name": "Huntress", "maps": ["Wrecker's Yard", "Dead Dawg Saloon"]},
        {"name": "Mastermind", "maps": ["Coal Tower I", "Wretched Shop"]},
        {"name": "Nightmare", "maps": ["Dead Dawg Saloon", "Wrecker's Yard"]},
        {"name": "Oni", "maps": ["Coal Tower I", "Dead Dawg Saloon"]},
    ],
    2: [
        {"name": "Demogorgon", "maps": ["Coal Tower I", "Thompson House"]},
        {"name": "Doctor", "maps": ["Wretched Shop", "Dead Dawg Saloon"]},
        {"name": "Unknown", "maps": ["Wrecker's Yard", "Wretched Shop"]},
        {"name": "Wraith", "maps": ["Midwich Elementary School", "Dead Dawg Saloon"]},
    ],
    1: [
        {"name": "Cannibal", "maps": ["Wrecker's Yard", "Dead Dawg Saloon"]},
        {"name": "Dredge", "maps": ["Midwich Elementary School", "Hawkin's National Laboratory"]},
        {"name": "Ghostface", "maps": ["Hawkin's National Laboratory", "Lery's Memorial Institute"]},
    ],
}

# --- Round System ---
ROUND_SYSTEM = {
    1: [
        "Nurse", "Hillbilly", "Blight", "Spirit", "Kaneki", "Dracula", "Houndmaster", 
        "Pyramid Head", "Plague", "Wesker", "Springtrap", "Freddy", "Doctor", "Nemesis", 
        "Pinhead", "Trickster", "Bubba", "Wraith", "Dredge", "Sadako", "Myers"
    ],
    2: [
        "Hillbilly", "Spirit", "Kaneki", "Singularity", "Pyramid Head", "Deathslinger", 
        "Unknown", "Huntress", "Xenomorph", "Artist", "Oni", "Demogorgon", "Vecna", 
        "Nemesis", "Legion", "Wraith", "Ghostface", "Dredge", "Pig"
    ],
    3: [
        "Nurse", "Blight", "Dracula", "Houndmaster", "Plague", "Wesker", "Xenomorph", 
        "Demogorgon", "Springtrap", "Huntress", "Oni", "Freddy", "Doctor", "Pinhead", 
        "Nemesis", "Trickster", "Bubba", "Ghostface", "Sadako"
    ],
    4: [
        "Singularity", "Houndmaster", "Pyramid Head", "Deathslinger", "Plague", 
        "Unknown", "Artist", "Huntress", "Demogorgon", "Freddy", "Oni", "Vecna", 
        "Pinhead", "Trickster", "Legion", "Dredge", "Pig", "Ghostface", "Myers"
    ],
    5: [
        "Nurse", "Spirit", "Kaneki", "Vecna", "Singularity", "Houndmaster", "Pyramid Head", 
        "Plague", "Deathslinger", "Unknown", "Artist", "Demogorgon", "Xenomorph", 
        "Legion", "Trickster", "Bubba", "Dredge"
    ],
    6: [
        "Hillbilly", "Blight", "Dracula", "Wesker", "Springtrap", "Freddy", "Huntress", 
        "Oni", "Wraith", "Nemesis", "Bubba", "Pinhead", "Doctor", "Pig", 
        "Myers", "Sadako"
    ],
    7: [
        "Nurse", "Hillbilly", "Blight", "Spirit", "Kaneki", "Dracula", "Singularity", 
        "Deathslinger", "Wesker", "Springtrap", "Unknown", "Xenomorph", "Artist", 
        "Doctor", "Vecna", "Legion", "Bubba", "Wraith", "Sadako", "Pig", "Myers"
    ],
}

# --- Worst of the Worst System ---
WORST_OF_THE_WORST = [
    {"name": "Nurse", "maps": ["Midwich Elementary School"]},
    {"name": "Spirit", "maps": ["Midwich Elementary School"]},
    {"name": "Dark Lord", "maps": ["RPD East Wing"]},
    {"name": "Ghoul", "maps": ["RPD East Wing"]},
    {"name": "Krasue", "maps": ["Léry's Memorial Institute"]},
    {"name": "Pyramid Head", "maps": ["Hawkins National Laboratory"]},
    {"name": "Freddy", "maps": ["Hawkins National Laboratory"]},
    {"name": "Chucky", "maps": ["Hawkins National Laboratory"]},
    {"name": "Bubba", "maps": ["Léry's Memorial Institute"]},
    {"name": "Sadako", "maps": ["Midwich Elementary School"]},
    {"name": "Unknown", "maps": ["Midwich Elementary School"]},
    {"name": "Dredge", "maps": ["Midwich Elementary School"]},
    {"name": "Ghostface", "maps": ["Léry's Memorial Institute"]},
    {"name": "Myers", "maps": ["Léry's Memorial Institute"]},
    {"name": "Pinhead", "maps": ["Léry's Memorial Institute"]},
]

# --- Tournament Systems ---
QUARTER_FINALS = [
    "Nurse", "Billy", "Blight", "Spirit", "Dracula", "Kaneki", "Singularity", 
    "Deathslinger", "Wesker", "Plague", "Springtrap", "Unknown", "Artist", 
    "Oni", "Demogorgon", "Freddy", "Ghostface", "Dredge", "Pig"
]

SEMI_FINALS = [
    "Nurse", "Billy", "Blight", "Spirit", "Dracula", "Kaneki", "Singularity", 
    "Houndmaster", "Deathslinger", "Wesker", "Artist", "Huntress", "Xenomorph", 
    "Demogorgon", "Doctor", "Bubba", "Wraith", "Myers", "Ghostface"
]

FINALS = [
    "Nurse", "Blight", "Billy", "Spirit", "Dracula", "Kaneki", "Singularity", 
    "Houndmaster", "Deathslinger", "Pyramid Head", "Wesker", "Plague", "Springtrap", 
    "Unknown", "Xenomorph", "Artist", "Huntress", "Oni", "Demogorgon", "Freddy", 
    "Doctor", "Vecna", "Pinhead", "Nemesis", "Trickster", "Legion", "Bubba", 
    "Wraith", "Ghostface", "Dredge", "Myers", "Sadako", "Pig"
]

# Tournament killer map pools (updated with Season 4 maps)
TOURNAMENT_KILLER_MAPS = {
    # Season 4 Killers
    "Blight": ["Suffocation Pit I", "Blood Lodge"],
    "Hillbilly": ["Blood Lodge", "Gas Heaven"],
    "Billy": ["Blood Lodge", "Gas Heaven"],  # Alias for Hillbilly
    "Nurse": ["Coal Tower I", "Father Campbell's Chapel"],
    "Spirit": ["Wrecker's Yard", "Grim Pantry"],
    "Dark Lord": ["Wretched Shop", "Father Campbell's Chapel"],
    "Deathslinger": ["Suffocation Pit I", "Azarov's Resting Place"],
    "First": ["Suffocation Pit I", "Wretched Shop"],
    "Krasue": ["Suffocation Pit I", "Blood Lodge"],
    "Plague": ["Suffocaiton Pit I", "Azarov's Resting Place"],
    "Singularity": ["Dead Dawg Saloon", "Azarov's Resting Place"],
    "Animatronic": ["Wrecker's Yard", "Dead Dawg Saloon"],
    "Artist": ["Azarov's Resting Place", "Wrecker's Yard"],
    "Clown": ["Wrecker's Yard", "Grim Pantry"],
    "Ghoul": ["Blood Lodge", "Suffocation Pit I"],
    "Huntress": ["Wrecker's Yard", "Dead Dawg Saloon"],
    "Mastermind": ["Coal Tower I", "Wretched Shop"],
    "Nightmare": ["Dead Dawg Saloon", "Wrecker's Yard"],
    "Oni": ["Coal Tower I", "Dead Dawg Saloon"],
    "Demogorgon": ["Coal Tower I", "Thompson House"],
    "Doctor": ["Wretched Shop", "Dead Dawg Saloon"],
    "Unknown": ["Wrecker's Yard", "Wretched Shop"],
    "Wraith": ["Midwich Elementary School", "Dead Dawg Saloon"],
    "Cannibal": ["Wrecker's Yard", "Dead Dawg Saloon"],
    "Dredge": ["Midwich Elementary School", "Hawkin's National Laboratory"],
    "Ghostface": ["Hawkin's National Laboratory", "Lery's Memorial Institute"],
    # Additional killers that might be used in other formats
    "Dracula": ["Wretched Shop", "Father Campbell's Chapel"],
    "Kaneki": ["Blood Lodge", "Suffocation Pit I"],
    "Houndmaster": ["Coal Tower I", "Coal Tower 2"],
    "Pyramid Head": ["Wrecker's Yard", "Rotten Fields"],
    "Wesker": ["Coal Tower I", "Wretched Shop"],
    "Springtrap": ["Wrecker's Yard", "Dead Dawg Saloon"],
    "Xenomorph": ["Wretched Shop", "Wrecker's Yard"],
    "Freddy": ["Dead Dawg Saloon", "Wrecker's Yard"],
    "Vecna": ["Dead Dawg Saloon", "Midwich Elementary School"],
    "Pinhead": ["Dead Dawg Saloon", "Wretched Shop"],
    "Nemesis": ["Wretched Shop", "Wrecker's Yard"],
    "Trickster": ["Wrecker's Yard", "Dead Dawg Saloon"],
    "Legion": ["Dead Dawg Saloon", "Wrecker's Yard"],
    "Bubba": ["Wrecker's Yard", "Dead Dawg Saloon"],
    "Wraith": ["Midwich Elementary School", "Dead Dawg Saloon"],
    "Myers": ["Midwich Elementary School", "Hawkin's National Laboratory"],
    "Sadako": ["Midwich Elementary School", "Hawkin's National Laboratory"],
    "Pig": ["Midwich Elementary School", "Hawkin's National Laboratory"],
}

# Build killer_map_pools from KILLERS_BY_STAR (for legacy support)
killer_map_pools = {}
for star, killer_list in KILLERS_BY_STAR.items():
    for killer in killer_list:
        killer_map_pools[killer["name"]] = killer["maps"]

# Add Worst of the Worst killer-map combinations to killer_map_pools
for killer in WORST_OF_THE_WORST:
    killer_map_pools[killer["name"]] = killer["maps"]

# Override with tournament maps for tournament killers
for killer_name, maps in TOURNAMENT_KILLER_MAPS.items():
    killer_map_pools[killer_name] = maps

# Add All Killers option
ALL_KILLERS_LIST = []
for killer_list in KILLERS_BY_STAR.values():
    ALL_KILLERS_LIST.extend([k["name"] for k in killer_list])

draft_states = {}

class DraftState:
    def __init__(self, team_a, team_b, team_a_role, team_b_role, available_killers=None):
        self.phase = "banning"  # Start with banning phase
        self.ban_round = 1
        self.current_turn = "A"
        self.team_a = team_a
        self.team_b = team_b
        self.team_a_role = team_a_role
        self.team_b_role = team_b_role
        self.picked_killers = {"A": None, "B": None}
        self.picked_maps = {"A": None, "B": None}
        self.banned_killers = []
        self.banned_maps = []
        self.remaining_maps = []
        self.remaining_killers = available_killers if available_killers is not None else list(killer_map_pools.keys())
        self.tiebreaker_killer = None
        self.tiebreaker_map = None
        self.pick_round = 1  # 1 for team_a, 2 for team_b

class WorstOfTheWorstDraftState:
    def __init__(self, team_a, team_b, team_a_role, team_b_role, available_killers=None):
        self.phase = "team_a_pick"  # Start with Team A picking
        self.current_turn = "A"
        self.team_a = team_a
        self.team_b = team_b
        self.team_a_role = team_a_role
        self.team_b_role = team_b_role
        self.picked_killers = {"A": None, "B": None}
        self.banned_killers = []
        self.remaining_killers = available_killers if available_killers is not None else list(killer_map_pools.keys())
        self.tiebreaker_killer = None

class FinalsDraftState:
    def __init__(self, team_a, team_b, team_a_role, team_b_role, available_killers=None):
        self.phase = "team_a_ban"  # Start with Team A banning 3 killers
        self.current_turn = "A"
        self.team_a = team_a
        self.team_b = team_b
        self.team_a_role = team_a_role
        self.team_b_role = team_b_role
        self.picked_killers = {"A": [], "B": []}  # Each team picks 2 killers
        self.banned_killers = {"A": [], "B": []}  # Each team bans 3 killers
        self.remaining_killers = available_killers if available_killers is not None else FINALS.copy()
        self.tiebreaker_killer = None
        self.ban_count = {"A": 0, "B": 0}
        self.pick_count = {"A": 0, "B": 0}

def get_state(ctx):
    return draft_states.get(ctx.channel.id)

def get_team_role_mention(state, team_letter):
    return state.team_a_role.mention if team_letter == "A" else state.team_b_role.mention

def user_has_team_role(ctx, state):
    member = ctx.author
    if state.current_turn == "A":
        return state.team_a_role in member.roles
    else:
        return state.team_b_role in member.roles

async def pre_cache_messages(bot):
    """Pre-cache all linked messages on startup."""
    print("Pre-caching linked messages...")
    for key, message_id in message_ids.items():
        try:
            # Try to fetch from any guild
            await fetch_and_cache_message(bot, message_id, None)
            print(f"  ✓ Cached {key}: {message_id}")
        except Exception as e:
            print(f"  ✗ Failed to cache {key}: {message_id} - {e}")

@bot.event
async def on_ready():
    print(f"{bot.user} is ready and online!")
    bot.loop.create_task(twitch_live_notifier(bot))
    # Pre-cache all messages in background
    bot.loop.create_task(pre_cache_messages(bot))

# --- Autocomplete for killer selection ---
async def killer_autocomplete(ctx: discord.AutocompleteContext):
    state = draft_states.get(ctx.interaction.channel.id)
    if not state or not state.remaining_killers:
        return []
    return [
        killer for killer in state.remaining_killers
        if ctx.value.lower() in killer.lower()
    ]

# --- Autocomplete for map selection ---
async def map_autocomplete(ctx: discord.AutocompleteContext):
    state = draft_states.get(ctx.interaction.channel.id)
    if not state or not state.remaining_maps:
        return []
    return [
        map_name for map_name in state.remaining_maps
        if ctx.value.lower() in map_name.lower()
    ]

# --- Round Selection System ---
class RoundSelect(discord.ui.Select):
    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role):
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

    async def callback(self, interaction: discord.Interaction):
        try:
            round_num = int(self.values[0])
            available_killers = ROUND_SYSTEM[round_num].copy()
            lines = []
            for killer in available_killers:
                if killer in killer_map_pools:
                    maps = ", ".join(killer_map_pools[killer])
                    lines.append(f"{killer} ({maps})")
                else:
                    # If killer not found in map pools, just show the name
                    lines.append(f"{killer} (maps not found)")
            killers_str = "\n".join(lines)
            draft_states[self.ctx.channel.id] = DraftState(
                self.team_a, self.team_b, self.team_a_role, self.team_b_role, available_killers
            )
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
            active_views.pop(self.ctx.channel.id, None)
        except Exception as e:
            await interaction.response.edit_message(
                content=f"Error starting draft: {str(e)}",
                view=None
            )
            self.view.stop()
            active_views.pop(self.ctx.channel.id, None)



# --- Star Selection System (for star-based drafts) ---
class StarSelect(discord.ui.Select):
    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role):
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

    async def callback(self, interaction: discord.Interaction):
        print("StarSelect callback triggered!")
        if self.values[0] == "all":
            available_killers = ALL_KILLERS_LIST.copy()
            lines = []
            for killer in available_killers:
                maps = ", ".join(killer_map_pools[killer])
                lines.append(f"{killer} ({maps})")
            killers_str = "\n".join(lines)
            draft_states[self.ctx.channel.id] = DraftState(
                self.team_a, self.team_b, self.team_a_role, self.team_b_role, available_killers
            )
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
            draft_states[self.ctx.channel.id] = DraftState(
                self.team_a, self.team_b, self.team_a_role, self.team_b_role, available_killers
            )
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
        active_views.pop(self.ctx.channel.id, None)


# --- Draft Type Selection ---
class DraftTypeSelect(discord.ui.Select):
    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role):
        options = [
            # discord.SelectOption(
            #     label="Round System",
            #     value="round",
            #     description="Select round, then star rating"
            # ),
            discord.SelectOption(
                label="Star System",
                value="star",
                description="Select star rating directly"
            ),
            # discord.SelectOption(
            #     label="Worst of the Worst",
            #     value="worst",
            #     description="The most challenging killer-map combinations"
            # ),
            # discord.SelectOption(
            #     label="Quarter Finals",
            #     value="quarter",
            #     description="Quarter Finals tournament format"
            # ),
            # discord.SelectOption(
            #     label="Semi Finals",
            #     value="semi",
            #     description="Semi Finals tournament format"
            # ),
            # discord.SelectOption(
            #     label="Finals",
            #     value="finals",
            #     description="Finals tournament format (3 bans, 2 picks each)"
            # )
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

    async def callback(self, interaction: discord.Interaction):
        # if self.values[0] == "round":
        #     # Show round selection
        #     round_view = RoundSelectView(self.ctx, self.team_a, self.team_b, self.team_a_role, self.team_b_role)
        #     await interaction.response.edit_message(
        #         content="Select which round to use for this draft:",
        #         view=round_view
        #     )
        #     round_view.message = await interaction.original_response()
        #     active_views[self.ctx.channel.id] = round_view
        if self.values[0] == "star":
            # Show star selection
            star_view = StarSelectView(self.ctx, self.team_a, self.team_b, self.team_a_role, self.team_b_role)
            await interaction.response.edit_message(
                content="Select the killer star rating group for this draft:",
                view=star_view
            )
            star_view.message = await interaction.original_response()
            active_views[self.ctx.channel.id] = star_view
        # elif self.values[0] == "worst":
        #     # Show worst of the worst selection
        #     worst_view = WorstOfTheWorstSelectView(self.ctx, self.team_a, self.team_b, self.team_a_role, self.team_b_role)
        #     await interaction.response.edit_message(
        #         content="Select the Worst of the Worst category for this draft:",
        #         view=worst_view
        #     )
        #     worst_view.message = await interaction.original_response()
        #     active_views[self.ctx.channel.id] = worst_view
        # elif self.values[0] == "quarter":
        #     # Start Quarter Finals draft
        #     available_killers = QUARTER_FINALS.copy()
        #     lines = []
        #     for killer in available_killers:
        #         if killer in killer_map_pools:
        #             maps = ", ".join(killer_map_pools[killer])
        #             lines.append(f"{killer} ({maps})")
        #         else:
        #             lines.append(f"{killer} (maps not found)")
        #     killers_str = "\n".join(lines)
        #     draft_states[self.ctx.channel.id] = DraftState(
        #         self.team_a, self.team_b, self.team_a_role, self.team_b_role, available_killers
        #     )
        #     await interaction.response.edit_message(
        #         content=(
        #             f"Draft started with **Quarter Finals**!\n"
        #             f"{self.team_a_role.mention} is Team A, {self.team_b_role.mention} is Team B.\n"
        #             f"Team A ({self.team_a_role.mention}): Please ban a killer using `/bankiller killer:`\n"
        #             f"## Available killers:\n{killers_str}"
        #         ),
        #         view=None
        #     )
        # elif self.values[0] == "semi":
        #     # Start Semi Finals draft
        #     available_killers = SEMI_FINALS.copy()
        #     lines = []
        #     for killer in available_killers:
        #         if killer in killer_map_pools:
        #             maps = ", ".join(killer_map_pools[killer])
        #             lines.append(f"{killer} ({maps})")
        #         else:
        #             lines.append(f"{killer} (maps not found)")
        #     killers_str = "\n".join(lines)
        #     draft_states[self.ctx.channel.id] = DraftState(
        #         self.team_a, self.team_b, self.team_a_role, self.team_b_role, available_killers
        #     )
        #     await interaction.response.edit_message(
        #         content=(
        #             f"Draft started with **Semi Finals**!\n"
        #             f"{self.team_a_role.mention} is Team A, {self.team_b_role.mention} is Team B.\n"
        #             f"Team A ({self.team_a_role.mention}): Please ban a killer using `/bankiller killer:`\n"
        #             f"## Available killers:\n{killers_str}"
        #         ),
        #         view=None
        #     )
        # elif self.values[0] == "finals":
        #     # Start Finals draft with special format
        #     available_killers = FINALS.copy()
        #     lines = []
        #     for killer in available_killers:
        #         if killer in killer_map_pools:
        #             maps = ", ".join(killer_map_pools[killer])
        #             lines.append(f"{killer} ({maps})")
        #         else:
        #             lines.append(f"{killer} (maps not found)")
        #     killers_str = "\n".join(lines)
        #     draft_states[self.ctx.channel.id] = FinalsDraftState(
        #         self.team_a, self.team_b, self.team_a_role, self.team_b_role, available_killers
        #     )
        #     await interaction.response.edit_message(
        #         content=(
        #             f"Draft started with **Finals**!\n"
        #             f"{self.team_a_role.mention} is Team A, {self.team_b_role.mention} is Team B.\n"
        #             f"**Finals Format:** Each team bans 3 killers, picks 2 killers, then ban till tiebreaker\n"
        #             f"Team A ({self.team_a_role.mention}): Please ban your first killer using `/bankiller killer:`\n"
        #             f"## Available killers:\n{killers_str}"
        #         ),
        #         view=None
        #     )
        self.view.stop()

class DraftTypeView(discord.ui.View):
    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role):
        super().__init__(timeout=60)
        self.add_item(DraftTypeSelect(ctx, team_a, team_b, team_a_role, team_b_role))
        self.message = None

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message:
            try:
                await self.message.edit(content="Draft type selection timed out. Please run /startdraft again.", view=self)
            except Exception:
                pass
        active_views.pop(self.message.channel.id, None)

class RoundSelectView(discord.ui.View):
    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role):
        super().__init__(timeout=60)
        self.add_item(RoundSelect(ctx, team_a, team_b, team_a_role, team_b_role))
        self.message = None

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message:
            try:
                await self.message.edit(content="Round selection timed out. Please run /startdraft again.", view=self)
            except Exception:
                pass
        active_views.pop(self.message.channel.id, None)

class StarSelectView(discord.ui.View):
    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role):
        super().__init__(timeout=60)
        self.add_item(StarSelect(ctx, team_a, team_b, team_a_role, team_b_role))
        self.message = None

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message:
            try:
                await self.message.edit(content="Draft selection timed out. Please run /startdraft again.", view=self)
            except Exception:
                pass
        active_views.pop(self.message.channel.id, None)

# --- Worst of the Worst Selection System ---
class WorstOfTheWorstSelect(discord.ui.Select):
    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role):
        options = [
            discord.SelectOption(
                label="Worst of the Worst",
                value="worst",
                description=f"{len(WORST_OF_THE_WORST)} killer-map combinations"
            )
        ]
        super().__init__(
            placeholder="Select Worst of the Worst...",
            min_values=1,
            max_values=1,
            options=options
        )
        self.ctx = ctx
        self.team_a = team_a
        self.team_b = team_b
        self.team_a_role = team_a_role
        self.team_b_role = team_b_role

    async def callback(self, interaction: discord.Interaction):
        try:
            available_killers = [k["name"] for k in WORST_OF_THE_WORST]
            lines = []
            for k in WORST_OF_THE_WORST:
                maps = ", ".join(k["maps"])
                lines.append(f"{k['name']} ({maps})")
            killers_str = "\n".join(lines)
            draft_states[self.ctx.channel.id] = WorstOfTheWorstDraftState(
                self.team_a, self.team_b, self.team_a_role, self.team_b_role, available_killers
            )
            await interaction.response.edit_message(
                content=(
                    f"Draft started with **Worst of the Worst**!\n"
                    f"{self.team_a_role.mention} is Team A, {self.team_b_role.mention} is Team B.\n"
                    f"**Worst of the Worst Pick & Ban System:**\n"
                    f"1. Team A picks one killer\n"
                    f"2. Team B picks one killer\n"
                    f"3. Teams alternate banning killers until only one remains\n"
                    f"4. The final killer becomes the tie-breaker\n\n"
                    f"Team A ({self.team_a_role.mention}): Please pick your killer using `/pick killer:`\n"
                    f"## Available killers:\n{killers_str}"
                ),
                view=None
            )
            self.view.stop()
            active_views.pop(self.ctx.channel.id, None)
        except Exception as e:
            await interaction.response.edit_message(
                content=f"Error starting draft: {str(e)}",
                view=None
            )
            self.view.stop()
            active_views.pop(self.ctx.channel.id, None)

class WorstOfTheWorstSelectView(discord.ui.View):
    def __init__(self, ctx, team_a, team_b, team_a_role, team_b_role):
        super().__init__(timeout=60)
        self.add_item(WorstOfTheWorstSelect(ctx, team_a, team_b, team_a_role, team_b_role))
        self.message = None

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True
        if self.message:
            try:
                await self.message.edit(content="Worst of the Worst selection timed out. Please run /startdraft again.", view=self)
            except Exception:
                pass
        active_views.pop(self.message.channel.id, None)

@bot.slash_command(description="Start a draft in this channel")
async def startdraft(ctx):
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return

    channel_name = ctx.channel.name
    teams = channel_name.split("-vs-")
    if len(teams) != 2:
        await ctx.respond("Invalid channel name format. Must be 'teama-vs-teamb'", ephemeral=True)
        return

    def normalize_name(name):
        
        # First normalize Unicode to composed form (NFC) to handle combining characters
        normalized = unicodedata.normalize('NFC', name)
        # Convert to lowercase
        normalized = normalized.lower()
        # Replace hyphens with spaces
        normalized = normalized.replace("-", " ")
        # Remove extra whitespace
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        
        # Handle common Unicode characters that might cause issues
        # This includes various accented characters, special symbols, etc.
        char_mappings = {
            'à': 'a', 'á': 'a', 'â': 'a', 'ã': 'a', 'ä': 'a', 'å': 'a',
            'è': 'e', 'é': 'e', 'ê': 'e', 'ë': 'e',
            'ì': 'i', 'í': 'i', 'î': 'i', 'ï': 'i',
            'ò': 'o', 'ó': 'o', 'ô': 'o', 'õ': 'o', 'ö': 'o',
            'ù': 'u', 'ú': 'u', 'û': 'u', 'ü': 'u',
            'ý': 'y', 'ÿ': 'y',
            'ñ': 'n',
            'ç': 'c',
            'À': 'a', 'Á': 'a', 'Â': 'a', 'Ã': 'a', 'Ä': 'a', 'Å': 'a',
            'È': 'e', 'É': 'e', 'Ê': 'e', 'Ë': 'e',
            'Ì': 'i', 'Í': 'i', 'Î': 'i', 'Ï': 'i',
            'Ò': 'o', 'Ó': 'o', 'Ô': 'o', 'Õ': 'o', 'Ö': 'o',
            'Ù': 'u', 'Ú': 'u', 'Û': 'u', 'Ü': 'u',
            'Ý': 'y',
            'Ñ': 'n',
            'Ç': 'c',
            'œ': 'oe', 'æ': 'ae', 'ß': 'ss',
            'Œ': 'oe', 'Æ': 'ae',
            ''': "'", ''': "'", '"': '"', '"': '"',
            '–': '-', '—': '-', '…': '...',
            '\u00A0': ' ',  # non-breaking space
            '\u2000': ' ',  # en quad
            '\u2001': ' ',  # em quad
            '\u2002': ' ',  # en space
            '\u2003': ' ',  # em space
            '\u2004': ' ',  # three-per-em space
            '\u2005': ' ',  # four-per-em space
            '\u2006': ' ',  # six-per-em space
            '\u2007': ' ',  # figure space
            '\u2008': ' ',  # punctuation space
            '\u2009': ' ',  # thin space
            '\u200A': ' ',  # hair space
            '\u202F': ' ',  # narrow no-break space
            '\u205F': ' ',  # medium mathematical space
            '\u3000': ' ',  # ideographic space
        }
        
        # Apply character mappings
        for unicode_char, replacement in char_mappings.items():
            normalized = normalized.replace(unicode_char, replacement)
        
        # Remove any remaining non-ASCII characters that aren't basic letters/numbers
        # Keep only alphanumeric characters, spaces, and common punctuation
        normalized = re.sub(r'[^\w\s\-]', '', normalized)
        
        # Final cleanup of extra spaces
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        
        return normalized

    random.shuffle(teams)
    team_a, team_b = normalize_name(teams[0]), normalize_name(teams[1])
    guild = ctx.guild

    team_a_role = next((role for role in guild.roles if normalize_name(role.name) == team_a), None)
    team_b_role = next((role for role in guild.roles if normalize_name(role.name) == team_b), None)

    if not team_a_role or not team_b_role:
        missing = []
        if not team_a_role:
            missing.append(f"Team A role matching '{teams[0]}'")
        if not team_b_role:
            missing.append(f"Team B role matching '{teams[1]}'")
        await ctx.respond(f"One or both team roles do not exist! Missing: {', '.join(missing)}", ephemeral=True)
        return

    view = DraftTypeView(ctx, team_a, team_b, team_a_role, team_b_role)
    active_views[ctx.channel.id] = view
    msg = await ctx.respond(
        "Select the draft type for this match:",
        view=view,
        ephemeral=False
    )
    view.message = await msg.original_response()


@bot.slash_command(description="Pick a killer for your team")
@option("killer", description="Killer to pick", autocomplete=killer_autocomplete)
async def pick(ctx, killer: str):
    state = get_state(ctx)
    if not state:
        await ctx.respond("No draft in progress!", ephemeral=False)
        return
    
    # Handle Finals draft system
    if isinstance(state, FinalsDraftState):
        if not user_has_team_role(ctx, state):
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
                    f"{get_team_role_mention(state, team)}: Please pick another killer using `/pick killer:` ({state.pick_count[team]}/2 picks)\n"
                    f"Remaining killers: {', '.join(state.remaining_killers)}"
                )
        else:
            await ctx.respond("Not in picking phase!", ephemeral=False)
        return
    
    # Handle Worst of the Worst draft system
    if isinstance(state, WorstOfTheWorstDraftState):
        # Check if it's the correct phase for picking
        if state.phase not in ["team_a_pick", "team_b_pick"]:
            await ctx.respond("Not in picking phase!", ephemeral=False)
            return
        
        # Check if it's the correct team's turn
        if state.current_turn == "A" and state.phase != "team_a_pick":
            await ctx.respond("It's not Team A's turn to pick!", ephemeral=False)
            return
        if state.current_turn == "B" and state.phase != "team_b_pick":
            await ctx.respond("It's not Team B's turn to pick!", ephemeral=False)
            return
        
        if not user_has_team_role(ctx, state):
            await ctx.respond("You do not have permission to pick for your team right now.", ephemeral=False)
            return
        
        team = state.current_turn
        team_mention = get_team_role_mention(state, team)
        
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
    if not user_has_team_role(ctx, state):
        await ctx.respond("You do not have permission to pick for your team right now.", ephemeral=False)
        return
    team = state.current_turn
    team_mention = get_team_role_mention(state, team)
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
@option("map_name", description="Map to pick", autocomplete=map_autocomplete)
async def pickmap(ctx, map_name: str):
    state = get_state(ctx)
    if not state or state.phase != "map_picking":
        await ctx.respond("Not in map picking phase!", ephemeral=False)
        return
    if not user_has_team_role(ctx, state):
        await ctx.respond("You do not have permission to pick a map for your team right now.", ephemeral=False)
        return
    team = state.current_turn
    killer = state.picked_killers[team]
    valid_maps = killer_map_pools[killer]
    if map_name not in valid_maps:
        await ctx.respond(f"Invalid map selection! Choose from: {', '.join(valid_maps)}", ephemeral=False)
        return
    state.picked_maps[team] = map_name
    await ctx.respond(f"{get_team_role_mention(state, team)} has picked map: {map_name}", ephemeral=False)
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

@bot.slash_command(description="Ban a map from the current pool")
@option("map_name", description="Map to ban", autocomplete=map_autocomplete)
async def banmap(ctx, map_name: str):
    state = get_state(ctx)
    if not state or not state.remaining_maps:
        await ctx.respond("No draft in progress or no maps to ban.", ephemeral=False)
        return
    if not user_has_team_role(ctx, state):
        await ctx.respond("You do not have permission to ban a map for your team right now.", ephemeral=False)
        return
    if map_name not in state.remaining_maps:
        await ctx.respond("Invalid map selection!", ephemeral=False)
        return
    state.banned_maps.append(map_name)
    state.remaining_maps.remove(map_name)
    await ctx.respond(f"Map {map_name} has been banned!", ephemeral=False)

    # Only one ban per team per pick phase
    if len(state.remaining_maps) == 1:
        # Assign the last map to the current team
        state.picked_maps[state.current_turn] = state.remaining_maps[0]
        await ctx.channel.send(
            f"Selected map for {state.picked_killers[state.current_turn]}: {state.remaining_maps[0]}"
        )
        if state.pick_round == 1:
            # Team B picks next
            state.pick_round = 2
            state.current_turn = "B"
            await ctx.channel.send(
                f"{state.team_b_role.mention}: Please pick your killer using `/pick killer:`"
            )
        else:
            # Both picks done, start killer banning phase
            state.phase = "banning"
            for k in state.picked_killers.values():
                if k in state.remaining_killers:
                    state.remaining_killers.remove(k)
            state.current_turn = "A"
            await ctx.channel.send(
                f"---\n"
                f"**Match Summary:**\n"
                f"{state.team_a_role.mention} pick: {state.picked_killers['A']} : {state.picked_maps['A']}\n"
                f"{state.team_b_role.mention} pick: {state.picked_killers['B']} : {state.picked_maps['B']}\n"
                f"---\n"
                f"Starting killer banning phase!\n"
                f"Remaining killers: {', '.join(state.remaining_killers)}\n"
                f"{state.team_a_role.mention}: Ban a killer using `/bankiller killer:`"
            )
    else:
        # This should not happen in standard flow, but just in case
        await ctx.channel.send(
            f"Error: More than one map remains after ban. Please check the draft logic."
        )

@bot.slash_command(description="Ban a killer from the remaining pool")
@option("killer", description="Killer to ban", autocomplete=killer_autocomplete)
async def bankiller(ctx, killer: str):
    state = get_state(ctx)
    if not state:
        await ctx.respond("No draft in progress.", ephemeral=False)
        return
    
    # Handle Finals draft system
    if isinstance(state, FinalsDraftState):
        if not user_has_team_role(ctx, state):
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
                    f"{get_team_role_mention(state, team)}: Please ban another killer using `/bankiller killer:` ({state.ban_count[team]}/3 bans)\n"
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
                current_team_mention = get_team_role_mention(state, state.current_turn)
                await ctx.channel.send(
                    f"{current_team_mention}: Ban a killer from the remaining pool using `/bankiller killer:`\n"
                    f"Remaining killers: {', '.join(state.remaining_killers)}"
                )
        else:
            await ctx.respond("Not in killer banning phase.", ephemeral=False)
        return
    
    # Handle Worst of the Worst draft system
    if isinstance(state, WorstOfTheWorstDraftState):
        # Check if it's the correct phase for banning
        if state.phase != "banning":
            await ctx.respond("Not in killer banning phase.", ephemeral=False)
            return
        
        if not user_has_team_role(ctx, state):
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
            current_team_mention = get_team_role_mention(state, state.current_turn)
            await ctx.channel.send(
                f"{current_team_mention}: Ban a killer from the remaining pool using `/bankiller killer:`\n"
                f"Remaining killers: {', '.join(state.remaining_killers)}"
            )
        return
    
    # Handle regular draft system
    if state.phase not in ["banning", "tiebreaker"]:
        await ctx.respond("Not in killer banning phase.", ephemeral=False)
        return
    if not user_has_team_role(ctx, state):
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
            current_team_mention = get_team_role_mention(state, state.current_turn)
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
            current_team_mention = get_team_role_mention(state, state.current_turn)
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
    state = get_state(ctx)
    if not state:
        await ctx.respond("No draft in progress.", ephemeral=True)
        return
    embed = discord.Embed(title="Draft Status")
    embed.add_field(name="Phase", value=state.phase.capitalize())
    embed.add_field(name="Current Turn", value=get_team_role_mention(state, state.current_turn))
    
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
    if ctx.channel.id in draft_states:
        del draft_states[ctx.channel.id]
        await ctx.respond("Draft reset!", ephemeral=False)
    else:
        await ctx.respond("No draft in progress.", ephemeral=True)

async def fetch_and_cache_message(bot, message_id, guild=None):
    """Fetch a message by ID and cache it - search through all channels, threads, and forum posts (including archived)."""
    # Helper to format content and handle length limits
    def format_content(content):
        if len(content) > 2000:
            chunks = []
            for i in range(0, len(content), 1900):
                chunks.append(content[i:i+1900])
            return chunks
        return content
    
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
                # Cache the result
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
                # Cache the result
                message_cache[message_id] = formatted
                return formatted
            except (discord.NotFound, discord.Forbidden):
                continue
        
        # Search forum channels and their threads (including archived)
        for channel in guild_obj.channels:
            # Check if it's a forum channel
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

async def fetch_message_by_id(bot, message_id, guild=None):
    """Fetch a message by ID - check cache first, then fetch if needed."""
    # Check cache first
    if message_id in message_cache:
        return message_cache[message_id]
    
    # Not in cache, fetch and cache it
    return await fetch_and_cache_message(bot, message_id, guild)

async def send_content(ctx, content):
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

@bot.slash_command(description="Show the official roster rules.")
async def rosterinfo(ctx):
    await ctx.defer(ephemeral=False)
    message_id = message_ids.get("roster", ROSTER_THREAD_ID)
    content = await fetch_message_by_id(bot, message_id, ctx.guild)
    await send_content(ctx, content)

@bot.slash_command(description="Show the official league info.")
async def leagueinfo(ctx):
    await ctx.defer(ephemeral=False)
    message_id = message_ids.get("leagueinfo", LEAGUEINFO_THREAD_ID)
    content = await fetch_message_by_id(bot, message_id, ctx.guild)
    await send_content(ctx, content)

@bot.slash_command(description="Show the official streaming info.")
async def streaming(ctx):
    await ctx.defer(ephemeral=False)
    message_id = message_ids.get("streaming", STREAMING_THREAD_ID)
    content = await fetch_message_by_id(bot, message_id, ctx.guild)
    await send_content(ctx, content)

@bot.slash_command(description="Show the official player conduct rules.")
async def playerconduct(ctx):
    await ctx.defer(ephemeral=False)
    message_id = message_ids.get("playerconduct", SPORTSMANSHIP_THREAD_ID)
    content = await fetch_message_by_id(bot, message_id, ctx.guild)
    await send_content(ctx, content)

@bot.slash_command(description="Show the official penalities info.")
async def penalities(ctx):
    await ctx.defer(ephemeral=False)
    message_id = message_ids.get("penalities", PENALTIES_THREAD_ID)
    content = await fetch_message_by_id(bot, message_id, ctx.guild)
    await send_content(ctx, content)

@bot.slash_command(description="Show the official match setup info.")
async def setup(ctx):
    await ctx.defer(ephemeral=False)
    message_id = message_ids.get("setup", MATCH_SETUP_THREAD_ID)
    content = await fetch_message_by_id(bot, message_id, ctx.guild)
    await send_content(ctx, content)
    
@bot.slash_command(description="Show the official match scoring rules.")
async def scoring(ctx):
    await ctx.defer(ephemeral=False)
    message_id = message_ids.get("scoring", SCORING_THREAD_ID)
    content = await fetch_message_by_id(bot, message_id, ctx.guild)
    await send_content(ctx, content)

'''
@bot.slash_command(description="Show the latest killer list from the designated channel.")
async def killer_list(ctx):
    channel = bot.get_channel(KILLER_LIST_CHANNEL_ID)
    if channel is None:
        await ctx.respond("Killer list channel not found.", ephemeral=True)
        return

    try:
        messages = [message async for message in channel.history(limit=1)]
        if not messages:
            await ctx.respond("No messages found in the killer list channel.", ephemeral=True)
            return
        latest_message = messages[0]
        await ctx.respond(latest_message.content or "*No text content found in the latest message.*", ephemeral=False)
    except Exception as e:
        await ctx.respond(f"Error fetching message: {e}", ephemeral=True)
'''
@bot.slash_command(description="Show a recent killer list message by position (5 = newest, 1 = 5th newest).")
@option(
    "number",  # option name
    int,        # option type
    description="Which group are you in?",
    min_value=1,
    max_value=5,
    required=False,
    default=5,
)
async def killer_list(ctx, number: int):
    channel = bot.get_channel(KILLER_LIST_CHANNEL_ID)
    if channel is None:
        await ctx.respond("Killer list channel not found.", ephemeral=True)
        return

    try:
        # Fetch the 5 most recent messages
        messages = [msg async for msg in channel.history(limit=5)]
        # Messages are returned newest first: [most recent, ..., 5th most recent]
        index = 5 - number  # 5 -> 0 (newest), 1 -> 4 (5th newest)
        if index < 0 or index >= len(messages):
            await ctx.respond("Not enough messages in the killer list channel.", ephemeral=True)
            return
        message = messages[index]
        await ctx.respond(message.content or "*No text content found in that message.*", ephemeral=False)
    except Exception as e:
        await ctx.respond(f"Error fetching message: {e}", ephemeral=True)

@bot.slash_command(description="Show the latest ping info from the ping rules channel.")
async def pinginfo(ctx):
    await ctx.defer(ephemeral=False)
    message_id = message_ids.get("pinginfo", PING_INFO_CHANNEL_ID)
    content = await fetch_message_by_id(bot, message_id, ctx.guild)
    await send_content(ctx, content)

# --- Message ID Reassignment Commands (Staff only) ---
@bot.slash_command(description="Reassign the message ID for rosterinfo command (Staff only)")
@option("link", str, description="The new message ID to link", required=True)
async def rosterinfo_link(ctx, link: str):
    global message_ids, message_cache
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return
    
    try:
        msg_id = int(link)
        message_ids["roster"] = msg_id
        save_message_ids(message_ids)
        # Fetch and cache the new message
        await ctx.defer(ephemeral=True)
        await fetch_and_cache_message(bot, msg_id, ctx.guild)
        await ctx.followup.send(f"✅ Roster info message ID updated to: `{msg_id}` and cached.", ephemeral=True)
    except ValueError:
        await ctx.respond("❌ Invalid message ID. Please provide a numeric ID.", ephemeral=True)

@bot.slash_command(description="Reassign the message ID for leagueinfo command (Staff only)")
@option("link", str, description="The new message ID to link", required=True)
async def leagueinfo_link(ctx, link: str):
    global message_ids, message_cache
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return
    
    try:
        msg_id = int(link)
        message_ids["leagueinfo"] = msg_id
        save_message_ids(message_ids)
        await ctx.defer(ephemeral=True)
        await fetch_and_cache_message(bot, msg_id, ctx.guild)
        await ctx.followup.send(f"✅ League info message ID updated to: `{msg_id}` and cached.", ephemeral=True)
    except ValueError:
        await ctx.respond("❌ Invalid message ID. Please provide a numeric ID.", ephemeral=True)

@bot.slash_command(description="Reassign the message ID for streaming command (Staff only)")
@option("link", str, description="The new message ID to link", required=True)
async def streaming_link(ctx, link: str):
    global message_ids, message_cache
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return
    
    try:
        msg_id = int(link)
        message_ids["streaming"] = msg_id
        save_message_ids(message_ids)
        await ctx.defer(ephemeral=True)
        await fetch_and_cache_message(bot, msg_id, ctx.guild)
        await ctx.followup.send(f"✅ Streaming info message ID updated to: `{msg_id}` and cached.", ephemeral=True)
    except ValueError:
        await ctx.respond("❌ Invalid message ID. Please provide a numeric ID.", ephemeral=True)

@bot.slash_command(description="Reassign the message ID for playerconduct command (Staff only)")
@option("link", str, description="The new message ID to link", required=True)
async def playerconduct_link(ctx, link: str):
    global message_ids, message_cache
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return
    
    try:
        msg_id = int(link)
        message_ids["playerconduct"] = msg_id
        save_message_ids(message_ids)
        await ctx.defer(ephemeral=True)
        await fetch_and_cache_message(bot, msg_id, ctx.guild)
        await ctx.followup.send(f"✅ Player conduct info message ID updated to: `{msg_id}` and cached.", ephemeral=True)
    except ValueError:
        await ctx.respond("❌ Invalid message ID. Please provide a numeric ID.", ephemeral=True)

@bot.slash_command(description="Reassign the message ID for penalities command (Staff only)")
@option("link", str, description="The new message ID to link", required=True)
async def penalities_link(ctx, link: str):
    global message_ids, message_cache
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return
    
    try:
        msg_id = int(link)
        message_ids["penalities"] = msg_id
        save_message_ids(message_ids)
        await ctx.defer(ephemeral=True)
        await fetch_and_cache_message(bot, msg_id, ctx.guild)
        await ctx.followup.send(f"✅ Penalities info message ID updated to: `{msg_id}` and cached.", ephemeral=True)
    except ValueError:
        await ctx.respond("❌ Invalid message ID. Please provide a numeric ID.", ephemeral=True)

@bot.slash_command(description="Reassign the message ID for setup command (Staff only)")
@option("link", str, description="The new message ID to link", required=True)
async def setup_link(ctx, link: str):
    global message_ids, message_cache
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return
    
    try:
        msg_id = int(link)
        message_ids["setup"] = msg_id
        save_message_ids(message_ids)
        await ctx.defer(ephemeral=True)
        await fetch_and_cache_message(bot, msg_id, ctx.guild)
        await ctx.followup.send(f"✅ Setup info message ID updated to: `{msg_id}` and cached.", ephemeral=True)
    except ValueError:
        await ctx.respond("❌ Invalid message ID. Please provide a numeric ID.", ephemeral=True)

@bot.slash_command(description="Reassign the message ID for scoring command (Staff only)")
@option("link", str, description="The new message ID to link", required=True)
async def scoring_link(ctx, link: str):
    global message_ids, message_cache
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return
    
    try:
        msg_id = int(link)
        message_ids["scoring"] = msg_id
        save_message_ids(message_ids)
        await ctx.defer(ephemeral=True)
        await fetch_and_cache_message(bot, msg_id, ctx.guild)
        await ctx.followup.send(f"✅ Scoring info message ID updated to: `{msg_id}` and cached.", ephemeral=True)
    except ValueError:
        await ctx.respond("❌ Invalid message ID. Please provide a numeric ID.", ephemeral=True)

@bot.slash_command(description="Reassign the message ID for pinginfo command (Staff only)")
@option("link", str, description="The new message ID to link", required=True)
async def pinginfo_link(ctx, link: str):
    global message_ids, message_cache
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return
    
    try:
        msg_id = int(link)
        message_ids["pinginfo"] = msg_id
        save_message_ids(message_ids)
        await ctx.defer(ephemeral=True)
        await fetch_and_cache_message(bot, msg_id, ctx.guild)
        await ctx.followup.send(f"✅ Ping info message ID updated to: `{msg_id}` and cached.", ephemeral=True)
    except ValueError:
        await ctx.respond("❌ Invalid message ID. Please provide a numeric ID.", ephemeral=True)

@bot.slash_command(description="How picks and bans work in the draft system.")
async def howto(ctx):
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
    output_path = f"/tmp/textimage_{ctx.author.id}.png"
    side_image_path = None
    if side_image == "killer":
        side_image_path = "killer.png"
    elif side_image == "survivor":
        side_image_path = "survivor.png"
    else: # none
        side_image_path = None

    try:
        text_on_image(
            text=text,
            output_path=output_path,
            font_path="font.otf",
            font_size=80,
            side_image_path=side_image_path,
            side=side,
        )
        await ctx.respond("Here's your image:", file=discord.File(output_path))
    except Exception as e:
        await ctx.respond(f"Failed to generate image: {e}", ephemeral=True)
    finally:
        if os.path.exists(output_path):
            os.remove(output_path)
            
# Optional: Owner-only shutdown command
@bot.slash_command(description="Shutdown the bot (owner only)")
async def shutdown(ctx):
    if await bot.is_owner(ctx.author):
        await ctx.respond("Shutting down the bot...", ephemeral=True)
        await bot.close()
    else:
        await ctx.respond("Only the bot owner can use this command.", ephemeral=True)

@bot.slash_command(description="Send an announcement to the announcements channel.")
async def announce(ctx, announcement: discord.Option(str, "The announcement to send")):
    # Restrict to Staff role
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
    # Restrict to Staff role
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
@option("message_id", str, description="The ID of the message to send")
@option("channel", discord.TextChannel, description="The channel to send the message to")
async def send_message_by_id(
    ctx: discord.ApplicationContext,
    message_id: str,
    channel: discord.TextChannel
):
    """Slash command to send a message by ID to a channel."""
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

@bot.slash_command(description="Test all safe commands (Staff only)")
async def testcommands(ctx):
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if staff_role not in ctx.author.roles:
        await ctx.respond("You must have the Staff role to use this command.", ephemeral=True)
        return
    """
    Tests all commands except those that send messages to other channels.
    Reports the result for each command.
    """
    # List of command names to skip (add any that send to other channels)
    skip_commands = {
        "twitch_live_notifier",  # not a command
        "startdraft",            # skips the real one
        "banmap",
        "bankiller",
        "testcommands",          # don't test itself
    # add more as needed
    }

    results = []
    for command in bot.application_commands:
        # Only test slash commands, skip context menu commands etc.
        if not isinstance(command, discord.SlashCommand):
            continue
        if command.name in skip_commands:
            results.append(f"⏭️ Skipped: `{command.name}`")
            continue

        # Try to invoke the command as if the user ran it
        try:
            # For commands with required options, pass dummy data if possible
            if command.name == "ping":
                await ping(ctx)
            elif command.name == "status":
                await status(ctx)
            if command.name == "startdrafttest":
                await startdrafttest(ctx)
                results.append(f"✅ Tested: `{command.name}`")
            if command.name == "pick":
                await startdrafttest(ctx)
                results.append(f"✅ Tested: `{command.name}`")
            else:
                results.append(f"❓ Not tested: `{command.name}` (unknown or requires options)")
                continue
            results.append(f"✅ Tested: `{command.name}`")
        except Exception as e:
            results.append(f"❌ Error in `{command.name}`: {e}")

    await ctx.respond("\n".join(results), ephemeral=False)

@bot.slash_command(description="Stop and reset the draft in this channel (Staff only)")
async def stopdraft(ctx):
    staff_role = discord.utils.get(ctx.guild.roles, name="Staff")
    if not staff_role or staff_role not in ctx.author.roles:
        await ctx.respond("You must have the **Staff** role to use this command.", ephemeral=True)
        return
    if ctx.channel.id in draft_states:
        del draft_states[ctx.channel.id]
        await ctx.respond("Draft has been stopped and reset by Staff.", ephemeral=False)
    else:
        await ctx.respond("No draft in progress.", ephemeral=True)

@bot.slash_command(description="Show the latest picks and bans message.")
async def picksandbans(ctx):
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


# --- INSERT YOUR TOKEN HERE ---
_discord_token = os.getenv("DISCORD_TOKEN", "") or os.getenv("DISCORD_TOKEN_LIVE", "") or os.getenv("DISCORD_TOKEN_TEST", "")
if not _discord_token:
    raise RuntimeError("Missing Discord token. Set DISCORD_TOKEN (or DISCORD_TOKEN_LIVE / DISCORD_TOKEN_TEST).")
bot.run(_discord_token)