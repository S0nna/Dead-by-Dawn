"""
Data models and constants for the draft system.
"""

from typing import Dict, List, Optional

# Killer data structures
KILLERS_BY_STAR: Dict[int, List[Dict[str, List[str]]]] = {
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

# Round System
ROUND_SYSTEM: Dict[int, List[str]] = {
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

# Worst of the Worst System
WORST_OF_THE_WORST: List[Dict[str, List[str]]] = [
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

# Tournament Systems
QUARTER_FINALS: List[str] = [
    "Nurse", "Billy", "Blight", "Spirit", "Dracula", "Kaneki", "Singularity",
    "Deathslinger", "Wesker", "Plague", "Springtrap", "Unknown", "Artist",
    "Oni", "Demogorgon", "Freddy", "Ghostface", "Dredge", "Pig"
]

SEMI_FINALS: List[str] = [
    "Nurse", "Billy", "Blight", "Spirit", "Dracula", "Kaneki", "Singularity",
    "Houndmaster", "Deathslinger", "Wesker", "Artist", "Huntress", "Xenomorph",
    "Demogorgon", "Doctor", "Bubba", "Wraith", "Myers", "Ghostface"
]

FINALS: List[str] = [
    "Nurse", "Blight", "Billy", "Spirit", "Dracula", "Kaneki", "Singularity",
    "Houndmaster", "Deathslinger", "Pyramid Head", "Wesker", "Plague", "Springtrap",
    "Unknown", "Xenomorph", "Artist", "Huntress", "Oni", "Demogorgon", "Freddy",
    "Doctor", "Vecna", "Pinhead", "Nemesis", "Trickster", "Legion", "Bubba",
    "Wraith", "Ghostface", "Dredge", "Myers", "Sadako", "Pig"
]

# Tournament killer map pools
TOURNAMENT_KILLER_MAPS: Dict[str, List[str]] = {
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


def build_killer_map_pools() -> Dict[str, List[str]]:
    """Build the complete killer map pools dictionary."""
    killer_map_pools = {}

    # Build from KILLERS_BY_STAR
    for star, killer_list in KILLERS_BY_STAR.items():
        for killer in killer_list:
            killer_map_pools[killer["name"]] = killer["maps"]

    # Add Worst of the Worst
    for killer in WORST_OF_THE_WORST:
        killer_map_pools[killer["name"]] = killer["maps"]

    # Override with tournament maps
    for killer_name, maps in TOURNAMENT_KILLER_MAPS.items():
        killer_map_pools[killer_name] = maps

    return killer_map_pools


def get_all_killers_list() -> List[str]:
    """Get a list of all available killers."""
    all_killers = []
    for killer_list in KILLERS_BY_STAR.values():
        all_killers.extend([k["name"] for k in killer_list])
    return all_killers


# Build the killer map pools
killer_map_pools = build_killer_map_pools()
ALL_KILLERS_LIST = get_all_killers_list()