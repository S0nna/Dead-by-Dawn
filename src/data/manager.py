"""
Data management utilities for message IDs and caching.
"""

import json
import os
from typing import Dict, Optional, Union, List
from config.constants import (
    MESSAGE_IDS_FILE,
    DEFAULT_MESSAGE_IDS,
    CHANNELS_FILE,
    INFO_COMMANDS_FILE,
    DEFAULT_INFO_COMMANDS,
)


def load_message_ids() -> Dict[str, int]:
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


def save_message_ids(message_ids: Dict[str, int]):
    """Save message IDs to JSON file."""
    try:
        with open(MESSAGE_IDS_FILE, "w") as f:
            json.dump(message_ids, f, indent=2)
    except Exception as e:
        print(f"Error saving message IDs: {e}")


def load_channels() -> List[str]:
    """Load monitored channels from file."""
    if not os.path.exists(CHANNELS_FILE):
        print(f"Warning: {CHANNELS_FILE} not found, no channels will be monitored.")
        return []
    with open(CHANNELS_FILE, "r") as f:
        return [line.strip().lower() for line in f if line.strip() and not line.startswith("#")]


def save_channels(channels: List[str]):
    """Save monitored channels to file."""
    try:
        with open(CHANNELS_FILE, "w") as f:
            for channel in channels:
                f.write(f"{channel}\n")
    except Exception as e:
        print(f"Error saving channels: {e}")


def load_info_commands() -> Dict[str, str]:
    """Load markdown content for info slash commands."""
    if os.path.exists(INFO_COMMANDS_FILE):
        try:
            with open(INFO_COMMANDS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                result = DEFAULT_INFO_COMMANDS.copy()
                result.update({k: str(v) for k, v in data.items()})
                return result
        except Exception as e:
            print(f"Error loading info commands: {e}")
            return DEFAULT_INFO_COMMANDS.copy()
    save_info_commands(DEFAULT_INFO_COMMANDS.copy())
    return DEFAULT_INFO_COMMANDS.copy()


def save_info_commands(info_commands: Dict[str, str]):
    """Save markdown content for info slash commands."""
    try:
        with open(INFO_COMMANDS_FILE, "w", encoding="utf-8") as f:
            json.dump(info_commands, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving info commands: {e}")


# Global message cache
message_cache: Dict[int, Union[str, List[str]]] = {}


def format_content(content: str) -> Union[str, List[str]]:
    """Format content for Discord message limits."""
    if len(content) > 2000:
        chunks = []
        for i in range(0, len(content), 1900):
            chunks.append(content[i:i+1900])
        return chunks
    return content