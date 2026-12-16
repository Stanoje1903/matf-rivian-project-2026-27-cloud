import unicodedata

CYRILLIC_TO_LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "dj", "е": "e", "ж": "z",
    "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n",
    "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "c", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "c", "џ": "dz", "ш": "s", "đ": "dj",
}

# Words OCM adds around a town name: "Novi Sad Municipality", "Градска општина Гроцка".
NOISE_WORDS = ("urban municipality", "municipality", "gradska opstina")

TOWN_ALIASES = {"belgrade": "beograd", "belgrad": "beograd"}

# Serbian postal codes 11000-11999 belong to the City of Belgrade.
BELGRADE_POSTCODE_PREFIX = "11"


def normalize_town(text):
    """'  Београд ', 'Belgrade', 'BEOGRAD' -> 'beograd'. Used both when writing and when searching."""
    # TODO: one step at a time, checking each on the towns you see in the table:
    #   1. no spaces at the ends, lower case                                  (done)
    #   2. Cyrillic to Latin (CYRILLIC_TO_LATIN)
    #   3. no diacritics: unicodedata.normalize("NFKD", text) splits "č" into "c" + a mark you can drop
    #   4. without NOISE_WORDS, single spaces
    #   5. TOWN_ALIASES
    return (text or "").strip().lower()


def town_from_address(address):
    """The town we store for a charger: OCM's town text, normalized."""
    # TODO: many chargers have no town at all. When the text is missing, a postal code
    #       that starts with BELGRADE_POSTCODE_PREFIX still tells us it is Belgrade.
    return normalize_town(address.get("Town"))
