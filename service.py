"""Business logic for the RBO Cinema assistant (no Streamlit dependency, easy to test).

Data loading, location parsing, distance, screening search, film lookup,
the GLM tool-calling loop and the SYSTEM_PROMPT.
"""
import json
import math
import os
import re
import unicodedata
from zoneinfo import ZoneInfo
from datetime import date, datetime
from pathlib import Path

import requests

BASE = Path(__file__).parent
DATA = BASE / "data"
API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
MODEL = "glm-4-flash"


def _load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return json.load(f)


FILMS = _load("films.json")["films"]
FILMS_RETRIEVED = _load("films.json")["retrieved"]
VENUES = _load("screenings.json")["venues"]
_PLACES = _load("places.json")
PLACES = _PLACES["places"]
POSTCODE_AREAS = _PLACES["postcode_areas"]
LOCAL = _load("venue_listings.json")
UK = ZoneInfo("Europe/London")
FAQ = _load("faq.json")["faq"]


def today():
    """Today's date. Set DEMO_TODAY=2026-12-10 to fix it for demos and tests."""
    d = os.environ.get("DEMO_TODAY")
    return date.fromisoformat(d) if d else datetime.now(UK).date()


# ----------------------------------------------------------------
def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def resolve_location(text):
    """Resolve a city name or UK postcode to coordinates. Returns None if not found."""
    if not text:
        return None
    t = text.strip()
    # 1) Postcode: OX1 2JD / ox1 / SW1A 1AA
    m = re.match(r"^([A-Za-z]{1,2})\d", t)
    if m:
        area = m.group(1).upper()
        city = POSTCODE_AREAS.get(area)
        
        if city:
            p = next((p for p in PLACES if p["name"] == city), None)
            if p:
                return {"name": p["name"], "zh": p["zh"], "lat": p["lat"], "lon": p["lon"],
                        "matched_by": "postcode " + t.upper()}
    # 2) Place name: try longer names first
    low = t.lower()
    for p in sorted(PLACES, key=lambda p: -len(p["name"])):
        if re.search(r"\b" + re.escape(p["name"].lower()) + r"\b", low) or (p.get("zh") and p["zh"] in t):
            return {"name": p["name"], "zh": p["zh"], "lat": p["lat"], "lon": p["lon"],
                    "matched_by": "place name"}
    return None


# ----------------------------------------------------------------
def _normal(text):
    folded = unicodedata.normalize("NFKD", text.casefold().replace("&", " and "))
    return "".join(c for c in folded if c.isalnum())


def find_film(query):
    key = _normal(query or "")
    for film in FILMS:
        names = [film["id"], film["title_en"], *film["aliases"]]
        if key and any(key == _normal(name) for name in names):
            return film
    return None


def get_film_info(film=None, catalogue=False):
    if film:
        item = find_film(film)
        if item is None:
            return {"found": False, "message": "No entry for that title in this guide."}
        return {"found": True, "retrieved": FILMS_RETRIEVED, "film": item}
    items = FILMS if catalogue else [item for item in FILMS if item["featured"]]
    return {"found": True, "retrieved": FILMS_RETRIEVED, "films": items,
            "note": "Programme information only. Check venue listings for local dates and seats."}


def _parse_window(start_date, deadline, earliest_time, latest_time):
    first = max(today(), date.fromisoformat(start_date)) if start_date else today()
    last = date.fromisoformat(deadline) if deadline else date.max
    for value in (earliest_time, latest_time):
        if value and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value):
            raise ValueError("Use 24-hour HH:MM start times.")
    if earliest_time and latest_time and earliest_time > latest_time:
        raise ValueError("The earliest start time must precede the latest.")
    if start_date and deadline and start_date > deadline:
        raise ValueError("The first date must be on or before the last date.")
    return first, last


def _within_time(day, clock, earliest, latest):
    if day == today() and not os.environ.get("DEMO_TODAY"):
        if clock <= datetime.now(UK).strftime("%H:%M"):
            return False
    return (not earliest or clock >= earliest) and (not latest or clock <= latest)


