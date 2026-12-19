"""Small city -> pincode-prefix map shared by the generator, scorer and parser.

Only the first three digits are used for the mismatch check, because a real
city has many pincodes but they share a prefix. Keeping one map in one place
means the generator and the scorer can never disagree about what a
"mismatch" is.
"""

CITY_PINCODE_PREFIX = {
    "Mumbai": "400",
    "Delhi": "110",
    "Bengaluru": "560",
    "Hyderabad": "500",
    "Chennai": "600",
    "Kolkata": "700",
    "Pune": "411",
    "Ahmedabad": "380",
    "Jaipur": "302",
    "Lucknow": "226",
    "Nagpur": "440",
    "Nanded": "431",
}

# One representative full pincode per city, used when generating orders.
CITY_PINCODE = {
    "Mumbai": "400001",
    "Delhi": "110001",
    "Bengaluru": "560001",
    "Hyderabad": "500001",
    "Chennai": "600001",
    "Kolkata": "700001",
    "Pune": "411001",
    "Ahmedabad": "380001",
    "Jaipur": "302001",
    "Lucknow": "226001",
    "Nagpur": "440001",
    "Nanded": "431601",
}


def pincode_matches_city(pincode: str, city: str) -> bool:
    """True if the pincode prefix belongs to the city (unknown city -> True,
    so we never punish an order just because our map is small)."""
    prefix = CITY_PINCODE_PREFIX.get((city or "").strip().title())
    if prefix is None:
        return True
    return str(pincode).strip().startswith(prefix)
