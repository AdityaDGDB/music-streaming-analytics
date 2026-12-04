"""
Generate the two raw CSV files used by the Cadence Music Analytics Power BI project.

    data/tracks.csv   ~1,200 tracks  (dimension)
    data/streams.csv  ~200,000 plays (fact, 2024-01-01 .. 2025-12-31)

Artist and track names are invented. The data follows realistic patterns: a few tracks
take most plays, listening peaks in the evening, year-on-year growth, December
seasonality and skip behaviour that depends on discovery source and genre.

Standard library only. Run:  python scripts/generate_data.py
"""

import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 42
N_TRACKS = 1200
N_ARTISTS = 220
N_USERS = 9000
N_STREAMS = 200_000
START = date(2024, 1, 1)
END = date(2025, 12, 31)

rng = random.Random(SEED)
OUT = Path(__file__).resolve().parent.parent / "data"
OUT.mkdir(exist_ok=True)

# --------------------------------------------------------------------------- names
ADJ = ["Velvet", "Neon", "Paper", "Golden", "Silent", "Electric", "Hollow", "Crimson",
       "Lunar", "Wild", "Glass", "Static", "Midnight", "Copper", "Faded", "Solar",
       "Indigo", "Broken", "Northern", "Lucky", "Saint", "Wandering", "Atomic", "Pale"]
NOUN = ["Harbor", "Saints", "Echo", "Foxes", "Avenue", "Machines", "Rivers", "Tigers",
        "Signal", "Gardens", "Ghosts", "Parade", "Motel", "Comets", "Lanterns", "Wolves",
        "Kites", "Satellites", "Orchard", "Tides", "Mirrors", "Arcade", "Atlas", "Owls"]
FIRST = ["Mira", "Jonah", "Leila", "Theo", "Ari", "Nova", "Kai", "Sana", "Elio", "Juno",
         "Rafa", "Ivy", "Odin", "Zara", "Milo", "Esme", "Remy", "Yuki", "Cass", "Lior"]
LAST = ["Vale", "Okafor", "Lindqvist", "Moreau", "Hart", "Kenji", "Solis", "Brandt",
        "Quinn", "Adeyemi", "Rosen", "Castell", "Marsh", "Ito", "Delacroix", "Wren"]
WORDS = ["Gravity", "Summer", "Static", "Heartbeat", "Neon", "Ocean", "Highway", "Ember",
         "Satellite", "Lights", "Paper", "Rain", "Fever", "Dreams", "Midnight", "Gold",
         "Shadows", "Bloom", "Velocity", "Horizon", "Echoes", "Wildfire", "Cherry", "Skyline",
         "Window", "Daydream", "Thunder", "Silver", "Afterglow", "Runaway", "Polaroid", "Tides"]
LINK = ["of", "in", "and", "on", "for", "under", "after"]

GENRES = {  # genre: (weight, skip_bias, (bpm_lo, bpm_hi), (energy_lo, energy_hi))
    "Pop": (24, 0.00, (95, 130), (0.55, 0.90)),
    "Hip-Hop": (20, 0.03, (80, 100), (0.55, 0.85)),
    "Electronic": (14, 0.04, (118, 132), (0.65, 0.98)),
    "Rock": (12, 0.02, (100, 150), (0.60, 0.95)),
    "R&B": (10, -0.02, (65, 100), (0.35, 0.70)),
    "Indie": (8, 0.01, (90, 135), (0.40, 0.80)),
    "Latin": (7, -0.01, (90, 110), (0.60, 0.92)),
    "Lo-Fi": (3, -0.05, (70, 90), (0.15, 0.45)),
    "Jazz": (2, -0.03, (80, 140), (0.20, 0.55)),
}
LABELS = ["Northlight Records", "Bluebird Music", "Sidewalk Sounds", "Kestrel Audio", "Independent"]

