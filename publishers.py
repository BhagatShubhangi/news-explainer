"""
Publisher normalisation.

Several feeds can belong to one outlet (BBC World, BBC Business ...) and Google News
spells outlet names in many ways ("BBC News", "The Times of India", "ndtv.com").
canonical_publisher() maps all of them to one display name, so outlet counts,
the corroboration badge, storylines and Compare Outlets count each outlet once.
"""

import re

# Keys are lowercase, without a leading "the ".
_ALIASES = {
    "bbc": "BBC", "bbc news": "BBC", "bbc world": "BBC", "bbc.com": "BBC", "bbc.co.uk": "BBC",
    "guardian": "The Guardian", "guardian news": "The Guardian", "theguardian.com": "The Guardian",
    "npr": "NPR", "npr.org": "NPR", "npr news": "NPR",
    "dw": "Deutsche Welle", "dw.com": "Deutsche Welle", "dw news": "Deutsche Welle",
    "deutsche welle": "Deutsche Welle",
    "al jazeera": "Al Jazeera", "al jazeera english": "Al Jazeera", "aljazeera.com": "Al Jazeera",
    "hindu": "The Hindu", "thehindu.com": "The Hindu",
    "times of india": "Times of India", "toi": "Times of India",
    "timesofindia.indiatimes.com": "Times of India", "times of india news": "Times of India",
    "hindustan times": "Hindustan Times", "hindustantimes.com": "Hindustan Times", "ht": "Hindustan Times",
    "indian express": "The Indian Express", "indianexpress.com": "The Indian Express",
    "new indian express": "The New Indian Express", "newindianexpress.com": "The New Indian Express",
    "ndtv": "NDTV", "ndtv.com": "NDTV", "ndtv news": "NDTV",
    "economic times": "Economic Times", "economictimes.indiatimes.com": "Economic Times",
    "et": "Economic Times", "livemint": "Livemint", "mint": "Livemint", "live mint": "Livemint",
    "livemint.com": "Livemint", "scroll.in": "Scroll.in", "scroll": "Scroll.in",
    "india today": "India Today", "indiatoday.in": "India Today",
    "news18": "News18", "firstpost": "Firstpost", "business standard": "Business Standard",
    "reuters": "Reuters", "associated press": "Associated Press", "ap news": "Associated Press",
    "ap": "Associated Press", "cnn": "CNN", "the wire": "The Wire", "wire": "The Wire",
}


def canonical_publisher(name: str) -> str:
    """Returns one consistent outlet name for a feed name or Google News outlet string."""
    cleaned = re.sub(r"\s+", " ", (name or "").strip())
    if not cleaned:
        return "Unknown"
    key = re.sub(r"^the\s+", "", cleaned.lower()).rstrip(".")
    return _ALIASES.get(key) or _ALIASES.get(cleaned.lower()) or cleaned
