import re
import unicodedata

CYRILLIC_TO_LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "dj", "е": "e",
    "ж": "z", "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj",
    "м": "m", "н": "n", "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s",
    "т": "t", "ћ": "c", "у": "u", "ф": "f", "х": "h", "ц": "c", "ч": "c",
    "џ": "dz", "ш": "s", "đ": "dj",
}

NOISE_WORDS = (
    "urban municipality",
    "municipality",
    "gradska opstina",
)

TOWN_ALIASES = {
    "belgrade": "beograd",
    "belgrad": "beograd",
}

BELGRADE_POSTCODE_PREFIX = "11"


def normalize_town(text):
    text = unicodedata.normalize("NFC", str(text or "")).strip().lower()

    text = "".join(
        CYRILLIC_TO_LATIN.get(char, char)
        for char in text
    )

    text = unicodedata.normalize("NFKD", text)

    text = "".join(
        char for char in text
        if not unicodedata.combining(char)
    )

    text = " ".join(text.split())

    for word in NOISE_WORDS:
        text = re.sub(r"\b" + re.escape(word) + r"\b", " ", text)

    text = " ".join(text.split())

    return TOWN_ALIASES.get(text, text)


BELGRADE_DISTRICTS = (
    "Barajevo", "Čukarica", "Grocka", "Lazarevac", "Mladenovac", "Novi Beograd",
    "Obrenovac", "Palilula", "Rakovica", "Savski venac", "Sopot", "Stari grad",
    "Surčin", "Voždovac", "Vračar", "Zemun", "Zvezdara",
)
DISTRICT_KEYS = {normalize_town(name) for name in BELGRADE_DISTRICTS}
LABELS = {normalize_town(name): name for name in (
    *BELGRADE_DISTRICTS, "Beograd", "Čačak", "Niš", "Pančevo", "Šabac", "Požarevac",
    "Vršac", "Smederevo", "Subotica", "Valjevo", "Novi Sad", "Vrnjačka Banja",
    "Preševo", "Paraćin", "Željuša", "Kruševac", "Kragujevac", "Aranđelovac",
    "Inđija", "Kopaonik", "Užice", "Ćuprija", "Čajetina", "Bačka Topola",
    "Sremska Mitrovica", "Bačka Palanka", "Šid", "Velika Plana", "Palić",
)}


def belgrade_postcode(address):
    code = str(address.get("Postcode") or "").strip()
    return len(code) == 5 and code.isdigit() and code.startswith(BELGRADE_POSTCODE_PREFIX)


def town_from_address(address):
    town = normalize_town(address.get("Town"))
    if town and town not in {"n/a", "-", "unknown"}:
        return town

    # Only trust a known location following this specific venue name.
    title = normalize_town(address.get("Title"))
    if "stop shop " in title:
        candidate = title.rsplit("stop shop ", 1)[1].strip(" -,.")
        if candidate in LABELS:
            return candidate

    if belgrade_postcode(address):
        return "beograd"
    return ""


def location_fields(address):
    key = town_from_address(address)
    if not key:
        return {}
    # A matching postcode distinguishes e.g. Palilula in Belgrade from Niš.
    if key in DISTRICT_KEYS and belgrade_postcode(address):
        return {"town": "beograd", "district": key}
    return {"town": key}