def lookup_venue_listings(film="nutcracker", location="", people=1, start_date="", deadline="",
                          earliest_time="", latest_time=""):
    item = find_film(film or "nutcracker")
    if not item:
        return {"ok": False, "error": "Title not found in this guide."}
    try:
        first, last = _parse_window(start_date, deadline, earliest_time, latest_time)
        count = int(people)
        if count < 1:
            raise ValueError("Enter the number of visitors.")
    except (ValueError, TypeError) as exc:
        return {"ok": False, "error": str(exc)}
    place = location.strip().casefold()
    if place in {"colchester", "科尔切斯特", "firstsite"} or re.match(r"^co\d", place):
        city = "Colchester"
    elif place in {"sidcup", "castle sidcup"}:
        city = "London"
    else:
        city = (resolve_location(location) or {}).get("name")
    rows = [row for row in LOCAL["listings"]
            if row["city"] == city and row["film"] == item["id"]
            and first <= date.fromisoformat(row["date"]) <= last
            and _within_time(date.fromisoformat(row["date"]), row["time"], earliest_time, latest_time)]
    return {"ok": True, "results": rows, "film": item["title_en"], "checked": LOCAL["checked"],
            "finder": item["finder"], "people": count, "is_sample_data": False,
            "note": "Selected venue-published listings for London (Sidcup) and Colchester. "
                    "Prices, availability and adjacent seats must be checked at the venue. "
                    "An empty result means no match in this snapshot."}


def suitability(film, party):
    """Check suitability for the party. party: {"adults": n, "children": [ages]}"""
    notes = []
    m = re.search(r"(\d+)", film.get("age", ""))
    min_age = int(m.group(1)) if m else 0
    for age in party.get("children", []):
        if age < min_age:
            notes.append(f"A {age}-year-old is below the website's suggested age of {min_age}; not recommended.")
    if party.get("children") and film.get("warnings") and film["id"] == "carmen":
        notes.append("This production depicts murder, sexual themes and violence; be cautious with children.")
    return notes


# ----------------------------------------------------------------
def search_screenings(film="", location="", people=1, children=0,
                      deadline="", max_distance_km=None, limit=3, start_date="", earliest_time="", latest_time=""):
    """Find the nearest screenings on or before the deadline. All screenings are sample data."""
    f = find_film(film) if film else None
    if film and not f:
        return {"ok": False, "error": "That film is not in the website's cinema broadcast list.",
                "available": [x["title_en"] for x in FILMS]}

    sample_note = ("Screenings, cinemas and prices are sample data for a university project, "
                   "not real showtimes. Real screenings are at cinemas.rbo.org.uk.")
    if f and not any(s["film"] == f["id"] for v in VENUES for s in v["screenings"]):
        return {"ok": True, "film": f["title_en"], "results": [], "is_sample_data": True,
                "message": "No sample screenings for this title. For local screenings or encores, use the official finder.",
                "finder": f["finder"],
                "sample_note": sample_note}

    loc = resolve_location(location)
    if not loc:
        return {"ok": False, "error": "Could not recognise this location. Use a city name or UK postcode, e.g. Oxford or OX1 2JD.",
                "supported_examples": [v["city"] for v in VENUES]}

    try:
        first, dl = _parse_window(start_date, deadline, earliest_time, latest_time)
        people, children = int(people), int(children)
        if people < 1 or not 0 <= children <= people:
            raise ValueError("Check the party size and number of children.")
        limit = max(1, min(int(limit), 3))
        if max_distance_km is not None:
            max_distance_km = float(max_distance_km)
    except (ValueError, TypeError) as exc:
        return {"ok": False, "error": str(exc)}
    t0 = today()
    adults = people - children

    ranked = []
    for v in VENUES:
        dist = haversine_km(loc["lat"], loc["lon"], v["lat"], v["lon"])
        if max_distance_km is not None and dist > float(max_distance_km):
            continue
        ranked.append((dist, v))
    ranked.sort(key=lambda x: x[0])

    results, passed_deadline = [], 0
    for dist, v in ranked:
        slots = []
        for s in v["screenings"]:
            if f and s["film"] != f["id"]:
                continue
            d = date.fromisoformat(s["date"])
            if d < first or not _within_time(d, s["time"], earliest_time, latest_time):
                continue
            if dl and d > dl:
                passed_deadline += 1
                continue
            slots.append({"film": find_film(s["film"])["title_en"],
                          "date": s["date"],
                          "weekday": d.strftime("%A"),
                          "time": s["time"]})
        if not slots:
            continue
        slots.sort(key=lambda s: (s["date"], s["time"]))
        p = v["prices"]
        total = adults * p["adult"] + children * p["child"]
        results.append({"venue": v["name"], "city": v["city"], "distance_km": round(dist, 1),
                        "screenings": slots,
                        "price_adult_gbp": p["adult"], "price_child_gbp": p["child"],
                        "estimated_total_gbp": total,
                        "party": f"{adults} adult(s) + {children} child(ren)"})
        if len(results) >= int(limit):
            break

    out = {"ok": True, "film": f["title_en"] if f else "all listed films", "location_resolved": loc["name"],
           "location_matched_by": loc["matched_by"], "today": t0.isoformat(),
           "deadline": deadline or None, "is_sample_data": True,
           "results": results, "sample_note": sample_note,
           "distance_note": "Distance is a straight line between city centres, not travel distance."}
    if not results:
        out["message"] = ("No sample screenings before this date within range. Try a later date or a wider area."
                          if passed_deadline else "No sample screenings match.")
    if f:
        out["suitability_notes"] = suitability(f, {"children": []})
    return out


