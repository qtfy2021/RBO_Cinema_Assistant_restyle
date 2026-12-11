import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ["DEMO_TODAY"] = "2026-12-10"
import service as s

def test_location():
    assert s.resolve_location("oxford")["name"] == "Oxford"
    assert s.resolve_location("OX1 2JD")["name"] == "Oxford"
    assert s.resolve_location("I live in Leeds")["name"] == "Leeds"
    assert s.resolve_location("SW1A 1AA")["name"] == "London"
    assert s.resolve_location("Mars") is None

def test_search_nearest_and_deadline():
    r = s.search_screenings(location="Oxford", people=3, deadline="2026-12-20")
    assert r["ok"] and r["results"][0]["city"] == "Oxford"
    assert all(sc["date"] <= "2026-12-20" for v in r["results"] for sc in v["screenings"])
    assert r["results"][0]["estimated_total_gbp"] == 3 * 16
    assert r["is_sample_data"]

def test_children_price_and_empty():
    r = s.search_screenings(location="Leeds", people=4, children=2, deadline="2026-12-23")
    assert r["results"][0]["estimated_total_gbp"] == 2 * 14 + 2 * (14 - 6)
    r = s.search_screenings(location="Leeds", people=2, deadline="2026-12-11")
    assert r["results"] == [] and "message" in r

def test_past_dates_excluded():
    os.environ["DEMO_TODAY"] = "2026-12-17"
    r = s.search_screenings(location="Oxford", people=2, deadline="2026-12-31")
    assert all(sc["date"] >= "2026-12-17" for v in r["results"] for sc in v["screenings"])
    os.environ["DEMO_TODAY"] = "2026-12-10"

def test_errors_and_carmen():
    assert not s.search_screenings(location="Mars", people=2, deadline="2026-12-20")["ok"]
    assert not s.search_screenings(location="Oxford", people=2, deadline="12/20")["ok"]
    c = s.search_screenings(film="Carmen", location="Oxford", people=2, deadline="2026-12-20")
    assert c["results"] == [] and "encore" in c["message"]

def test_search_all_films():
    r = s.search_screenings(location="Oxford", people=2, deadline="2026-12-20")
    assert r["film"] == "all listed films" and r["results"][0]["screenings"][0]["film"] == "The Nutcracker"

def test_film_info():
    assert s.get_film_info("Carmen")["film"]["id"] == "carmen"
    assert [f["id"] for f in s.get_film_info()["films"]] == ["nutcracker"]
    assert not s.get_film_info("Swan Lake")["found"]
    assert s.suitability(s.find_film("carmen"), {"children": [6]})

def test_tool_loop_mocked():
    class R:
        def __init__(s_, d): s_.d = d
        def raise_for_status(s_): pass
        def json(s_): return s_.d
    calls = []
    def post(url, headers=None, json=None, timeout=None):
        calls.append(json)
        if len(calls) == 1:
            return R({"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [
                {"id": "c1", "type": "function", "function": {"name": "search_screenings",
                 "arguments": '{"location":"Oxford","people":3,"deadline":"2026-12-20"}'}}]}}]})
        tool_msg = [m for m in json["messages"] if m["role"] == "tool"][0]
        assert "Oxford Lantern Cinema" in tool_msg["content"]
        return R({"choices": [{"message": {"role": "assistant", "content": "最近的是 Oxford Lantern Cinema。"}}]})
    reply, trace = s.run_chat([{"role": "user", "content": "3 people, before 20 Dec, Oxford"}], "k", post=post)
    assert "Oxford" in reply and trace[0]["tool"] == "search_screenings" and trace[0]["n_results"] >= 1
    assert calls[0]["messages"][0]["role"] == "system" and calls[0]["tools"]

def test_api_error_graceful():
    import requests
    def post(*a, **k): raise requests.exceptions.ConnectionError("boom")
    reply, _ = s.run_chat([{"role": "user", "content": "hi"}], "k", post=post)
    assert "Connection error" in reply

def test_bad_tool_args():
    assert not s.execute_tool("nope", {})["ok"]
    assert not s.execute_tool("search_screenings", {"location": "Oxford", "people": "x", "deadline": "2026-12-20"})["ok"]

def test_catalogue_and_aliases():
    films = s.get_film_info(catalogue=True)["films"]
    assert len(films) == len({film["id"] for film in films}) == 9
    for film in films:
        assert s.find_film(film["aliases"][0]) == film
        assert film["finder"].startswith("https://cinemas.rbo.org.uk/?title=")
    assert s.find_film("gotterdammerung")["title_en"] == "Götterdämmerung"
    assert s.find_film("cosi fan tutte")["type"] == "Opera"
    assert not s.find_film("the")

def test_real_listings_and_fallbacks():
    def lookup(**overrides):
        args = dict(film="胡桃夹子", location="Colchester", people=2, start_date="2026-12-20",
                    deadline="2026-12-20", earliest_time="12:00", latest_time="17:59")
        return s.lookup_venue_listings(**{**args, **overrides})
    result = lookup()
    assert [row["time"] for row in result["results"]] == ["13:45"]
    assert result["results"][0]["booking_url"].endswith("Event=851602")
    assert lookup(location="London")["results"][0]["link_kind"] == "venue programme"
    assert not lookup(location="Oxford")["results"]
    assert not lookup(earliest_time="18:00", latest_time="")["results"]
    assert lookup(film="Manon")["finder"].endswith("title=manon")
    assert not lookup(film="Manon")["results"]
    assert not lookup(start_date="2026-12-30")["ok"]
    assert not lookup(people=0)["ok"]

def test_sample_exact_day_and_no_attached_checkout():
    r = s.search_screenings(location="Oxford", people=2, start_date="2026-12-16",
                            deadline="2026-12-16", earliest_time="18:00")
    assert r["is_sample_data"] and r["results"][0]["screenings"][0]["time"] == "19:00"
    assert "booking_url" not in str(r)
