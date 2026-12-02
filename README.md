# cbBTC Dip-and-Bounce Bot

[![make.fun](https://make.fun/badge/btc-race-24h-20261202-1800.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261202-1800/Mnkjv/btc-race-24h-20261202-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261202-1800/Mnkjv/btc-race-24h-20261202-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800)

Trades Coinbase Wrapped BTC against USDC on 1-minute on-chain bars in
[make.fun's "Race a BTC trading bot live for 24 hours"](https://make.fun/bounty/btc-race-24h-20261202-1800)
(`btc-race-24h-20261202-1800`). Paper money only — nothing here trades for real.

## How it trades

One position at a time from $1,000 of paper USDC. The dev window is a
choppy, slowly falling day — trend following whipsaws on it (the fast/slow
EMA crosses up 34 times, and every kit baseline loses) — so this bot buys
small dips inside the range and sells the bounce:

- **Dip entry:** the close sits at least 80 bps under the rolling 30-bar
  high and ticks up from the previous bar. That fires near the troughs of
  the day's oscillations, not on dead-cat bounces in a fresh fall.
- **Exits:** an 80 bps take-profit above the entry close (the bounce this
  window offers is about 0.8–1.0%), a 120 bps trailing stop under the best
  close since entry for legs that run further, and a 200 bps hard stop
  under the entry close. Take-profit and trail need a 5-bar minimum hold.
- **Guards:** a 30-bar cooldown after every exit, and no fresh entries once
  equity has slipped 10% under its peak (protects the 25% max-drawdown bar).

## The dev window

The kit's frozen 24-hour dev window is a choppy, slowly falling day:
buy-and-hold ends about 1.56% down over a 2.7% range, the first half losing
1.07% and the second half 0.49%. Every kit baseline loses on it (EMA-cross
-$141.70, momentum -$17.90, RSI-Bollinger -$33.78, ADX-momentum -$62.55,
buy-and-hold -$18.41). This bot grades at +$8.25 net PnL with 5 trades, a
0.67 win rate and 0.82% max drawdown, positive on both halves of the window.
The winning region is a plateau, not a peak: dips of 60–80 bps, take-profits
of 60–80 bps, trails of 100–150 bps and stops of 150–300 bps all clear the
dev gate.
