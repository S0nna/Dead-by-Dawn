"""
Killer data persistence layer - stores and loads killer data from JSON.
This allows both the web UI and bot to share the same data without restarts.
"""

import json
import os
from typing import Dict, List
from data.killers import (
    KILLERS_BY_STAR, WORST_OF_THE_WORST, QUARTER_FINALS, SEMI_FINALS, FINALS, 
    TOURNAMENT_KILLER_MAPS, ROUND_SYSTEM
)

# Data file paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KILLER_DATA_FILE = os.path.join(PROJECT_ROOT, 'killer_data.json')

def save_killer_data_to_file():
    """Save all killer data to a JSON file for persistence."""
    data = {
        'killers_by_star': KILLERS_BY_STAR,
        'worst_of_the_worst': WORST_OF_THE_WORST,
        'quarter_finals': QUARTER_FINALS,
        'semi_finals': SEMI_FINALS,
        'finals': FINALS,
        'tournament_killer_maps': TOURNAMENT_KILLER_MAPS,
        'round_system': ROUND_SYSTEM
    }
    
    try:
        with open(KILLER_DATA_FILE, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"Killer data saved to {KILLER_DATA_FILE}")
        return True
    except Exception as e:
        print(f"Error saving killer data: {e}")
        return False

def load_killer_data_from_file():
    """Load killer data from JSON file and update the module data structures."""
    if not os.path.exists(KILLER_DATA_FILE):
        print(f"Killer data file not found at {KILLER_DATA_FILE}, using defaults from killers.py")
        return False
    
    try:
        with open(KILLER_DATA_FILE, 'r') as f:
            data = json.load(f)
        
        # Update the global data structures
        KILLERS_BY_STAR.clear()
        KILLERS_BY_STAR.update(data.get('killers_by_star', {}))
        
        WORST_OF_THE_WORST.clear()
        WORST_OF_THE_WORST.extend(data.get('worst_of_the_worst', []))
        
        QUARTER_FINALS.clear()
        QUARTER_FINALS.extend(data.get('quarter_finals', []))
        
        SEMI_FINALS.clear()
        SEMI_FINALS.extend(data.get('semi_finals', []))
        
        FINALS.clear()
        FINALS.extend(data.get('finals', []))
        
        TOURNAMENT_KILLER_MAPS.clear()
        TOURNAMENT_KILLER_MAPS.update(data.get('tournament_killer_maps', {}))
        
        ROUND_SYSTEM.clear()
        ROUND_SYSTEM.update({int(k): v for k, v in data.get('round_system', {}).items()})
        
        print(f"Killer data loaded from {KILLER_DATA_FILE}")
        return True
    except Exception as e:
        print(f"Error loading killer data: {e}")
        return False

def get_current_killer_data() -> Dict:
    """Get current killer data as a dictionary."""
    return {
        'killers_by_star': KILLERS_BY_STAR,
        'worst_of_the_worst': WORST_OF_THE_WORST,
        'quarter_finals': QUARTER_FINALS,
        'semi_finals': SEMI_FINALS,
        'finals': FINALS,
        'tournament_killer_maps': TOURNAMENT_KILLER_MAPS,
        'round_system': ROUND_SYSTEM
    }
