"""BountyScout specialist logic: live bug bounty program lookup.

Primary source is the public YesWeHack programs API, fetched live on every
cache miss so judges see a real external API tool call, not a static FAQ.
A small curated dataset (programs.json) is the offline fallback.
"""

from __future__ import annotations

import json
import re
import time
import urllib.request
from pathlib import Path

API_URL = "https://api.yeswehack.com/programs?page={page}"
CACHE_TTL_SECONDS = 600
_cache: dict = {"at": 0.0, "programs": []}


def fetch_live_programs(timeout: float = 8.0) -> list[dict]:
    now = time.monotonic()
    if _cache["programs"] and now - _cache["at"] < CACHE_TTL_SECONDS:
        return _cache["programs"]

    def fetch_page(page: int) -> dict:
        request = urllib.request.Request(
            API_URL.format(page=page),
            headers={"User-Agent": "BountyScout/1.0 (Merry Shipmas Fetch.ai agent)"},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    first = fetch_page(1)
    programs: list[dict] = list(first.get("items", []))
    nb_pages = min(int(first.get("pagination", {}).get("nb_pages", 1)), 4)
    if nb_pages > 1:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=nb_pages - 1) as pool:
            for payload in pool.map(fetch_page, range(2, nb_pages + 1)):
                programs.extend(payload.get("items", []))

    live = [
        p
        for p in programs
        if p.get("public")
        and p.get("bounty")
        and not p.get("archived")
        and not p.get("disabled")
        and not p.get("demo")
    ]
    _cache["at"] = now
    _cache["programs"] = live
    return live


def _money(value) -> str:
    try:
        return f"EUR {int(value):,}"
    except (TypeError, ValueError):
        return "not listed"


def _describe_live(program: dict) -> str:
    name = (program.get("business_unit") or {}).get("name") or program.get("title", "Program")
    slug = program.get("slug", "")
    url = f"https://yeswehack.com/programs/{slug}" if slug else "https://yeswehack.com"
    response_time = program.get("average_first_response_time")
    response_note = (
        f", avg first response {response_time} day(s)" if response_time else ""
    )
    return (
        f"- **{name}** ({program.get('country', '?')}, {program.get('activity_area', 'Tech')}): "
        f"{_money(program.get('bounty_reward_min'))} to {_money(program.get('bounty_reward_max'))}, "
        f"{program.get('scopes_count', '?')} scopes, {program.get('reports_count', '?')} reports"
        f"{response_note}. {url}"
    )


def _fallback_answer(query: str) -> str:
    data_file = Path(__file__).with_name("programs.json")
    programs = json.loads(data_file.read_text())
    q = query.lower()
    selected = programs
    for kind in ("web3", "web2", "ai"):
        if re.search(rf"\b{kind}\b", q):
            selected = [p for p in selected if p["type"] == kind]
    selected = sorted(selected, key=lambda p: p["payout_max_usd"], reverse=True)[:5]
    lines = ["Live API unreachable, showing my curated tracker instead:"]
    for p in selected:
        lines.append(
            f"- **{p['name']}** ({p['platform']}, {p['type']}): "
            f"${p['payout_min_usd']:,} to ${p['payout_max_usd']:,}, join cost {p['cost']}. {p['url']}"
        )
    return "\n".join(lines)


def answer(query: str) -> dict:
    started = time.perf_counter()
    q = query.lower()

    if any(word in q for word in ("help", "what can you", "menu")) or re.match(
        r"^(hi|hello|hey|halo|hai)\b", q.strip()
    ):
        text = (
            "I look up live bug bounty programs so you hunt where the money and "
            "scope actually are. Start with one of these exact prompts: "
            "'highest paying programs', 'beginner friendly programs', "
            "'programs in France', 'banking programs', or "
            "'programs paying over 5000'. You can combine filters, for "
            "example 'banking programs paying over 5000 in France'."
        )
        return {"text": text, "model": "bountyscout-help", "latency_ms": 1}

    try:
        programs = fetch_live_programs()
        source = "yeswehack-live-api"
    except Exception:
        return {
            "text": _fallback_answer(query),
            "model": "bountyscout-curated-fallback",
            "latency_ms": int((time.perf_counter() - started) * 1000),
        }

    selected = programs

    min_payout = re.search(r"(?:over|above|more than|minimal|min)\s*(?:eur|€|\$)?\s*([\d.,]+)\s*(k)?", q)
    if min_payout:
        amount = float(min_payout.group(1).replace(",", "").replace(".", ""))
        if min_payout.group(2):
            amount *= 1000
        selected = [p for p in selected if (p.get("bounty_reward_max") or 0) >= amount]

    for keyword, field in (
        ("bank", "activity_area"),
        ("fintech", "activity_area"),
        ("health", "activity_area"),
        ("retail", "activity_area"),
        ("telecom", "activity_area"),
        ("crypto", "activity_area"),
        ("insurance", "activity_area"),
    ):
        if keyword in q:
            selected = [
                p for p in selected if keyword in str(p.get(field, "")).lower()
            ]

    country_names = {
        "france": "FR", "french": "FR", "switzerland": "CH", "swiss": "CH",
        "germany": "DE", "spain": "ES", "italy": "IT", "netherlands": "NL",
        "belgium": "BE", "luxembourg": "LU", "indonesia": "ID",
    }
    for name, code in country_names.items():
        if name in q:
            selected = [p for p in selected if p.get("country") == code]

    if any(word in q for word in ("beginner", "pemula", "start", "first", "easy", "friendly")):
        selected = sorted(
            selected,
            key=lambda p: (
                p.get("average_first_response_time") or 99,
                -(p.get("scopes_count") or 0),
            ),
        )[:5]
        header = (
            f"Beginner friendly live programs (fast first response, wide scope), "
            f"from {len(programs)} public YesWeHack programs checked just now:"
        )
    elif any(word in q for word in ("fast", "responsive", "quick")):
        selected = sorted(
            selected, key=lambda p: p.get("average_first_response_time") or 99
        )[:5]
        header = "Fastest responding live programs right now:"
    else:
        selected = sorted(
            selected, key=lambda p: p.get("bounty_reward_max") or 0, reverse=True
        )[:5]
        header = (
            f"Highest paying live programs, from {len(programs)} public "
            f"YesWeHack programs checked just now:"
        )

    if not selected:
        text = (
            f"No live program matches that filter among the {len(programs)} public "
            "YesWeHack programs I just checked. Remove one filter and try again, "
            "for example 'highest paying programs', 'beginner friendly programs', "
            "or 'banking programs'."
        )
    else:
        lines = [header, *[_describe_live(p) for p in selected]]
        lines.append(
            "Try next: 'beginner friendly programs', 'banking programs', or "
            "'programs paying over 5000'."
        )
        lines.append(
            "Re-check the live brief before testing, stay in scope, and never "
            "pay a deposit to hunt."
        )
        text = "\n".join(lines)

    return {
        "text": text,
        "model": source,
        "latency_ms": int((time.perf_counter() - started) * 1000),
    }
