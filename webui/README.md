# DBD League Bot Web UI

A web interface for managing the DBD League Discord bot's configuration and data.

## Features

- **Message IDs Management**: Edit Discord message IDs for threads and persistent messages
- **Channel Management**: Configure Twitch channels for live stream notifications
- **Killer Data Management**: Edit killer lists, maps, and tournament configurations including:
  - Star-rated killers (1-5 stars)
  - Round system configurations
  - Worst of the Worst killers
  - Tournament killer pools (Quarter Finals, Semi Finals, Finals)
  - Tournament map assignments

## Installation

1. Install the required dependencies:
```bash
pip install -r requirements.txt
```

2. Navigate to the webui directory:
```bash
cd webui
```

3. Run the web application:
```bash
python app.py
```

Or from the project root:
```bash
python run_webui.py
```

4. Open your browser and go to `http://localhost:5000`

**Note:** The web UI runs without debug mode to prevent automatic server restarts that can interrupt requests. If you need debug features during development, you can temporarily enable debug mode by modifying the `app.run()` call in the script.

## Usage

### Dashboard
The main dashboard provides an overview of your bot's data and quick access to all management sections.

### Message IDs
- View all current message IDs
- Edit individual message IDs
- Get help on how to find Discord message IDs

### Channels
- Add new Twitch channels for monitoring
- Remove existing channels
- View all configured channels

### Killers
- Browse killer data organized by tabs
- View star ratings, round systems, and tournament configurations
- Edit killer lists and map assignments (editing functionality coming soon)

## API Endpoints

The web UI provides REST API endpoints for programmatic access:

- `GET/POST /api/killers/star/<star>` - Manage star-rated killers
- `GET/POST /api/killers/round/<round>` - Manage round system killers
- `GET/POST /api/killers/worst-of-the-worst` - Manage worst of the worst
- `GET/POST /api/killers/tournament/<type>` - Manage tournament killers
- `GET/POST /api/killers/tournament-maps/<killer>` - Manage tournament maps

## Unified Launcher

For convenience, use the project's unified launcher to run the web UI and/or Discord bot:

```bash
# From the project root directory
python launcher.py --both          # Run web UI and bot together
python launcher.py --webui         # Run only web UI
python launcher.py --bot           # Run only bot (live mode)
python launcher.py --bot --test    # Run only bot (test mode)
```

## Dynamic Data Reloading

When running the web UI alongside the bot through the launcher, changes made in the web UI are **automatically available to the bot within 30 seconds** without requiring a restart:

1. Edit killer data in the web UI (add/remove/move killers, change maps, etc.)
2. The changes are saved to `killer_data.json`
3. The bot automatically reloads this file every 30 seconds
4. No bot restart needed!

This seamless workflow allows you to manage tournament rosters and killer assignments while the bot is live.

## Security Note

This web UI is intended for local development and administration. In production, consider adding authentication and running behind a reverse proxy with SSL.