"""Call-type discovery and playback tooling for Hawaii's introduced birds."""

__version__ = "0.2.0"

# Xeno-canto genus and species for each bird we can fetch.
SPECIES = {
    "common": ("Acridotheres", "tristis"),       # common myna, found across Hawaii
    "jungle": ("Acridotheres", "fuscus"),
    "crested": ("Acridotheres", "cristatellus"),
    "hill": ("Gracula", "religiosa"),
    "waxbill": ("Estrilda", "astrild"),          # common waxbill, mostly Oahu
}

NAMES = {
    "common": "Common myna",
    "jungle": "Jungle myna",
    "crested": "Crested myna",
    "hill": "Hill myna",
    "waxbill": "Common waxbill",
}

# Frequency band (Hz) that holds most of each bird's calls. Calls are found and
# compared inside this band. Waxbills call higher than mynas.
DEFAULT_BAND = (500, 8000)
BANDS = {"waxbill": (2000, 10000)}


# Shortest sound (seconds) counted as a call. Waxbill "pit" notes are short.
DEFAULT_MIN_DUR = 0.08
MIN_DURS = {"waxbill": 0.03}


def band(species: str | None) -> tuple[int, int]:
    return BANDS.get(species or "", DEFAULT_BAND)


def min_dur(species: str | None) -> float:
    return MIN_DURS.get(species or "", DEFAULT_MIN_DUR)