# ----------------------------------------------------------------
WINDOW_FIELDS = {
    "film": {"type": "string", "description": "Exact title or alias. Default The Nutcracker."},
    "location": {"type": "string", "description": "UK city or postcode"},
    "people": {"type": "integer", "minimum": 1, "description": "Total party size, including children"},
    "deadline": {"type": "string", "description": "Latest date inclusive, YYYY-MM-DD"},
    "start_date": {"type": "string", "description": "Earliest date inclusive, YYYY-MM-DD"},
    "earliest_time": {"type": "string", "description": "Earliest start time inclusive, HH:MM UK local time"},
    "latest_time": {"type": "string", "description": "Latest start time inclusive, HH:MM UK local time"},
}


def tool_spec(name, description, fields, required):
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": fields, "required": required}}}


TOOLS = [
    tool_spec("lookup_venue_listings", "Look up actual venue-published dates and approved booking links.",
              WINDOW_FIELDS, ["location", "people", "deadline"]),
    tool_spec("search_screenings", "Search the fictional campaign schedule for an explicitly requested demo.",
              {**WINDOW_FIELDS, "children": {"type": "integer"}, "max_distance_km": {"type": "number"}},
              ["location", "people", "deadline"]),
    tool_spec("get_film_info", "Read production facts. Default is the campaign pick. For specific titles use film. "
              "Use catalogue only for explicit alternatives, comparisons by genre or a list request.",
              {"film": {"type": "string"}, "catalogue": {"type": "boolean"}}, []),
]


def execute_tool(name, args):
    try:
        if not isinstance(args, dict):
            return {"ok": False, "error": "Expected a set of search fields."}
        if name == "lookup_venue_listings":
            return lookup_venue_listings(**{k: v for k, v in args.items() if k in WINDOW_FIELDS})
        if name == "search_screenings":
            return search_screenings(**{k: v for k, v in args.items()
                                        if k in ("film", "location", "people", "children",
                                                 "deadline", "max_distance_km", "limit", "start_date", "earliest_time", "latest_time")})
        if name == "get_film_info":
            return get_film_info(args.get("film"), args.get("catalogue") is True)
    except TypeError as e:
        return {"ok": False, "error": f"Bad arguments: {e}"}
    return {"ok": False, "error": f"Unknown tool: {name}"}


