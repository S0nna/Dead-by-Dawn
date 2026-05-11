"""
Text normalization utilities for team name processing.
"""

import unicodedata
import re


def normalize_team_name(name: str) -> str:
    """
    Normalize team names for role matching.
    Handles Unicode characters, case conversion, and special formatting.
    """
    # First normalize Unicode to composed form (NFC) to handle combining characters
    normalized = unicodedata.normalize('NFC', name)
    # Convert to lowercase
    normalized = normalized.lower()
    # Replace hyphens with spaces
    normalized = normalized.replace("-", " ")
    # Remove extra whitespace
    normalized = re.sub(r'\s+', ' ', normalized).strip()

    # Handle common Unicode characters that might cause issues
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
        ''': "'", ''': "'",
        '"': '"', '"': '"',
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