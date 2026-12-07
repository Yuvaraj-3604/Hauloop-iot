"""Offline helpers: distance and a tiny reverse-geocoder (nearest known town).
Replace reverse_geocode() with Google Maps / Nominatim when moving to production."""
import math

PLACES = [
    ("Coimbatore", 11.0168, 76.9558), ("Neelambur", 11.0560, 77.0880), ("Karumathampatti", 11.1100, 77.1700),
    ("Avinashi", 11.1920, 77.2680), ("Tiruppur", 11.1085, 77.3411), ("Chennai Central", 13.0827, 80.2707),
    ("Poonamallee", 13.0480, 80.0950), ("Sriperumbudur", 12.9670, 79.9470), ("Kanchipuram", 12.8342, 79.7036),
    ("Arcot", 12.9050, 79.3190), ("Vellore", 12.9165, 79.1325), ("Bengaluru", 12.9716, 77.5946),
    ("Electronic City", 12.8399, 77.6770), ("Attibele", 12.7790, 77.7710), ("Hosur", 12.7409, 77.8253),
    ("Madurai", 9.9252, 78.1198), ("Melur", 10.0320, 78.3380), ("Viralimalai", 10.6020, 78.5470),
    ("Tiruchirappalli", 10.7905, 78.7047), ("Salem", 11.6643, 78.1460), ("Sankagiri", 11.4740, 77.8680),
    ("Erode", 11.3410, 77.7172), ("Hyderabad", 17.3850, 78.4867), ("Shamshabad", 17.2400, 78.4290),
    ("Jadcherla", 16.7630, 78.1440), ("Kothakota", 16.3600, 77.9900), ("Kurnool", 15.8281, 78.0373),
    ("Mahabalipuram", 12.6208, 80.1945), ("Tindivanam", 12.2340, 79.6550), ("Puducherry", 11.9416, 79.8083),
    ("Ramanagara", 12.7150, 77.2810), ("Mandya", 12.5223, 76.8970), ("Mysuru", 12.2958, 76.6394),
    ("Walayar", 10.8450, 76.8360), ("Palakkad", 10.7867, 76.6548), ("Kovilpatti", 9.1720, 77.8690),
    ("Thoothukudi", 8.7642, 78.1348), ("Thanjavur", 10.7870, 79.1378), ("Gummidipoondi", 13.4070, 80.1090),
    ("Sullurpeta", 13.7000, 80.0190), ("Nellore", 14.4426, 79.9865), ("Virudhunagar", 9.5680, 77.9620),
]
STATE = {"Hyderabad": "Telangana", "Shamshabad": "Telangana", "Jadcherla": "Telangana", "Kothakota": "Telangana",
         "Kurnool": "Andhra Pradesh", "Sullurpeta": "Andhra Pradesh", "Nellore": "Andhra Pradesh", "Ramanagara": "Karnataka", "Mandya": "Karnataka", "Mysuru": "Karnataka", "Walayar": "Kerala", "Palakkad": "Kerala", "Puducherry": "Puducherry", "Bengaluru": "Karnataka", "Electronic City": "Karnataka", "Attibele": "Karnataka"}


def haversine_km(a_lat, a_lng, b_lat, b_lng):
    r = 6371.0
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp, dl = p2 - p1, math.radians(b_lng - a_lng)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def bearing(a_lat, a_lng, b_lat, b_lng):
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dl = math.radians(b_lng - a_lng)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def reverse_geocode(lat, lng):
    if not lat or not lng:
        return ""
    name, plat, plng = min(PLACES, key=lambda p: haversine_km(lat, lng, p[1], p[2]))
    d = haversine_km(lat, lng, plat, plng)
    state = STATE.get(name, "Tamil Nadu")
    return f"{name}, {state}" if d < 2 else f"{d:.1f} km from {name}, {state}"


# ---- exact address for the REAL device (OpenStreetMap Nominatim, cached; falls back to the offline list) ----
_addr_cache = {}


def reverse_geocode_exact(lat, lng):
    """Street / area level address. Used only for the live lock (Nominatim allows ~1 request/second)."""
    if not lat or not lng:
        return ""
    key = (round(lat, 4), round(lng, 4))
    if key in _addr_cache:
        return _addr_cache[key]
    try:
        import json, urllib.request
        url = f"https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat={lat}&lon={lng}&zoom=17&addressdetails=1"
        req = urllib.request.Request(url, headers={"User-Agent": "Hauloop-IoT-mock/1.0", "Accept-Language": "en"})
        j = json.loads(urllib.request.urlopen(req, timeout=5).read())
        a = j.get("address", {})
        parts = [a.get("road"), a.get("neighbourhood") or a.get("suburb") or a.get("village") or a.get("hamlet"),
                 a.get("city") or a.get("town") or a.get("county") or a.get("state_district"), a.get("state")]
        seen, out = set(), []
        for p in parts:
            if p and p not in seen:
                seen.add(p); out.append(p)
        addr = ", ".join(out) or j.get("display_name", "")
    except Exception:
        addr = reverse_geocode(lat, lng)   # offline / no internet
        return addr                        # don't cache the fallback, retry online next time
    _addr_cache[key] = addr
    return addr


# ---- non-blocking exact address for real trackers: returns the cached street address, or the offline
# name while a background lookup runs (at most one lookup at a time, ~1/s Nominatim limit) ----
import threading as _th
_pending = set()
_lock = _th.Lock()


def reverse_geocode_live(lat, lng):
    if not lat or not lng:
        return ""
    key = (round(lat, 4), round(lng, 4))
    if key in _addr_cache:
        return _addr_cache[key]
    with _lock:
        start = not _pending
        if start:
            _pending.add(key)
    if start:
        def run():
            try:
                reverse_geocode_exact(lat, lng)
            finally:
                with _lock:
                    _pending.discard(key)
        _th.Thread(target=run, daemon=True).start()
    return reverse_geocode(lat, lng)
