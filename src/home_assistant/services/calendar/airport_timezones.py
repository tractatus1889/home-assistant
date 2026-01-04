"""
Airport code to timezone mappings.

This module provides timezone information for major airports worldwide.
"""

# Major US and international airport timezones
# Format: "AIRPORT_CODE": "IANA_Timezone"
AIRPORT_TIMEZONES = {
    # US East Coast
    "JFK": "America/New_York",
    "LGA": "America/New_York",
    "EWR": "America/New_York",
    "BOS": "America/New_York",
    "PHL": "America/New_York",
    "DCA": "America/New_York",
    "IAD": "America/New_York",
    "BWI": "America/New_York",
    "ATL": "America/New_York",
    "MIA": "America/New_York",
    "FLL": "America/New_York",
    "MCO": "America/New_York",
    "TPA": "America/New_York",
    "CLT": "America/New_York",
    "RDU": "America/New_York",
    "PIT": "America/New_York",
    "BUF": "America/New_York",
    "DTW": "America/Detroit",

    # US Central
    "ORD": "America/Chicago",
    "MDW": "America/Chicago",
    "DFW": "America/Chicago",
    "DAL": "America/Chicago",
    "IAH": "America/Chicago",
    "HOU": "America/Chicago",
    "MSP": "America/Chicago",
    "STL": "America/Chicago",
    "MCI": "America/Chicago",
    "MKE": "America/Chicago",
    "MSY": "America/Chicago",
    "SAT": "America/Chicago",
    "AUS": "America/Chicago",
    "OKC": "America/Chicago",
    "MEM": "America/Chicago",
    "BNA": "America/Chicago",

    # US Mountain
    "DEN": "America/Denver",
    "SLC": "America/Denver",
    "PHX": "America/Phoenix",  # Arizona doesn't observe DST
    "ABQ": "America/Denver",
    "ELP": "America/Denver",
    "BOI": "America/Boise",

    # US West Coast
    "LAX": "America/Los_Angeles",
    "SFO": "America/Los_Angeles",
    "SJC": "America/Los_Angeles",
    "OAK": "America/Los_Angeles",
    "SAN": "America/Los_Angeles",
    "SEA": "America/Los_Angeles",
    "PDX": "America/Los_Angeles",
    "LAS": "America/Los_Angeles",
    "SMF": "America/Los_Angeles",
    "SNA": "America/Los_Angeles",
    "BUR": "America/Los_Angeles",
    "ONT": "America/Los_Angeles",

    # Alaska & Hawaii
    "ANC": "America/Anchorage",
    "FAI": "America/Anchorage",
    "HNL": "Pacific/Honolulu",
    "OGG": "Pacific/Honolulu",
    "KOA": "Pacific/Honolulu",
    "LIH": "Pacific/Honolulu",

    # Canada
    "YYZ": "America/Toronto",
    "YUL": "America/Montreal",
    "YVR": "America/Vancouver",
    "YYC": "America/Edmonton",
    "YOW": "America/Toronto",

    # UK & Ireland
    "LHR": "Europe/London",
    "LGW": "Europe/London",
    "MAN": "Europe/London",
    "EDI": "Europe/London",
    "DUB": "Europe/Dublin",

    # Europe
    "CDG": "Europe/Paris",
    "ORY": "Europe/Paris",
    "FRA": "Europe/Berlin",
    "AMS": "Europe/Amsterdam",
    "MAD": "Europe/Madrid",
    "BCN": "Europe/Madrid",
    "FCO": "Europe/Rome",
    "MXP": "Europe/Rome",
    "ZRH": "Europe/Zurich",
    "VIE": "Europe/Vienna",
    "BRU": "Europe/Brussels",
    "CPH": "Europe/Copenhagen",
    "ARN": "Europe/Stockholm",
    "OSL": "Europe/Oslo",
    "HEL": "Europe/Helsinki",

    # Asia
    "NRT": "Asia/Tokyo",
    "HND": "Asia/Tokyo",
    "ICN": "Asia/Seoul",
    "PVG": "Asia/Shanghai",
    "PEK": "Asia/Shanghai",
    "HKG": "Asia/Hong_Kong",
    "SIN": "Asia/Singapore",
    "BKK": "Asia/Bangkok",
    "KUL": "Asia/Kuala_Lumpur",
    "DEL": "Asia/Kolkata",
    "BOM": "Asia/Kolkata",
    "DXB": "Asia/Dubai",

    # Australia & New Zealand
    "SYD": "Australia/Sydney",
    "MEL": "Australia/Melbourne",
    "BNE": "Australia/Brisbane",
    "PER": "Australia/Perth",
    "AKL": "Pacific/Auckland",

    # South America
    "GRU": "America/Sao_Paulo",
    "GIG": "America/Sao_Paulo",
    "EZE": "America/Argentina/Buenos_Aires",
    "SCL": "America/Santiago",
    "BOG": "America/Bogota",
    "LIM": "America/Lima",

    # Mexico
    "MEX": "America/Mexico_City",
    "CUN": "America/Cancun",
    "GDL": "America/Mexico_City",
    "MTY": "America/Monterrey",
}


def get_airport_timezone(airport_code: str) -> str:
    """
    Get the IANA timezone for an airport code.

    Args:
        airport_code: 3-letter IATA airport code

    Returns:
        IANA timezone string (e.g., "America/New_York")
        Returns "UTC" if airport not found
    """
    # Clean up the airport code (remove spaces, convert to uppercase)
    code = airport_code.strip().upper()

    # Try to extract just the code if it's part of a longer string
    # e.g., "JFK (John F. Kennedy)" -> "JFK"
    if " " in code or "(" in code:
        code = code.split()[0].split("(")[0].strip()

    # Look up in the mapping
    return AIRPORT_TIMEZONES.get(code, "UTC")
