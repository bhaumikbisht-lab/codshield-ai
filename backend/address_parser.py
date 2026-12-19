"""Parse a messy Indian address into structured fields.

Two layers:
  1. Gemini (only if GEMINI_API_KEY is set) - good at Hinglish free text.
  2. Rule/regex fallback - always available, no key, no network.

The fallback is not a demo shortcut, it is the production safety net: if
Gemini is down, slow, or returns junk, scoring still works. The response
says which layer produced it ("source": "gemini" | "rules") so the UI and
the pitch can be honest about it.
"""

import json
import os
import re
import urllib.request

from cities import CITY_PINCODE_PREFIX

HOUSE_PATTERNS = [
    r"\b(?:house|h\.?)\s*(?:no\.?|number)?\s*[:\-]?\s*(\d+[A-Za-z]?)",
    r"\bflat\s*(?:no\.?)?\s*[:\-]?\s*(\d+[A-Za-z]?)",
    r"\bplot\s*(?:no\.?)?\s*[:\-]?\s*(\d+[A-Za-z]?)",
    r"\broom\s*(?:no\.?)?\s*[:\-]?\s*(\d+[A-Za-z]?)",
    r"\b(\d{1,4})\s*[,/]\s*[A-Za-z]\s*wing\b",
    r"\bmakaan\s*(?:no\.?)?\s*(\d+)",
    r"\bghar\s*(?:no\.?)?\s*(\d+)",
]
STREET_WORDS = [
    "road", "marg", "street", "gali", "lane", "nagar", "chowk", "bazaar",
    "bazar", "colony", "society", "heights", "apartment", "enclave", "puram",
    "wadi", "peth", "mohalla", "sector", "phase", "layout", "extension",
]
LANDMARK_HINTS = [
    "near", "opp", "opposite", "behind", "beside", "next to", "in front of",
    "ke paas", "ke samne", "ke saamne", "ke peeche", "ke bagal", "ke upar",
    "ke neeche", "paas wala", "samne wala",
]


def _find_house_no(text: str):
    low = text.lower()
    for pattern in HOUSE_PATTERNS:
        m = re.search(pattern, low)
        if m:
            return m.group(1)
    return None


def _find_landmark(text: str):
    for part in re.split(r"[,;]", text):
        low = part.strip().lower()
        if any(hint in low for hint in LANDMARK_HINTS):
            return part.strip()
    return None


def parse_address_rules(address: str) -> dict:
    """Deterministic fallback parser. Also used by the scorer, so the
    scorer's idea of 'incomplete address' is exactly what a human sees."""
    text = (address or "").strip()
    low = text.lower()

    pincode_match = re.search(r"\b(\d{6})\b", text)
    pincode = pincode_match.group(1) if pincode_match else None

    city = None
    for name in CITY_PINCODE_PREFIX:
        if name.lower() in low:
            city = name
            break

    house_no = _find_house_no(text)
    landmark = _find_landmark(text)

    street = None
    for part in re.split(r"[,;]", text):
        if any(word in part.strip().lower() for word in STREET_WORDS):
            street = part.strip()
            break

    flags = []
    if not house_no:
        flags.append("house_no_missing")
    if not street:
        flags.append("street_missing")
    if not landmark:
        flags.append("landmark_missing")
    if not pincode:
        flags.append("pincode_missing")
    if not city:
        flags.append("city_missing")

    return {
        "house_no": house_no,
        "street": street,
        "landmark": landmark,
        "area": street,
        "city": city,
        "pincode": pincode,
        "is_complete": bool(house_no and street and pincode),
        "quality_flags": flags,
        "source": "rules",
    }


def _parse_with_gemini(address: str):
    """Returns parsed dict or None on any failure. Never raises."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None
    prompt = (
        "Extract fields from this Indian delivery address. Reply with ONLY "
        "a JSON object with keys: house_no, street, landmark, area, city, "
        "pincode, is_complete (boolean), quality_flags (list of strings). "
        "Use null for anything missing. Address: " + address
    )
    body = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.0-flash:generateContent"
    )
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE)
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            return None
        parsed["source"] = "gemini"
        parsed.setdefault("quality_flags", [])
        return parsed
    except Exception:
        return None  # any failure -> caller falls back to rules


def parse_address(address: str) -> dict:
    """Gemini first when a key exists, rules otherwise / on failure."""
    parsed = _parse_with_gemini(address)
    if parsed is not None:
        return parsed
    return parse_address_rules(address)
