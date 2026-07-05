"""Intelligent category-to-emoji mapping with Indian context."""

CATEGORY_EMOJI_MAP = {
    # Food & Dining
    "food": "\U0001f354", "swiggy": "\U0001f355", "zomato": "\U0001f355", "restaurant": "\U0001f37d\ufe0f",
    "groceries": "\U0001f6d2", "grocery": "\U0001f6d2", "vegetables": "\U0001f96c", "fruits": "\U0001f34e",
    "dining": "\U0001f37d\ufe0f", "cafe": "\u2615", "coffee": "\u2615", "tea": "\U0001f375",
    "bakery": "\U0001f35e", "snacks": "\U0001f37f", "street food": "\U0001f958", "tiffin": "\U0001f371",
    "milk": "\U0001f95b", "dairy": "\U0001f95b",

    # Transport
    "fuel": "\u26fd", "petrol": "\u26fd", "diesel": "\u26fd", "cng": "\u26fd",
    "uber": "\U0001f697", "ola": "\U0001f697", "cab": "\U0001f695", "auto": "\U0001f6fa", "rickshaw": "\U0001f6fa",
    "metro": "\U0001f687", "bus": "\U0001f68c", "train": "\U0001f686", "railway": "\U0001f686",
    "flight": "\u2708\ufe0f", "parking": "\U0001f17f\ufe0f", "toll": "\U0001f6e3\ufe0f",
    "transport": "\U0001f697", "travel": "\u2708\ufe0f", "commute": "\U0001f687",

    # Housing
    "rent": "\U0001f3e0", "maintenance": "\U0001f3e2", "society": "\U0001f3e2",
    "electricity": "\U0001f4a1", "power": "\U0001f4a1", "water": "\U0001f4a7",
    "gas": "\U0001f525", "piped gas": "\U0001f525", "lpg": "\U0001f525",
    "internet": "\U0001f4f6", "wifi": "\U0001f4f6", "broadband": "\U0001f4f6",
    "phone": "\U0001f4f1", "mobile": "\U0001f4f1", "recharge": "\U0001f4f1",
    "dth": "\U0001f4fa", "cable": "\U0001f4fa",

    # Finance
    "salary": "\U0001f4b0", "income": "\U0001f4b0", "bonus": "\U0001f389",
    "investment": "\U0001f4c8", "sip": "\U0001f4ca", "mutual fund": "\U0001f4ca",
    "emi": "\U0001f3e6", "loan": "\U0001f3e6", "interest": "\U0001f3e6",
    "insurance": "\U0001f6e1\ufe0f", "lic": "\U0001f6e1\ufe0f", "premium": "\U0001f6e1\ufe0f",
    "tax": "\U0001f4cb", "gst": "\U0001f4cb", "income tax": "\U0001f4cb", "tds": "\U0001f4cb",
    "dividend": "\U0001f4b5", "returns": "\U0001f4b5", "cashback": "\U0001f4b5",
    "freelance": "\U0001f4bb", "consulting": "\U0001f4bc",

    # Shopping
    "amazon": "\U0001f4e6", "flipkart": "\U0001f4e6", "myntra": "\U0001f457",
    "shopping": "\U0001f6cd\ufe0f", "clothes": "\U0001f455", "clothing": "\U0001f455",
    "electronics": "\U0001f4f1", "gadgets": "\U0001f4f1",
    "furniture": "\U0001fa91", "home decor": "\U0001f3e1",
    "shoes": "\U0001f45f", "accessories": "\U0001f45c",

    # Health
    "medical": "\U0001f3e5", "medicine": "\U0001f48a", "hospital": "\U0001f3e5",
    "doctor": "\U0001f468\u200d\u2695\ufe0f", "pharmacy": "\U0001f48a", "apollo": "\U0001f3e5",
    "gym": "\U0001f4aa", "fitness": "\U0001f3c3", "yoga": "\U0001f9d8",
    "health": "\u2764\ufe0f",

    # Entertainment
    "netflix": "\U0001f3ac", "hotstar": "\U0001f3ac", "prime video": "\U0001f3ac",
    "movies": "\U0001f3ac", "cinema": "\U0001f3ac", "pvr": "\U0001f3ac",
    "spotify": "\U0001f3b5", "music": "\U0001f3b5", "gaana": "\U0001f3b5",
    "games": "\U0001f3ae", "gaming": "\U0001f3ae",
    "entertainment": "\U0001f3ad", "party": "\U0001f389", "outing": "\U0001f3a1",

    # Education
    "education": "\U0001f4da", "tuition": "\U0001f4da", "books": "\U0001f4d6",
    "school": "\U0001f3eb", "college": "\U0001f393", "course": "\U0001f4da",
    "coaching": "\U0001f4dd", "exam": "\U0001f4dd", "certification": "\U0001f393",
    "stationery": "\u270f\ufe0f",

    # Travel
    "hotel": "\U0001f3e8", "accommodation": "\U0001f3e8", "airbnb": "\U0001f3e8",
    "vacation": "\U0001f3d6\ufe0f", "holiday": "\U0001f3d6\ufe0f", "tour": "\U0001f5fa\ufe0f",
    "visa": "\U0001f6c2", "passport": "\U0001f6c2",

    # Kids & Family
    "kids": "\U0001f476", "baby": "\U0001f476", "childcare": "\U0001f476",
    "school fees": "\U0001f3eb", "daycare": "\U0001f476",
    "toys": "\U0001f9f8",

    # Personal Care
    "beauty": "\U0001f485", "salon": "\U0001f487", "spa": "\U0001f486",
    "haircut": "\U0001f487", "grooming": "\U0001f487",
    "laundry": "\U0001f454", "dry clean": "\U0001f454",

    # Household
    "cleaning": "\U0001f9f9", "maid": "\U0001f9f9", "domestic help": "\U0001f9f9",
    "repair": "\U0001f527", "plumber": "\U0001f527", "electrician": "\U0001f527",
    "pest control": "\U0001f41b",

    # Giving
    "gift": "\U0001f381", "donation": "\U0001f932", "charity": "\U0001f932",
    "temple": "\U0001f6d5", "pooja": "\U0001f6d5", "religious": "\U0001f6d5",

    # Pets
    "pet": "\U0001f43e", "vet": "\U0001f43e", "dog": "\U0001f415", "cat": "\U0001f408",

    # Misc
    "subscription": "\U0001f4f1", "membership": "\U0001f3cb\ufe0f",
    "newspaper": "\U0001f4f0", "magazine": "\U0001f4f0",
    "tips": "\U0001f4b8", "miscellaneous": "\U0001f4cc", "other": "\U0001f4cc",
    "transfer": "\U0001f504", "savings": "\U0001f3e6",
}

DEFAULT_EMOJI = {
    "income": "\U0001f4b0",
    "expense": "\U0001f4b8",
}


def suggest_emoji(category_name: str, category_type: str = "expense") -> str:
    """Suggest an emoji based on category name using fuzzy matching."""
    name = category_name.lower().strip()

    # Exact match
    if name in CATEGORY_EMOJI_MAP:
        return CATEGORY_EMOJI_MAP[name]

    # Partial match (keyword in name or name in keyword)
    for keyword, emoji in CATEGORY_EMOJI_MAP.items():
        if keyword in name or name in keyword:
            return emoji

    # Word-level match (any word in name matches a keyword)
    words = name.split()
    for word in words:
        if word in CATEGORY_EMOJI_MAP:
            return CATEGORY_EMOJI_MAP[word]

    # Default by type
    return DEFAULT_EMOJI.get(category_type, "\U0001f4cc")
