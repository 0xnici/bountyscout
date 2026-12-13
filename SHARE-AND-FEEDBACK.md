# BountyScout share and feedback pack

Status checked 2026-12-13 08:08 WIB: hosted agent live on Agentverse,
final handle @bountyscout, display name BountyScout, ASI:One link
https://asi1.ai/ai/bountyscout verified by the app ("Your link works").
Draft and Fetch.ai proof are saved, proof awaiting review, telemetry key
installed, retest passed in 873 ms. Feedback given 2/2, received 1/2,
linked change still 0/1 in the detailed records. Final submission opens
17 Dec 2026 and closes 20 Dec 2026 14:59 WIB.

## X post, ready to paste from the phone

Built BountyScout for Merry Shipmas: a Fetch.ai agent that helps independent
security researchers find bug bounty programs that fit their budget and
payout target. It checks 46+ live YesWeHack programs at query time, no static
list. Try "highest paying programs" or "beginner friendly programs":
https://asi1.ai/ai/bountyscout
Feedback welcome, especially from hunters. What filter would you want next?

## Telegram post, ready to paste

BountyScout sudah live. Agent Fetch.ai buat bantu hunter independen nyari
program bug bounty yang cocok sama budget dan target payout, datanya live
dari API publik YesWeHack, bukan daftar statis. Coba prompt "highest paying
programs" atau "beginner friendly programs" di
https://asi1.ai/ai/bountyscout
Kalau ada masukan filter apa yang kurang, kirim aja, lagi gue kumpulin buat v2.

## Feedback given, done 2/2

- AdventParliament: tried directly, specific feedback sent 13 Dec 2026.
- Prompting agent: tried directly, specific feedback sent 13 Dec 2026.

## Feedback received, 1/2

- Peer 1: @kasrarategh, 13 Dec 2026. Chose "Got stuck", wrote that nothing
  was confusing, and called the experience intuitive.
- Peer 2: still needed. Tester task is saved in the app queue and the
  review link has been copied.

## Linked change, prepared locally, not yet published

- Change: greetings such as "hi" now return exact starter prompts and a
  combined-filter example instead of falling through to a generic result.
  Successful answers now end with a "Try next" line, and a no-match answer
  tells the user to remove one filter and gives exact prompts to retry.
- Driven by: @kasrarategh reporting getting stuck while also finding the
  agent intuitive, which points at first-prompt and next-step guidance.
- Files changed: bountyscout_core.py and hosted_agent.py, same logic both.
- Verified locally: py_compile passes; mocked checks for "hi", a banking
  match, and a no-match country filter return the new guidance. The old
  smoke suite has 3 stale failures unrelated to this change (it expects an
  LLM specialist reply, but the live YesWeHack path now answers directly).
- Still needed to count as shipped: publish hosted_agent.py to Agentverse,
  retest on ASI:One, then log the change in the Merry Shipmas app.

## Draft: What Feedback taught you

The first tester said they got stuck, yet also said nothing was confusing
and the experience felt intuitive. That taught me the lookup itself was
clear, but the first step and the next step were not obvious enough. I
added exact starter prompts for greetings, a combined-filter example, a
"Try next" line after successful results, and clearer recovery guidance
when a filter returns no programs.
