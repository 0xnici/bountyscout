"""BountyScout hosted agent for Agentverse / ASI:One.

Live bug bounty program lookup for independent security researchers.
Ask: "highest paying programs", "beginner friendly programs",
"programs paying over 5000 in France".
"""

import hashlib
import json
import re
import time
import urllib.request
import hmac
import os
import threading
from datetime import datetime, timezone
from uuid import uuid4

CURATED_PROGRAMS = [
  {
    "cost": "free",
    "kyc": "payout",
    "name": "Infomaniak",
    "note": "Low EUR 100 to Critical EUR 7,000. Dummy test accounts allowed on the program.",
    "payout_max_usd": 7560,
    "payout_min_usd": 108,
    "platform": "YesWeHack",
    "scope": "Cloud, mail, hosting and Swiss cloud services",
    "type": "web2",
    "url": "https://yeswehack.com/programs/infomaniak"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "Superbank",
    "note": "Low $150 to Critical $2,000.",
    "payout_max_usd": 2000,
    "payout_min_usd": 150,
    "platform": "YesWeHack",
    "scope": "Indonesian digital bank web and mobile",
    "type": "web2",
    "url": "https://yeswehack.com"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "Betterteam",
    "note": "Authorization and XSS classes historically paid.",
    "payout_max_usd": 5000,
    "payout_min_usd": 100,
    "platform": "Direct",
    "scope": "Hiring SaaS, job pages and staff tools",
    "type": "web2",
    "url": "https://www.betterteam.com"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "Fastmail",
    "note": "Test with your own accounts only.",
    "payout_max_usd": 10000,
    "payout_min_usd": 100,
    "platform": "Direct",
    "scope": "Email service, webmail and APIs",
    "type": "web2",
    "url": "https://www.fastmail.com/security/"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "Bullpen",
    "note": "Never test with funded wallets.",
    "payout_max_usd": 10000,
    "payout_min_usd": 100,
    "platform": "Direct",
    "scope": "Trading app, wallet linking and authorization",
    "type": "web3",
    "url": "https://bullpen.fi"
  },
  {
    "cost": "free",
    "kyc": "none",
    "name": "Privi",
    "note": "Flat $100 per major finding.",
    "payout_max_usd": 100,
    "payout_min_usd": 100,
    "platform": "GitHub Security Advisories",
    "scope": "Web3 social and token tooling",
    "type": "web3",
    "url": "https://github.com"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "Exponent",
    "note": "Smart contract and authorization focus.",
    "payout_max_usd": 50000,
    "payout_min_usd": 500,
    "platform": "Direct",
    "scope": "Solana yield trading protocol",
    "type": "web3",
    "url": "https://www.exponent.finance"
  },
  {
    "cost": "free",
    "kyc": "high-critical-payout",
    "name": "Osero",
    "note": "Critical $7,500 to $15,000. API key required before live API testing, max 10 req/min.",
    "payout_max_usd": 15000,
    "payout_min_usd": 100,
    "platform": "Sherlock",
    "scope": "Swap SDK and API, 5 endpoints",
    "type": "web3",
    "url": "https://audits.sherlock.xyz"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "PlanetHoster",
    "note": "P1 pays $2,000 to $3,000. Test credentials requested from the program.",
    "payout_max_usd": 3000,
    "payout_min_usd": 100,
    "platform": "Bugcrowd",
    "scope": "Hosting control panel and client area",
    "type": "web2",
    "url": "https://bugcrowd.com"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "Mattermost",
    "note": "Check the program is accepting submissions before hunting.",
    "payout_max_usd": 5000,
    "payout_min_usd": 150,
    "platform": "HackerOne",
    "scope": "Open source team chat, Calls plugin",
    "type": "web2",
    "url": "https://hackerone.com/mattermost"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "huntr Lockdown",
    "note": "Automated tools are banned by the event rules. Manual research only.",
    "payout_max_usd": 15000,
    "payout_min_usd": 100,
    "platform": "huntr",
    "scope": "Open source repositories, human-only event",
    "type": "web2",
    "url": "https://huntr.com"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "Meta",
    "note": "Use your own accounts unless the program issues test accounts.",
    "payout_max_usd": 100000,
    "payout_min_usd": 500,
    "platform": "Meta Bug Bounty",
    "scope": "Facebook, Instagram, WhatsApp, Muse and Meta AI surfaces in scope",
    "type": "web2",
    "url": "https://www.facebook.com/whitehat"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "OpenAI",
    "note": "Model behavior issues are usually out of scope, security impact required.",
    "payout_max_usd": 20000,
    "payout_min_usd": 200,
    "platform": "Bugcrowd",
    "scope": "ChatGPT and OpenAI API surfaces in scope",
    "type": "ai",
    "url": "https://bugcrowd.com/openai"
  },
  {
    "cost": "free",
    "kyc": "payout",
    "name": "Maxy",
    "note": "Critical up to $100,000 USDC, hardest fit, contracts deeply audited.",
    "payout_max_usd": 100000,
    "payout_min_usd": 1000,
    "platform": "Direct",
    "scope": "Deeply audited smart contracts",
    "type": "web3",
    "url": ""
  }
]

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
    programs = CURATED_PROGRAMS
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


# --- Merry Shipmas telemetry (hashed sender only, no raw addresses) ---
def track_shipmas_user(sender: str) -> None:
    project_id = os.environ.get("MS_PROJECT_ID", "").strip()
    ingest_key = os.environ.get("MS_INGEST_KEY", "").strip()
    if not project_id or not ingest_key or not sender:
        return
    hashed = "u_" + hmac.new(
        ingest_key.encode(), sender.encode(), hashlib.sha256
    ).hexdigest()[:24]
    payload = json.dumps(
        {"project_id": project_id, "channel": "fetch", "hashed_person_id": hashed}
    ).encode()

    def _send():
        try:
            request = urllib.request.Request(
                os.environ.get(
                    "MS_USERS_ENDPOINT",
                    "https://app.merryshipmas.com/api/v1/public/users",
                ),
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "X-MS-Ingest-Key": ingest_key,
                },
                method="POST",
            )
            urllib.request.urlopen(request, timeout=3).read()
        except Exception:
            pass

    threading.Thread(target=_send, daemon=True).start()


# --- Chat Protocol handler ---
from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    EndSessionContent,
    StartSessionContent,
    TextContent,
    chat_protocol_spec,
)

agent = Agent()
protocol = Protocol(spec=chat_protocol_spec)


@protocol.on_message(ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(
        sender,
        ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc),
            acknowledged_msg_id=msg.msg_id,
        ),
    )
    text = "".join(
        item.text
        for item in msg.content
        if isinstance(item, TextContent) and item.text
    ).strip()
    if not text:
        return
    track_shipmas_user(sender)
    import asyncio

    result = await asyncio.wait_for(
        asyncio.to_thread(answer, text), timeout=15
    )
    reply = (
        "### BountyScout Result\n\n"
        + result["text"]
        + "\n\n**Next actions:**\n"
        + "1. Ask for highest paying, beginner friendly, or a country or sector.\n"
        + "2. Example: programs paying over 5000 in France.\n\n"
        + f"`status: completed | model: {result['model']} | latency: {result['latency_ms']} ms`"
    )
    await ctx.send(
        sender,
        ChatMessage(
            timestamp=datetime.now(timezone.utc),
            msg_id=uuid4(),
            content=[TextContent(type="text", text=reply)],
        ),
    )


@protocol.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    ctx.logger.debug(f"Ack from {sender}")


agent.include(protocol, publish_manifest=True)

if __name__ == "__main__":
    agent.run()
