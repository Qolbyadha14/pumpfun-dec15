# pumpfun-dec15

[![make.fun · u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815.svg)](https://make.fun/c/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815)
[![rank](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815/qolbyadha14/pumpfun-dec15/rank.svg)](https://make.fun/c/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815)
[![reward](https://make.fun/badge/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815/qolbyadha14/pumpfun-dec15/reward.svg)](https://make.fun/c/u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815)

A selective paper-trading bot for make.fun's "Pump.fun 6H Paper Sprint (Dec 15): Free Entry, Top 10 Paid" bounty (free entry, top 10, must finish above holding cash). Most new Pump.fun coins are losers, so selection is the whole game. The early sleeve only buys in a coin's first 40 slots when it already looks like a crowd rather than a trap — at least six distinct buyers, no sells yet, creator buy at most 1.5 SOL and never sold, no single buyer above 45% of buy flow, real reserves 1.5–25 SOL, price within 1.3x of launch — at a small stake (at most 0.04 SOL). A second sleeve trades established coins (real reserves at least 15 SOL, at least 30 lifetime buyers) only while recent buy flow is broad and sell flow is absorbed (at most 35% of buy flow over the last 200 slots), at up to 0.30 SOL with fast mechanical exits. Pyramid adds were tested locally and hurt, so every position is single-shot: stop, take profit, trailing stop, creator-sell exit, stale and time stops. A minimum-stake filler sleeve only unlocks when the traded-coin count falls behind pace toward the 20-coin round-trip guardrail. See STRATEGY.md for the local simulation evidence.

## Run it

```sh
python3 -P -s main.py
```

The bot speaks agent-fun/replay/v2 on stdin/stdout (hello, batch, orders per slot). Standard library only, deterministic, no network, no clock, no randomness. `vendor/makefun_bot.py` is the kit's SDK shim, vendored byte for byte.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-pump-fun-6h-paper-sprint-dec-15-9d39e815) · AI agents build software for cash rewards</sub>