COUNTRIES = {  # code: (weight, utc_offset_hours)
    "US": (26, -5), "GB": (9, 0), "DE": (8, 1), "BR": (9, -3), "IN": (11, 5),
    "MX": (6, -6), "FR": (6, 1), "JP": (5, 9), "CA": (5, -5), "AU": (4, 10),
    "ES": (4, 1), "SE": (2, 1), "NG": (3, 1), "KR": (2, 9),
}
DEVICES = {"Mobile": 58, "Desktop": 17, "Smart Speaker": 9, "Tablet": 7, "Web": 9}
SOURCES = {"Playlist": (36, 0.18), "Recommended": (22, 0.30), "Search": (14, 0.08),
           "Album": (13, 0.10), "Radio": (15, 0.38)}  # source: (weight, base skip prob)
# relative listening volume per local hour (0-23)
HOUR_CURVE = [3, 2, 1.2, 0.8, 0.6, 0.8, 2, 4, 6, 6, 5.5, 5.5, 6, 6, 5.5, 5.5, 6, 7.5, 8.5, 9, 9, 8, 6.5, 4.5]
MONTH_SEASON = [0.92, 0.88, 0.95, 0.97, 1.0, 1.02, 1.05, 1.05, 0.98, 1.0, 1.04, 1.18]
WEEKDAY = [0.95, 0.96, 0.97, 0.99, 1.07, 1.06, 1.0]


def pick(weights: dict):
    keys = list(weights)
    w = [v[0] if isinstance(v, tuple) else v for v in weights.values()]
    return rng.choices(keys, weights=w, k=1)[0]


def messy(text: str, p: float = 0.06) -> str:
    """Vary casing / whitespace the way raw exports often do."""
    if rng.random() > p:
        return text
    return rng.choice([text.lower(), text.upper(), f" {text}", f"{text} ", f"  {text.lower()} "])


# ------------------------------------------------------------------------- artists
artist_names = set()
while len(artist_names) < N_ARTISTS:
    if rng.random() < 0.55:
        artist_names.add(f"The {rng.choice(ADJ)} {rng.choice(NOUN)}" if rng.random() < 0.4
                         else f"{rng.choice(ADJ)} {rng.choice(NOUN)}")
    else:
        artist_names.add(f"{rng.choice(FIRST)} {rng.choice(LAST)}")
artists = []
for name in sorted(artist_names):
    artists.append({"name": name, "genre": pick(GENRES), "label": rng.choice(LABELS),
                    "pop": min(12.0, rng.paretovariate(1.4))})

# -------------------------------------------------------------------------- tracks
def title() -> str:
    r = rng.random()
    if r < 0.4:
        return f"{rng.choice(WORDS)} {rng.choice(WORDS)}"
    if r < 0.75:
        return f"{rng.choice(WORDS)} {rng.choice(LINK)} {rng.choice(WORDS)}"
    return rng.choice(WORDS)

tracks = []
used = set()
for i in range(1, N_TRACKS + 1):
    a = rng.choices(artists, weights=[x["pop"] ** 0.5 for x in artists])[0]
    while True:
        t = title()
        if (a["name"], t) not in used:
            used.add((a["name"], t))
            break
    genre = a["genre"] if rng.random() < 0.85 else pick(GENRES)
    _, _, bpm_r, en_r = GENRES[genre]
    release = START - timedelta(days=rng.randint(0, 365 * 8)) if rng.random() < 0.7 \
        else START + timedelta(days=rng.randint(0, (END - START).days - 30))
    tracks.append({
        "track_id": f"TR{i:05d}",
        "track_name": t,
        "artist": a["name"],
        "album": f"{rng.choice(WORDS)} {rng.choice(['Sessions', 'Tapes', 'EP', 'Vol. 1', 'Vol. 2', ''])}".strip(),
        "genre": genre,
        "label": a["label"],
        "release_date": release,
        "duration_sec": int(min(420, max(105, rng.gauss(205, 40)))),
        "explicit": rng.random() < (0.45 if genre == "Hip-Hop" else 0.12),
        "bpm": rng.randint(*bpm_r),
        "energy": round(rng.uniform(*en_r), 3),
        "weight": a["pop"] * rng.lognormvariate(0, 0.8),
    })

