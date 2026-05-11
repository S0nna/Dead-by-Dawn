# DBD League Bot

A Discord bot for managing Dead by Daylight (DBD) league drafts, information commands, and Twitch stream notifications.

## Features

### Draft System
- Multiple draft formats (Star-based, Round-based, Worst of the Worst, Finals)
- Interactive UI with dropdown menus
- Real-time draft status tracking
- Automated turn management with role pings
- Killer and map selection with autocomplete

### Information Commands
- Roster rules (`/rosterinfo`)
- League information (`/leagueinfo`)
- Streaming guidelines (`/streaming`)
- Player conduct rules (`/playerconduct`)
- Penalties information (`/penalities`)
- Match setup (`/setup`)
- Scoring rules (`/scoring`)
- Ping rules (`/pinginfo`)

### Twitch Integration
- Automatic live stream notifications
- Configurable channel monitoring
- Partnered league support

### Staff Tools
- Message ID reassignment for dynamic content
- Announcement commands
- Draft management (start, stop, reset)
- Killer list access

### Utilities
- Text-to-image generation with custom overlays
- Message forwarding between channels
- Bot latency monitoring

## Project Structure

```
src/
├── config/
│   └── constants.py          # Configuration constants
├── data/
│   ├── killers.py            # Killer and map data
│   └── manager.py            # Data persistence utilities
├── draft/
│   ├── manager.py            # Draft state management
│   ├── states.py             # Draft state classes
│   └── ui.py                 # UI components
├── twitch/
│   └── notifier.py           # Twitch integration
├── utils/
│   ├── image_generator.py    # Image generation utilities
│   ├── message_utils.py      # Message handling utilities
│   └── text_utils.py         # Text processing utilities
└── main.py                   # Main bot application

webui/
├── app.py                   # Flask web application
├── templates/               # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── message_ids.html
│   ├── channels.html
│   └── killers.html
└── README.md                # Web UI documentation
```

## Web UI

The bot includes a web-based management interface for easy configuration and data management.

### Features
- **Dashboard**: Overview of bot data and quick navigation
- **Message IDs**: Edit Discord message IDs for dynamic content
- **Channels**: Manage Twitch channels for stream notifications
- **Killers**: Comprehensive killer data management including star ratings, tournament pools, and map assignments

### Running the Web UI
```bash
# From the project root
python run_webui.py

# Or from the webui directory
cd webui
python app.py
```

Then open `http://localhost:5000` in your browser.

**Note:** The web UI runs without debug mode to prevent automatic server restarts that can interrupt requests.

See `webui/README.md` for detailed documentation.

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Configure the bot:
   - Update `src/config/constants.py` with your Discord channel IDs and other settings
   - Ensure required files exist:
     - `channels.txt` - List of Twitch channels to monitor
     - `message_ids.json` - Message ID mappings
     - `background.png` - Background image for text overlays
     - `font.otf` - Font file for text overlays
     - `killer.png` / `survivor.png` - Optional overlay images

   **Note:** Bot tokens are now selected via command line arguments

## Running the Bot and Web UI

The project includes a unified launcher that can run the bot, web UI, or both simultaneously.

### Launcher Usage
```bash
# Run both bot and web UI (recommended)
python launcher.py --both

# Run both in test mode
python launcher.py --both --test

# Run only the web UI
python launcher.py --webui

# Run only the bot (live mode)
python launcher.py --bot

# Run only the bot (test mode)
python launcher.py --bot --test
```

### Individual Launch (Legacy)
```bash
# Run bot only
python src/main.py 1   # Test mode
python src/main.py 2   # Live mode

# Run web UI only
python run_webui.py
```

### Dynamic Data Reloading
When using the launcher to run both services:
- **The bot automatically reloads killer data every 30 seconds** (no restart needed)
- **Changes made in the web UI are instantly available to the bot**
- Simply edit killer lists, maps, or tournaments in the web UI and the bot will update automatically

## Configuration Files

### channels.txt
List of Twitch channels to monitor for live streams (one per line):
```
deadbydawnofficial
elite_legends_league
deadby1v1s
```

### message_ids.json
Maps command names to Discord message IDs for dynamic content:
```json
{
  "roster": 1446769346230751415,
  "leagueinfo": 1446383547211579483,
  "streaming": 1446382788541550754
}
```

## Commands

### Public Commands
- `/ping` - Check bot latency
- `/rosterinfo` - Show roster rules
- `/leagueinfo` - Show league information
- `/streaming` - Show streaming guidelines
- `/playerconduct` - Show player conduct rules
- `/penalities` - Show penalties information
- `/setup` - Show match setup info
- `/scoring` - Show scoring rules
- `/pinginfo` - Show ping rules
- `/killer_list` - Show latest killer list
- `/howto` - Show draft instructions
- `/picksandbans` - Show latest picks and bans
- `/textimage` - Generate text overlay images

### Draft Commands
- `/startdraft` - Start a new draft (Staff only)
- `/pick` - Pick a killer or map
- `/bankiller` - Ban a killer
- `/status` - Show current draft status
- `/reset` - Reset draft in channel

### Staff Commands
- `/stopdraft` - Force stop a draft
- `/announce` - Send announcement
- `/announce_test` - Send test announcement
- `/send_message_by_id` - Forward message by ID
- `/*_link` - Reassign message IDs for commands

## Draft Formats

### Star System
Select killers by star rating (1-5 stars or all killers).

### Round System
Select from predefined round pools with specific killer sets.

### Worst of the Worst
Special format with killer-map combinations considered most challenging.

### Finals
Advanced format with 3 bans + 2 picks per team, then ban to tiebreaker.

## Requirements

- Python 3.8+
- discord.py
- Pillow (PIL)
- aiohttp

## License

This project is proprietary software for the DBD League Discord server.