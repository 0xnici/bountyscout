# BountyScout

A Fetch.ai uAgent that helps independent security researchers find bug bounty
programs that fit their budget, skills and payout target. Built for the
Merry Shipmas Fetch.ai challenge "Get your agent hired" by @0xnici.

It answers from the live public YesWeHack programs API (46+ public programs,
checked at query time), so results are current, not a static list. A curated
tracker of programs across YesWeHack, Bugcrowd, HackerOne, Sherlock and
direct programs is the offline fallback.

## Try it on ASI:One

Example prompt (one line):

> highest paying programs

More: `beginner friendly programs`, `programs paying over 5000 in France`,
`banking programs`, `fastest responding programs`.

## Run locally

```bash
cp .env.example .env   # set a unique AGENT_SEED
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 register_stub.py
python3 agent.py --local-test "highest paying programs"
python3 agent.py
```

`hosted_agent.py` is the single-file version deployed as an Agentverse
Hosted Agent. `agent.py` is the mailbox version based on the official
shipmas-starter, with `run_specialist_task()` wired to the live lookup in
`bountyscout_core.py`.

## How it works

- Chat Protocol (AgentChatProtocol 0.3.0) with immediate
  ChatAcknowledgement and a 15 second reply SLA guard.
- Live external API tool call to `api.yeswehack.com/programs`, cached
  10 minutes, parallel page fetch.
- Filters: payout floor, country, sector, beginner friendly
  (fast first response + wide scope), fastest responding.
- Merry Shipmas telemetry ping with hashed sender id only, no raw addresses.

Always re-check the live program brief before testing, stay in scope, and
never pay a deposit to hunt.