with open(OUT / "tracks.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["track_id", "track_name", "artist", "album", "genre", "label",
                "release_date", "duration_sec", "explicit", "bpm", "energy"])
    for t in tracks:
        w.writerow([t["track_id"], messy(t["track_name"], 0.03), messy(t["artist"], 0.04), t["album"],
                    messy(t["genre"], 0.10), t["label"], t["release_date"].isoformat(),
                    t["duration_sec"], str(t["explicit"]), t["bpm"], t["energy"]])

# --------------------------------------------------------------------------- users
users = []
for u in range(1, N_USERS + 1):
    signup = START + timedelta(days=int(((END - START).days) * (rng.random() ** 0.8)) - 200)
    users.append({
        "id": f"U{u:05d}",
        "country": pick(COUNTRIES),
        "device": pick(DEVICES),
        "plan": "Premium" if rng.random() < 0.44 else "Free",
        "signup": max(START, signup),
        "activity": rng.paretovariate(1.6),
        "fav": rng.choice(list(GENRES)),
    })

# ------------------------------------------------------------------------- streams
days = [START + timedelta(days=d) for d in range((END - START).days + 1)]
day_w = []
for d in days:
    growth = 1 + 0.28 * ((d - START).days / 365)  # ~28 % YoY growth
    day_w.append(growth * MONTH_SEASON[d.month - 1] * WEEKDAY[d.weekday()])

from itertools import accumulate

day_cw = list(accumulate(day_w))
user_cw = list(accumulate(x["activity"] for x in users))
track_cw = list(accumulate(t["weight"] for t in tracks))
old_tracks = [t for t in tracks if t["release_date"] < START]
old_cw = list(accumulate(t["weight"] for t in old_tracks))
by_genre = {g: [t for t in tracks if t["genre"] == g] for g in GENRES}
by_genre_cw = {g: list(accumulate(t["weight"] for t in ts)) for g, ts in by_genre.items()}

rows = []
sid = 1_000_000
for _ in range(N_STREAMS):
    d = rng.choices(days, cum_weights=day_cw)[0]
    while True:  # heavy listeners stream more; users mostly stream after signing up
        u = rng.choices(users, cum_weights=user_cw)[0]
        if u["signup"] <= d or rng.random() < 0.15:
            break
    # 55 % of plays come from the user's favourite genre
    if rng.random() < 0.55 and by_genre[u["fav"]]:
        t = rng.choices(by_genre[u["fav"]], cum_weights=by_genre_cw[u["fav"]])[0]
    else:
        t = rng.choices(tracks, cum_weights=track_cw)[0]
    if t["release_date"] > d:  # can't stream before release -> fall back to catalogue
        t = rng.choices(old_tracks, cum_weights=old_cw)[0]
    src = pick(SOURCES)
    p_skip = SOURCES[src][1] + GENRES[t["genre"]][1] + (0.06 if u["plan"] == "Free" else -0.03)
    skipped = rng.random() < max(0.02, p_skip)
    secs = rng.randint(4, 30) if skipped else int(t["duration_sec"] * rng.uniform(0.72, 1.0))
    hour = rng.choices(range(24), weights=HOUR_CURVE)[0]
    ts = datetime(d.year, d.month, d.day, hour, rng.randint(0, 59), rng.randint(0, 59))
    device = u["device"] if rng.random() < 0.8 else pick(DEVICES)
    sid += rng.randint(1, 3)
    rows.append([sid, ts.strftime("%Y-%m-%d %H:%M:%S"), u["id"], t["track_id"],
                 messy(u["country"], 0.05), messy(device.lower().replace(" ", "_") if rng.random() < 0.05 else device, 0.06),
                 messy(u["plan"], 0.05), src, secs, int(skipped)])

# a few missing durations and repeated rows, as in raw event logs
for r in rng.sample(rows, int(len(rows) * 0.004)):
    r[8] = ""
rows.extend([list(r) for r in rng.sample(rows, int(len(rows) * 0.006))])
rows.sort(key=lambda r: r[1])

with open(OUT / "streams.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["stream_id", "played_at", "user_id", "track_id", "country_code", "device",
                "plan", "source", "seconds_played", "skipped"])
    w.writerows(rows)

print(f"tracks.csv : {len(tracks):,} rows")
print(f"streams.csv: {len(rows):,} rows  ->  {OUT}")
