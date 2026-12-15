"""Pump.fun 6H paper sprint bot (Dec 15) — deterministic, no network/clock/random.

Three sleeves, selection first:
  A  early crowd-confirmation: fresh coin, >=6 distinct buyers, zero sells,
     creator skin-in-game capped and never sold, no single buyer dominating,
     price still near launch. Small stake.
  E  established flow: real reserves >=15 SOL, >=30 lifetime buyers and, in
     the last 200 slots, >=3 SOL of buy flow from >=8 buyers with sell flow
     at most 35% of buy flow. Cap-sized stake, fast mechanical exits.
  B/C/F pace fillers: only while distinct traded coins fall behind the pace
     needed for the 20-coin guardrail inside a 6h window; minimum stake.

Pyramid adds were tested locally and hurt in most 6h slices, so positions
are single-shot with stop / take-profit / trailing / creator-sell / stale /
time-stop exits. A coin is never rebought after a filled buy; a rejected
buy frees the coin for reconsideration.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bot

SOL = 1_000_000_000
MIN_STAKE = 11_000_000          # 0.011 SOL: above the 0.01 round-trip bar
A_STAKE = 40_000_000            # 0.04 SOL
E_STAKE = 300_000_000           # 0.30 SOL, usually cap-bound
PACE_COINS = 34                 # target pace over a 54,000-slot (6h) window
PACE_SLOTS = 54_000

# tier -> (stop, take_profit, trail_arm, trail, stale_slots, max_hold_slots)
EXITS = {
    "A": (-0.06, 0.30, 0.20, 0.08, 40, 250),
    "B": (-0.06, 0.30, 0.20, 0.08, 40, 250),
    "C": (-0.06, 0.30, 0.20, 0.08, 40, 250),
    "F": (-0.06, 0.30, 0.20, 0.08, 40, 250),
    "E": (-0.05, 0.12, 0.10, 0.06, 25, 180),
}
TIER_ORDER = {"A": 0, "B": 1, "C": 2, "E": 3, "F": 4}


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _is_buy(event):
    value = event.get("is_buy")
    return value is True or value == "True" or value == "true" or value == 1


class Coin:
    __slots__ = ("created", "creator", "buyers", "flow", "buy_sol", "sells",
                 "creator_buy", "creator_sold", "launch_price", "last_trade",
                 "complete", "recent")

    def __init__(self, slot, creator, launch_price):
        self.created = slot
        self.creator = creator
        self.buyers = set()
        self.flow = {}
        self.buy_sol = 0
        self.sells = 0
        self.creator_buy = 0
        self.creator_sold = False
        self.launch_price = launch_price
        self.last_trade = slot
        self.complete = False
        self.recent = []        # (slot, lamports, is_buy, user), last 200 slots


class Bot:
    def __init__(self):
        self.coins = {}
        self.meta = {}          # mint -> [tier, entry_slot, peak_price]
        self.traded = set()     # mints with a filled (or in-flight) buy
        self.first_slot = None

    # -- bookkeeping ----------------------------------------------------
    def _ingest(self, batch):
        slot = _int(batch.get("slot"))
        if self.first_slot is None:
            self.first_slot = slot
        touched = []
        for fill in batch.get("fills", []):
            if fill.get("side") == "buy" and fill.get("status") != "filled":
                mint = fill.get("mint")
                if mint not in self._positions:
                    self.traded.discard(mint)
                    self.meta.pop(mint, None)
        for event in batch.get("events", []):
            kind = event.get("event")
            mint = event.get("mint")
            if not mint:
                continue
            if kind == "CreateEvent":
                vt = _int(event.get("virtual_token_reserves"))
                vq = _int(event.get("virtual_quote_reserves"))
                launch = vq / vt if vt else None
                self.coins[mint] = Coin(slot, event.get("creator"), launch)
            elif kind == "TradeEvent":
                coin = self.coins.get(mint)
                if coin is None:
                    coin = Coin(None, event.get("creator"), None)
                    self.coins[mint] = coin
                coin.last_trade = slot
                amount = _int(event.get("quote_amount") or event.get("sol_amount"))
                user = event.get("user")
                buy = _is_buy(event)
                coin.recent.append((slot, amount, buy, user))
                coin.recent = [r for r in coin.recent if slot - r[0] <= 200]
                if buy:
                    coin.buyers.add(user)
                    coin.flow[user] = coin.flow.get(user, 0) + amount
                    coin.buy_sol += amount
                    if user == coin.creator:
                        coin.creator_buy += amount
                else:
                    coin.sells += 1
                    if user == coin.creator:
                        coin.creator_sold = True
                touched.append(mint)
            elif kind == "CompleteEvent":
                coin = self.coins.get(mint)
                if coin is not None:
                    coin.complete = True
        return slot, touched

    def _prune(self, slot):
        if len(self.coins) <= 4000:
            return
        for mint in list(self.coins):
            coin = self.coins[mint]
            if (mint not in self.meta and mint not in self.traded
                    and coin.created is not None and slot - coin.created > 12_000):
                del self.coins[mint]

    # -- strategy -------------------------------------------------------
    def on_batch(self, state, batch):
        self._positions = set(state.positions)
        slot, touched = self._ingest(batch)
        self._prune(slot)
        orders = []
        pending = {}
        for order in state.pending.values():
            pending.setdefault(order.order["mint"], set()).add(order.order["side"])

        # Exits on held positions.
        for mint, holding in list(state.positions.items()):
            curve = state.curves.get(mint)
            coin = self.coins.get(mint)
            if curve is None or holding.token_amount <= 0:
                continue
            if "sell" in pending.get(mint, ()):
                continue
            price = curve.virtual_quote_reserves / max(curve.virtual_token_reserves, 1)
            avg = holding.cost_lamports / holding.token_amount
            meta = self.meta.setdefault(mint, ["A", slot, price])
            meta[2] = max(meta[2], price)
            gain = price / avg - 1.0 if avg else 0.0
            stop, take, arm, trail, stale, max_hold = EXITS[meta[0]]
            last_trade = coin.last_trade if coin else slot
            if (coin is not None and coin.creator_sold) or gain <= stop \
                    or gain >= take \
                    or (meta[2] / avg - 1.0 >= arm and price <= meta[2] * (1.0 - trail)) \
                    or slot - last_trade >= stale \
                    or slot - meta[1] >= max_hold:
                orders.append({"side": "sell", "mint": mint,
                               "token_amount": holding.token_amount,
                               "max_slippage_bps": 10_000})

        # Entries.
        held = set(state.positions) | {m for m, s in pending.items() if "buy" in s}
        max_positions = state.hello.get("caps", {}).get("max_open_positions", 5)
        elapsed = slot - (self.first_slot if self.first_slot is not None else slot)
        pace_need = PACE_COINS * elapsed / PACE_SLOTS - len(self.traded)
        scan = self.coins.keys() if pace_need > 3 else set(touched)
        candidates = []
        for mint in scan:
            if mint in held or mint in self.traded:
                continue
            coin = self.coins.get(mint)
            curve = state.curves.get(mint)
            if coin is None or curve is None or coin.complete or coin.creator_sold:
                continue
            if coin.created is None:
                continue
            age = slot - coin.created
            real = curve.real_quote_reserves / SOL
            if not 1.05 <= real <= 75.0:
                continue
            buyers = len(coin.buyers)
            tier = None
            if real <= 25.0:
                price = curve.virtual_quote_reserves / max(curve.virtual_token_reserves, 1)
                if coin.launch_price and price > 1.3 * coin.launch_price:
                    pass
                elif coin.creator_buy > 1.5 * SOL:
                    pass
                elif coin.buy_sol and max(coin.flow.values()) > 0.45 * coin.buy_sol:
                    pass
                elif age <= 40 and buyers >= 6 and coin.sells == 0 and real >= 1.5:
                    tier = "A"
                elif pace_need > 1 and age <= 120 and buyers >= 5 \
                        and coin.sells <= 1 and real >= 1.2:
                    tier = "B"
                elif pace_need > 6 and age <= 400 and buyers >= 3 \
                        and coin.sells <= 2 and real >= 1.1:
                    tier = "C"
            if tier is None and 15.0 <= real <= 75.0 and buyers >= 30 and age >= 80:
                recent_buy = sum(a for _, a, b, _ in coin.recent if b)
                recent_sell = sum(a for _, a, b, _ in coin.recent if not b)
                recent_buyers = len({u for _, _, b, u in coin.recent if b})
                if recent_buy >= 3 * SOL and recent_sell <= 0.35 * recent_buy \
                        and recent_buyers >= 8:
                    tier = "E"
            if tier is None and pace_need > 1 and age <= 10_000 and buyers >= 1 \
                    and coin.sells <= 10:
                tier = "F"
            if tier is not None:
                candidates.append((TIER_ORDER[tier], -buyers, mint, tier))
        candidates.sort()
        free_cash = state.free_cash_lamports()
        for _, _, mint, tier in candidates:
            if len(held) >= max_positions or len(orders) >= 16:
                break
            cap = state.max_buy_lamports(mint)
            if tier == "A":
                amount = min(cap * 95 // 100, A_STAKE)
            elif tier == "E":
                amount = min(cap * 97 // 100, E_STAKE)
            elif tier == "B":
                amount = min(cap * 97 // 100, 12_000_000)
            else:
                amount = min(cap * 97 // 100, MIN_STAKE)
            if amount < MIN_STAKE or amount > free_cash:
                continue
            orders.append({"side": "buy", "mint": mint, "quote_lamports": amount,
                           "max_slippage_bps": 2_000})
            held.add(mint)
            self.traded.add(mint)
            curve = state.curves[mint]
            price = curve.virtual_quote_reserves / max(curve.virtual_token_reserves, 1)
            self.meta[mint] = [tier, slot, price]
            free_cash -= amount + state.tx_fee_lamports()
        return orders


_bot = Bot()


def on_batch(state, batch):
    return _bot.on_batch(state, batch)


if __name__ == "__main__":
    makefun_bot.run(on_batch)
