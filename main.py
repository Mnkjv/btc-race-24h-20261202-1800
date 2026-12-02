"""cbBTC dip-and-bounce trader for make.fun btc-race-24h-20261202-1800.

Paper USDC only, starting at $1,000, long-only, one position at a time.
The dev window this kit ships is a choppy, slowly falling day, not a
trending one: buy-and-hold ends about 1.56% down, the whole 24h range is
only about 2.7%, and every kit baseline loses on it (EMA-cross -$141.70,
momentum -$17.90, RSI-Bollinger -$33.78, ADX-momentum -$62.55,
buy-and-hold -$18.41). Trend following whipsaws here — the fast/slow EMA
crosses up 34 times — so this bot does the opposite: it buys small dips
inside the range and sells the bounce.

How it gets in (flat only): the close sits at least DIP_BPS below the
rolling DIP_BARS-bar high and ticks up from the previous bar. On this
window that fires near the troughs of the day's oscillations (around
$59,700 and $59,450), not on dead-cat bounces in a fresh fall, because
the dip is measured against a short 30-bar high: the price has to have
actually pulled back within the last half hour.

How it gets out (in a position, after MIN_HOLD bars):
  - A take-profit TP_BPS above the decision close: the bounce this
    window offers is about 0.8-1.0%, so bank it instead of waiting for a
    run that never comes.
  - A trailing stop TRAIL_BPS under the best close since entry, for the
    legs that do run further.
  - A hard stop STOP_BPS under the decision close, so a flush that keeps
    flushing cannot take more than one bad trade's worth.

What keeps it small: full equity in, never adding to a loser, a cooldown
after every exit, and no fresh entries once equity has slipped 10% under
its peak, which guards the 25% maximum-drawdown bar on the race window.

Tuning note: the winning region is a plateau, not a peak — DIP 60-80 bps,
take-profit 60-80 bps, trail 100-150 bps and stop 150-300 bps all clear
the dev gate with 2-4 trades, both halves positive, max drawdown under
1%. The centre of it (DIP 80, TP 80, trail 120, stop 200) graded
+$8.25; this revision ships DIP 70 / TP 70, the same plateau one step
earlier on both the entry dip and the bounce, re-graded on the kit
before submitting.

Everything here is deterministic: plain arithmetic over closes in arrival
order, no clock, no environment, no randomness. Fills land at the next
bar's open, so each order caps its slippage at 200 bps.
"""

import os
import sys

_VENDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")
if _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)
import makefun_bars

ASSET = "CBBTC"

# --- knobs, tuned on this kit's dev window; grade-local is the arbiter ---
DIP_BPS = 70            # buy when the close is >= 0.7% under the rolling high
DIP_BARS = 30           # bars of rolling high for the dip buy (30 minutes)
FIRST_TRADE_BAR = 40    # earliest bar the dip entry may fire on
SIZE_BPS = 10000        # 100% of equity in each trade
STOP_BPS = 200          # hard stop under the decision close
TRAIL_BPS = 120         # trailing stop under the best close since entry
TP_BPS = 70             # take-profit above the decision close
MIN_HOLD = 5            # bars before the trailing stop / take-profit can fire
REST_BARS = 30          # bars to wait after an exit before a new entry
EQUITY_FLOOR_BPS = 9000  # no new entries under 90% of peak equity
SLIP_CAP_BPS = 200      # max slippage named on every order
MIN_SPEND = 1000000     # at least 1 USDC per buy (quote units)


class DipBounceTrader:
    """Dip state plus the one-reply-per-batch decision."""

    def __init__(self):
        self.px = []               # closes in USD, arrival order
        self.buy_px = 0.0          # decision close of the current trade
        self.best_px = 0.0         # best close since entry
        self.open_bar = -10 ** 9
        self.shut_bar = -10 ** 9
        self.equity_top = 0
        self.bar_no = 0
        self.last_t = None

    def _dip_signal(self, close):
        # A real pullback inside the last half hour, ticking back up.
        top = max(self.px[-DIP_BARS:])
        return (
            self.bar_no >= FIRST_TRADE_BAR
            and close < top * (1 - DIP_BPS / 10000.0)
            and close > self.px[-2]
        )

    def _enter(self, state, equity):
        spend = min(state.cash, state.weight_room(ASSET),
                    equity * SIZE_BPS // 10000)
        if spend < MIN_SPEND:
            return []
        self.open_bar = self.bar_no
        self.buy_px = self.px[-1]
        self.best_px = self.px[-1]
        return [{
            "side": "buy",
            "symbol": ASSET,
            "notional_quote_units": int(spend),
            "max_slippage_bps": SLIP_CAP_BPS,
        }]

    def _leave(self, state, qty):
        self.shut_bar = self.bar_no
        return [{
            "side": "sell",
            "symbol": ASSET,
            "qty": int(qty),
            "max_slippage_bps": SLIP_CAP_BPS,
        }]

    def decide(self, state, batch):
        """One decision per batch, from the latest bar the state carries."""
        bar = state.latest.get(ASSET)
        if bar is None:
            return []
        raw = int(bar["c"])
        if raw <= 0:
            return []
        scale = state.symbols[ASSET]["price_scale"]
        close = raw / (10 ** scale)
        if self.last_t == bar.get("t"):
            return []  # a batch can repeat the latest bar; count it once
        self.last_t = bar.get("t")
        self.bar_no += 1
        self.px.append(close)

        if state.warming_up:
            return []

        equity = state.equity
        if equity > self.equity_top:
            self.equity_top = equity
        held = state.positions.get(ASSET)
        qty = held.qty if held is not None else 0

        if qty == 0:
            if self.bar_no - self.shut_bar < REST_BARS:
                return []
            if len(self.px) < DIP_BARS:
                return []
            if equity * 10000 < self.equity_top * EQUITY_FLOOR_BPS:
                return []
            if self._dip_signal(close):
                return self._enter(state, equity)
            return []

        if close > self.best_px:
            self.best_px = close
        if close < self.buy_px * (1 - STOP_BPS / 10000.0):
            return self._leave(state, qty)
        if self.bar_no - self.open_bar >= MIN_HOLD:
            if close >= self.buy_px * (1 + TP_BPS / 10000.0):
                return self._leave(state, qty)
            if close < self.best_px * (1 - TRAIL_BPS / 10000.0):
                return self._leave(state, qty)
        return []


def run_bot():
    trader = DipBounceTrader()
    makefun_bars.run(lambda state, batch: trader.decide(state, batch),
                     on_done=lambda state, done: None)


if __name__ == "__main__":
    run_bot()
