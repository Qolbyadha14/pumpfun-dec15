# Strategy notes — pumpfun-dec15

## Guardrails (kit competition.yaml, verified 2026-12-15)

- 10 SOL paper capital, max 5 open positions, buy cap 1% of real quote
  reserves per reply, latency 2 slots, max 16 orders per batch.
- Fees: 95 + 30 bps curve fees, 105,000 lamport tx fee per order,
  200 bps of orders fail (tx fee still paid).
- Minimum bar: round trip of at least 0.01 SOL on at least 20 coins and
  max drawdown at most 50%. Only net PnL above 0 SOL qualifies for a place.
- Final window: a fresh 6 hours collected after entries close, so the bot
  is tuned for 6h windows, not for the long dev window.

## Design

- Tier A (early crowd): age at most 40 slots, at least 6 distinct buyers,
  zero sells, real reserves 1.5–25 SOL, price at most 1.3x launch, creator
  buy at most 1.5 SOL and never sold, top buyer at most 45% of buy flow.
  Stake min(95% of size cap, 0.04 SOL).
- Tier E (established flow): real reserves 15–75 SOL, at least 30 lifetime
  buyers, age at least 80 slots, and in the last 200 slots at least 3 SOL
  of buy flow from at least 8 buyers with sell flow at most 35% of buy
  flow. Stake min(97% of cap, 0.30 SOL); exits stop −5%, take profit +12%,
  6% trail after +10%, 25-slot stale, 180-slot time stop.
- Fillers B/C/F: minimum stake (0.011–0.012 SOL), only while distinct
  traded coins fall behind a pace of 34 coins per 54,000 slots, so the
  20-coin guardrail is met with buffer inside a 6h window.
- A/B/C/F exits: stop −6%, take profit +30%, 8% trail after +20%,
  creator-sell exit, 40-slot stale, 250-slot time stop.
- No pyramid adds: locally, adds on winners hurt most 6h slices (buying
  more of an illiquid curve at a higher price, then round-tripping it).
  A rejected buy frees the coin; a filled coin is never rebought.

## Local evidence (approximate harness, float math, no failed-tx draw)

Shipped main.py driven over the kit dev dataset in seven consecutive
54,000-slot (6h) windows, latency/fees/cap/self-impact modelled:

- Net PnL per window (SOL): +0.0172, +0.0620, −0.0684, +0.0093, −0.0365,
  +0.0974, −0.0140. Median +0.0093, 4 of 7 positive, worst −0.0684.
- Coins per window: 32–34 round trips — guardrail met with buffer.
- Synthetic hello/batch/orders stream run twice: byte-identical replies,
  crowd-confirmation buy at 95% of cap, hold, creator-sell exit.

Concentration warning: the established-flow sleeve drives both tails
(one window's +0.10 SOL and another's −0.25 SOL single-coin loss before
the stop was tightened to −5%). A single 6h final can finish below zero.

## Iteration 2 ideas

- Official grade-local + stress where Docker exists; compare dev score.
- Sell-flow spike exit for tier E; entry only on pullback within flow.
- Poll dev rank after submit; resubmit up to 5/day before the deadline.