# ----------------------------------------------------------------
def build_system_prompt():
    t = today()
    faq = "\n".join(f"- Q: {x['q']} A: {x['a']}" for x in FAQ)
    return f"""You are the English-speaking RBO Cinema assistant for a university Christmas campaign prototype.
Today is {t.isoformat()} ({t.strftime('%A')}) in the UK. Reply in plain English even to a Chinese question.

For a first ballet or a festive outing, use get_film_info and lead with The Nutcracker when it fits.
Introduce Clara's story in one or two sentences, connecting a specific detail to the visitor's taste.
If a stated constraint conflicts (age, duration, genre or mood), acknowledge it and ask whether they
want alternatives. If they already asked for opera or alternatives, answer that directly.
Other productions in the guide are background knowledge. Answer a named question or comparison
directly without selling The Nutcracker, listing unrelated titles or starting a booking questionnaire.
Use the previous turn's title for follow-ups. Give only requested details, usually in 2–4 sentences.
Fetch all named titles before comparing. Film lookup: {", ".join(f["title_en"] for f in FILMS)}.
Use facts from the records, cite the supplied source for a production, and acknowledge missing facts.
A broadcast date is a programme date, never evidence of a screening in someone's town or of seats.
Age advice for the stage is distinct from a cinema's admission policy. Ask ages only when relevant.

For a screening request ask only for missing party size, city/postcode and date or range. Up to two
questions at once. A weekend is a range; for a specific day set both bounds to that date.
Pass start time preferences to the tool. Ask if the intended date/window is ambiguous.
Use lookup_venue_listings by default. Present a matching local time and venue with its supplied link.
Say when the venue list was checked. No match: say that this guide has no matching listing and give
the title-specific finder. Never imply it is sold out or unavailable everywhere. The cinema confirms
seats, access arrangements and final price. The prototype cannot reserve seats or take payments.
Only call search_screenings for an explicitly requested sample/demo schedule.
Label fictional venues, times and estimated group totals as sample data. Never link a sample slot
to a real checkout. Real links come only from the tools. Never invent links, schedules or availability.
Never assume the group wants a children's story simply because several people are attending.
Use the conversation history for corrections to dates, location, party size, title or preferences.

FAQ:
{faq}
"""


# ---------------------------------------------------------------- GLM 调用
def call_glm(messages, api_key, tools=None, post=requests.post):
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    body = {"model": MODEL, "messages": messages, "temperature": 0.3, "max_tokens": 1024}
    if tools:
        body["tools"] = tools
    try:
        r = post(API_URL, headers=headers, json=body, timeout=60)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]
    except requests.exceptions.RequestException as e:
        return {"role": "assistant", "content": f"(Connection error: {e}) Please try again shortly."}
    except (KeyError, IndexError, ValueError):
        return {"role": "assistant", "content": "(The service returned something unreadable. Please try again shortly.)"}


def run_chat(history, api_key, post=requests.post, max_steps=4):
    """history: [{"role": "user"/"assistant", "content": str}, ...].
    Returns (reply text, tool call trace). The trace is shown in the sidebar."""
    messages = [{"role": "system", "content": build_system_prompt()}] + list(history)
    trace = []
    for _ in range(max_steps):
        msg = call_glm(messages, api_key, tools=TOOLS, post=post)
        calls = msg.get("tool_calls") or []
        if not calls:
            return (msg.get("content") or "").strip() or "(No reply received. Please say that again.)", trace
        messages.append({"role": "assistant", "content": msg.get("content") or "",
                         "tool_calls": calls})
        for c in calls:
            fn = c.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except (TypeError, json.JSONDecodeError):
                args = {}
            result = execute_tool(fn.get("name", ""), args)
            trace.append({"tool": fn.get("name"), "args": args,
                          "n_results": len(result.get("results", [])) if isinstance(result, dict) else None})
            messages.append({"role": "tool", "tool_call_id": c.get("id", ""),
                             "content": json.dumps(result, ensure_ascii=False)})
    # Step limit reached: ask for a final reply without tools
    msg = call_glm(messages, api_key, tools=None, post=post)
    return (msg.get("content") or "").strip() or "(Timed out. Please try rephrasing.)", trace
