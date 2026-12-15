# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project

Automated BTC/USDT trading bot on Binance. **Production strategy: daily trend
allocator** — long BTC when the daily close > SMA(100)×1.02, fully in USDT
when close < SMA(100)×0.98. Spot only, long-or-cash, no leverage, no shorting.

User's long-term goal: $500–1k/month. That needs ~$30–60k capital at a
realistic 1–2%/month — the plan is: prove the engine on $200, add external
deposits over time. Do not entertain $/day targets on small capital.

## Files

- [main.py](main.py) — the allocator bot. Paper mode ($200 start). Checks
  hourly via public Binance REST, acts at most once per completed UTC daily
  candle. State: `allocator_state.json` (survives restarts). Trades:
  `allocator_trades.csv`. Telegram on switches. `--once` flag = single check
  (cron/testing). `LIVE_TRADING=true` in `.env` enables real orders (default
  paper); `--check-live` = read-only connectivity test.
- [trend_daily.py](trend_daily.py) — self-contained 9-year validation of the
  strategy (keep; rerun after refetching data to re-verify).
- [scripts/fetch_data.py](scripts/fetch_data.py) — Binance public klines →
  `data/*.csv`. e.g. `--interval 1d --months 108`.
- `data/BTCUSDT_1d.csv` — daily history 2017→2026 used by trend_daily.py.
- `scripts/botctl.sh` — start|stop|restart|status|logs for the bot.
  Running on the user's Mac in PAPER mode since 2026-12-15 (no VPS, zero cost). Telegram is
  blanked in start_btc_bot.sh; alerts go in Claude chat. Needs a manual start after a reboot.
  Before going live: a live SELL sells ALL BTC in the account, including the long-term hold.
- Manual-trading helpers. The **user** runs every `--confirm`/`--cancel`; Claude
  only runs dry runs and read-only checks:
  - [scripts/place_entry.py](scripts/place_entry.py): stop-limit BUY, then it
    auto-places the protective OCO when the buy fills (`--resume ORDER_ID` waits on an
    existing buy; `--cancel`). `--buy-limit PRICE` = LIMIT buy below the price as
    one OTOCO, so Binance attaches the OCO itself (preferred; no laptop needed).
    Dry run by default.
  - [scripts/place_oco.py](scripts/place_oco.py): protective OCO sell (TP +
    stop-limit) on BTC already held.
  - [scripts/place_limit_buys.py](scripts/place_limit_buys.py): plain LIMIT
    buys (`PRICE:QTY ...`, no stop/TP) for long-term DCA, not trades. Refuses
    prices more than 0.3% above the market. Dry run by default.
  - [scripts/watch_bullish.py](scripts/watch_bullish.py): read-only 4h
    trend-turn alert (failed its backtest, so it's an alert-to-look tool only).
    `--no-telegram` = exit on alert, for Claude Code background tasks + mobile push
    (the user's preferred channel).
  - [scripts/telegram_bot.py](scripts/telegram_bot.py): read-only Telegram
    command bot (/status /orders /check /levels). Currently off.
  - [scripts/scan_candles.py](scripts/scan_candles.py): labels recent
    candlestick patterns (vocabulary only).
- venv rebuilt 2026-07-14 (Homebrew python3); deps: requests, pandas, numpy,
  python-dotenv only.

## Evidence for the strategy (validated 2026-07-14, 9y of data, 4 regimes)

All SMA lengths 50–200 beat buy&hold (14.6x, −83% DD): SMA50=61x/58.7% CAGR,
SMA100=22x/41.6%, SMA150=12x/−49% DD, SMA200=6.3x. Hysteresis bands 0–3%
tested: 2% halves switch count, keeps returns → chosen config SMA100+2%
(mid-plateau, not hindsight-best). Cuts every bear year (2018: −43% vs −73%;
2022: −50% vs −64%; 2026 YTD: −4.8% vs −28.5%). Expect ~2–4%/month **average**
but lumpy: only ~35–42% of months positive, historical drawdowns −50%+.
The #1 risk is abandoning the system mid-drawdown, not the code.

**Monthly deposits: DCA vs allocator vs 50/50 (tested 2026-12-15).** $100/month,
2017-12 → 2026-12-14, signal at the close, trade at the next open, 0.125%/side, idle cash earns 0%:

| | Final / paid in | Money-weighted return/yr | Max DD (time-weighted) |
|---|---|---|---|
| DCA (buy monthly, never sell) | 2.8x | 22% | −83% |
| Allocator (deposits wait in USDT until long) | 11.1x | 51% | −68% |
| 50/50 | 7.0x | 41% | −74% |

Allocator also won to the Oct-2025 top (14.0x vs 8.5x), in both halves (5.6x vs 3.2x; 1.9x
vs 1.05x), in 79% of rolling 3y and 98% of 5y windows (overlapping), and for all 24 SMA
50–200 / band 0–3% settings (3.6–10.7x vs DCA 2.7x, from 2018-04). SMA100+2% is the best
band in its row, so expect less than 11x. Caveats: mostly in-sample, one asset, few cycles.
**Implication: new deposits wait in USDT for the allocator's BUY. Don't DCA below the SMA100.**

**Already holding far below the SMA100: hold or switch? (tested 2026-12-15, BTC 37% below.)**
On the 64–72 past days ≥35% below (only 5 earlier episodes), selling to follow the allocator
vs holding was about even: it won 56% of the time after 1y, 30% after 2y, 50% after 3y. It did
soften the worst case (1y 0.65x vs 0.50x; 2y 1.16x vs 0.78x). So there's no return case for
selling this deep, only a risk case. **Plan for the 0.00079 BTC: keep it, add nothing below the
SMA100, and from the allocator's next BUY treat it as allocator money (sell on its next SELL).**

## Graveyard — tested and conclusively dead (2026-07-14). Do NOT revisit.

Intraday BTC on OHLC candles, 12 months of real 5m/1h data, 70/30 train/test:

| Archetype | Variants | Profitable OOS |
|---|---|---|
| EMA9/21+RSI momentum 5m (the original bot) | 72 | 0 (0 even in-sample) |
| Bollinger+RSI mean reversion 5m & 1h, long-only | 132 | 0 (0 even in-sample) |
| Donchian breakout 5m & 1h, futures fees, both sides | 24 | 0 (6 in-sample, all collapsed) |

**YouTube "1-minute scalping" strategies (tested 2026-11-17, 21 days of real
1m Binance data, BTC −21% / ETH −24% / SOL −28% over the window):**

| Video strategy | Test | Result after real fees |
|---|---|---|
| VWAP ± σ-band mean reversion, 1m BTC (buy lower band → exit at VWAP), long-only spot 0.075%/side | 1/2/3σ, ± stop | 6/6 lose: $38 → $16.63–$36.12. Zero-fee version looks great (63% win) — that's what the videos show |
| Fib pump-fade SHORT, 1m (strong green vol-spike candle → pullback to 0.3/0.2 → short the bounce at 0.5/0.6), futures 10x, promo for Bybit referral | BTC/ETH/SOL, 3 entry/stop combos, futures maker+taker fees | All lose (PF 0.13–0.63) even in a falling market that favours shorts; zero-fee edge ≈ +0.003–0.016%/trade; 10x → −32% to −84% |

**Re-confirmed 2026-11-18 on BTC + ETH** (1m/30d and 5m/90d, 5 scalping
archetypes + random-entry control × 6 TP/SL combos = 144 variants): 0
profitable after maker fees (0.15% rt); every ≥70%-win-rate variant (small TP,
wide SL) also lost; real signals ≈ random entries (gross edge ≈ 0). Caveat:
long-only in a falling window (BTC −7…−22%, ETH −20…−26%).
ETH daily allocator (same SMA100±2% rules, OOS for ETH): 31.7x vs 3.95x B&H,
maxDD −66% vs −94% (2017-11→2026-11); but 2% band is a spike (1%=17.7x,
3%=14.3x) → expect ~12–18x. Not yet in main.py.

**Opening Range Breakout (YouTube "1 Minute Scalping Strategy Works Everyday",
tested 2026-11-19):** mark 15m range at 09:30 ET, enter on 5m close beyond
(breakout) or on retest, stop other side/mid, target 1–2R. US stocks, 60 days
5m Yahoo data: NVDA PF 1.3–1.5 (only via shorts while NVDA −28%; long-only
lost), TSLA/AAPL/QQQ/SPY ≈ 0 or negative. BTC/ETH (180d, US-open or 00:00 UTC
"open"): 11 of 12 variants lose after fees. 60 days is too short to validate
the NVDA result → not proven, not pursued. Forex + gold (EUR/USD, GBP/USD,
USD/JPY, gold futures; ~60–73 days 5m; NY/08:20/London/Asia opens, 64
variants, retail costs 0.015–0.03% rt): 63 of 64 lose; only gold 08:20 ET
breakout RR1 +1.4% (PF 1.17) ≈ chance. Gross edge ≈ 0 everywhere.

**Fib 50% retracement + leverage scale-in (YouTube "Simple Way To Profit In
Any Market Trading Crypto With Leverage", Bitget-sponsored, tested
2026-11-19):** after a swing, buy the 50% retrace, add at 61.8/78.6, stop
below swing low, target swing high. BTC+ETH, 15m/1h/4h, long+short, 12
configs: ~45% hit target vs ~50% stopped (coin flip); 10 of 12 lose at 1x
after futures fees; at 5x 11 of 12 lose (−20…−100%), at 10x 11 of 12 lose
~all. Only ETH 15m short positive (+8% at 1x) in a −17% market ≈ chance.

**Morning reversal at 09:30 ET (YouTube "How To Day Trade Using Only $50",
Riley Coleman, NinjaTrader affiliate, tested 2026-11-19):** discretionary;
approximated as: session trends ≥X% from open → big counter candle with
LH/HL → enter on its break, stop beyond session extreme, 1:3 RR, BE at 1R.
ES/NQ/gold (60d) all lose. ETH looked good on 180d (PF 1.5) but on 2y split:
1st half 0 of 12 param sets profitable, 2nd half 7 of 12 → regime luck, not
edge. BTC 2y: lost in nearly all variants. The video's *process* advice
(demo first, avoid prop firms, few trades, 1:3 RR, don't overtrade) is sound.

**Candlestick patterns (tested 2026-11-18)**, 24 classic patterns (hammer,
engulfing, harami, stars, tweezers, three-inside/outside, soldiers/crows…) on
BTC+ETH 1d (9y) / 4h (3y) / 1h (1y), next-3-candle return vs baseline: ≈ coin
flip — most point the right way in only 2–3 of 6 datasets; significant hits
(5 of 144) ≈ what chance alone gives. Only exception: **Three white soldiers
on DAILY** (+2–2.5% excess, 5/6 right way) = trend continuation, i.e. the same
effect the allocator already captures. Use patterns as chart vocabulary only;
`scripts/scan_candles.py` labels recent candles with this caveat.

**1h bullish signal against the 4h trend = trap (live case, 2026-11-19):**
`watch_bullish.py` v1 (1h close > 64k reclaim & EMA50, 1h RSI > 50, 1h
higher low) fired at 64,038 while the 4h close was still below its 4h EMA20 —
that was the exact top. BTC then fell −14% to 55,130 in ~40h (crash low
2026-11-21, record volume). The user's manual spot trade (0.0006 BTC @
64,385) was stopped out by its OCO at 61,378 for −$1.85 (−4.8%), as planned;
holding would have been −$5.60 at the low. The user didn't take the leverage
trade: 10× would have been liquidated, and 3× with a stop would have lost ~8%
of margin. Watcher v2 now requires the 4h trend to confirm (4h close > EMA20, 4h RSI > 50,
4h higher low). Also: daily RSI ≈ 20 ("oversold") did not mark the bottom,
and it fell another 14%. Meanwhile the allocator was in cash the whole time
(BTC −33% from its 120d high of 87,396).

**News-driven short squeezes fade against the daily trend (live case, 2026-11-23):**
Nvidia reinstated Jensen Huang after his 2026-11-12 exit, which had helped
crash BTC to 55,130. BTC spiked from ~61k to 64,603 in minutes on 12,166 BTC of 4h volume
(~$372M of shorts liquidated), left a long upper wick, faded the same day, and
broke the 60,386 4h higher low to reach ~59.5k by 2026-11-24. The buying was forced
short-covering, not new demand. Once it was spent, the daily downtrend
(RSI ~27, far below SMA100) resumed. A long wick above resistance on
huge volume = exhaustion, not a breakout. "Buy the dip after the fake-out" also
failed. Manual trade log on ~38.7 USDT (spot, every trade with an OCO stop):
(1) 64,385 → stop 61,378, −$1.85; (2) 61,100 → TP 63,700, +$1.51;
(3) 61,500 → stop 60,300, −$0.80. Total ≈ −$1.10 (−2.8%), vs ≈ −7.5% for
buy-and-hold from entry 1. Stops worked every time, but there was no edge: 1 win, 2 small losses,
consistent with the backtests. The allocator stayed in cash throughout.
Helpers that worked: `place_entry.py --buy-limit` (an OTOCO, where Binance attaches the
TP/stop on fill, so no laptop is needed) and moving the stop up above break-even once in profit.

**Manual-trade rules learned from the live trades (2026-11-27 → 12-02):**
(1) Pick the limit-buy level from structure (range floor, EMA retest), then
**don't move it up** while price runs away. The 57,500 → 59,400 → 60,400
re-pricing chased a failed 4h breakout, and the order filled on the first dip
before the reversal (0.00061 @ 60,400, TP 62,100 / stop 59,500; stopped 12-02 22:10 at 59,500, −$0.55 + ~$0.05 BNB fees).
A missed fill costs $0.
(2) A TP above resistance that keeps rejecting isn't worth its paper R:R. Put the
TP just under the ceiling (e.g. ~61.3k under 61.5–62.2k), and weigh how likely
each side is to be hit, not just how far away it is.
(3) Below the daily SMA100, 4h "breakouts" on volume still failed within hours
(61k, twice). That's the live version of the watcher-v2 OOS failure below.
(4) **Rule: no manual long trades while the daily close is below the SMA100.** Wait for a
daily close back above the latest resistance band, or for the allocator's own entry. Live
result: dip-buys below the SMA100 lost 5 of 6 times. Trade 6 was the 12-03 crash (BTC
59.4k → 50,855, about $1.8–2B liquidated, below the ~52.9k realized price). Its retest
OTOCO, 0.0005 @ 51,900 with TP 55,700 under the 55.9–56k ceiling and stop 50,600,
filled 12-04 and was stopped the same day at 50,600 (−$0.65 + fees) when the crash low
broke (50,192). "Crash lows get retested" was true, but the retest didn't hold.
Manual total 38.68 → 36.49 USDT (about −5.6%, 1W/5L), while the allocator sat in cash at
$0 loss. Every stop worked. The problem is the setup, not the execution.

**Watcher v2 4h checklist backtested (2026-11-22) — FAILS OOS, never automate.**
Fresh signal (4h close>EMA20, RSI>50, confirmed higher low w=2) → long next
open, stop under swing low, fees 0.075%/side, 2018-05→2026-11 4h, 70/30 split,
200× random-entry control. 10 variants (TP 1/2/3R, EMA exit, 4-day time exit, ±
daily SMA100 filter). Train looked great (+dailySMA100, EMA exit: PF 1.95,
+752% vs random +103%), but in the test window all were PF ≤ 1.09. That best one
went to PF 0.82, −20%, worse than random 68% of the time. The in-sample "edge" was just the
daily trend (= the allocator). The allocator over the same test window: +49%,
maxDD −27%, 15 switches. The watcher stays an alert-to-look tool only.

Lesson: if a strategy only works without fees, it doesn't work. TradingView
backtests/paper trading default to zero fees, which is why these look good on
video. "Bear flag" chart-pattern video (2026-11-17) = useful market-structure
reading (lower highs, broken support → resistance), not a testable strategy.

Structural lessons: (1) gross edge of these signals ≈ zero — fees only made it
worse; (2) tight 5m stops + fixed-$ risk ⇒ large notional ⇒ ~0.15%/side costs
put every trade ~1R down; (3) the original bot's 3 paper trades (2 wins) were
pure noise — real win rate ~30%. Test window was a bear year (BTC −42%,
2025-07→2026-07); benchmark any long-only result against that.
Research scripts were removed in cleanup (results preserved above); old code
recoverable via git history. Old EUR/USD "Simon" strategy also removed.

## Pandas 3.0 gotcha

CSV-parsed datetimes may not be ns-resolution; `astype("int64")` then yields
NOT-nanoseconds and silently breaks epoch math. Convert via
`.values.astype("datetime64[ns]")` first.

## Deployment status — PAUSED 2026-07-29 (VPS being destroyed)

Was deployed on a DigitalOcean droplet (`ubuntu-s-1vcpu-2gb-sgp1`, $12/mo,
Ubuntu 24.04, repo at `/root/ai-trader`) as systemd service `ai-trader`
(enabled = survives reboots, Restart=always) from 2026-07-14 to 2026-07-29.
**Paper burn-in PASSED** (15 days, one graceful restart survived correctly
via systemd, zero errors, zero state corruption — see gate 1 below). No live
trade was ever placed; real Binance balance stayed at $0.04 (never funded).

**User is destroying the droplet to stop the $12/mo cost while paused**
(reasoning: no live position, no funds deposited, BTC nowhere near the entry
trigger — lowest-risk possible moment to pause). Destroying (not just
powering off) is required to actually stop DO billing. `.env` is gitignored
and only existed on the droplet — user was told to save its contents (Telegram
token/chat ID + rotated Binance key/secret) externally before destroying;
everything else (all code) is already on GitHub main, current as of commit
`bd07b88`, nothing is lost by destroying the droplet.

**To resume — do this in order:**
1. Spin up a fresh droplet (any size — even $6/mo 1GB comfortably fits this
   bot; the old $12/mo 2GB was oversized for a ~47MB-RAM workload).
2. Follow [DEPLOY.md](DEPLOY.md) top to bottom (same as original deploy).
3. Restore `.env` (from the user's saved backup, or re-enter values).
4. **Update the Binance API key's IP restriction to the NEW droplet's IP** —
   the old IP is gone with the old droplet; skipping this makes `--check-live`
   and any live order fail auth (fails safe, but blocks operation until fixed).
5. Re-verify: `--check-live`, then a fresh burn-in stretch before trusting it
   again (the 15-day record was validated on infra that no longer exists).
6. Decide when to actually deposit funds and flip `LIVE_TRADING=true` —
   nothing about strategy validity expired during the pause, only the
   infra-uptime evidence needs re-establishing.

DO resize was attempted first (cheaper tier on the SAME droplet, no migration
needed) but DO does not allow shrinking disk on resize — the $4/$6 tiers were
greyed out ("not available because it has a smaller disk") since the existing
50GB disk is locked to the $12+/mo tiers. A same-provider fresh-droplet
migration to a smaller disk was considered and explicitly deferred in favor
of a full pause instead.

**Account state (2026-11-17):** Katana DeFi positions (Yearn vaults, avKAT)
withdrawn; 38.68 USDT deposited to Binance Spot. "Use BNB to pay fees" is ON
(spot 0.075%/side). User started trading manually on Binance Spot (browser) —
Claude may analyse charts and compute order values but never places orders.

**Long-term DCA hold (started 2026-12-05). This is separate from manual trading and rule (4).**
After the 12-04 flash crash to 42,000 (≈$3.6–4B liquidated, lowest since early 2024),
the user chose to put the whole manual balance (36.49 USDT) into a no-stop hold in three
LIMIT buys: 0.00027 @ 44,400 (filled 44,309.83, 11.96 USDT), 0.00030 @ 40,000 (moved 12-08 to
0.00027 @ 45,000, the 4h breakout base and Dec 4 close) and 0.00032 @ 37,000. Plan: if 2 and 3 are still unfilled by about Dec 11–14 (after FOMC/CPI),
cancel them and buy at market in 1–2 parts. Hold until the allocator flips long
(about 78k) or 12+ months. No stop and no panic sell: −20…−30% on paper is expected.
12-13 fallback: 37k cancelled (BTC ranged 45.6–51k after FOMC), bought 0.00025 at
48,457.08 (12.11 USDT), so the hold is 0.00052 BTC at an average of about 46.3k. The 45k
buy filled 12-15. **Plan complete: 0.00079 BTC, average ~45,860 (36.23 USDT); no open orders.**
Exit rule replaced 12-15: not "12+ months" but the allocator's next SELL after its next BUY
(see the hold-or-switch test above).

## Agreed gates to live trading (in order)

1. ~~Clean burn-in uptime record~~ ✅ **PASSED 2026-07-29.** 15 days, one
   graceful restart (systemd `enable` + `Restart=always` recovered it
   correctly, not a crash loop — confirmed via journalctl start/stop pairs),
   zero errors, zero state corruption, hourly heartbeats unbroken.
2. ~~Implement live order path~~ ✅ **DONE 2026-07-29.** main.py: hand-rolled
   HMAC-signed Binance REST client (no new deps — stdlib hmac/hashlib/decimal
   + existing requests). `LIVE_TRADING=true` in `.env` flips it (default
   stays PAPER). Sizes every order from the **actual live USDT/BTC balance**
   at that moment (get_free_balance), not remembered state — DCA deposits
   auto-deploy at the next BUY as required. MIN_NOTIONAL/LOT_SIZE filters
   fetched from Binance and respected (round_down_step). Safety cap
   `BINANCE_MAX_NOTIONAL_USD` (default $5000) refuses oversized orders and
   alerts instead. `--check-live` does a read-only balance/connectivity test
   with no order placed. Failed live orders leave `last_processed_close`
   unsaved so the next hourly check retries automatically. Full walkthrough:
   [DEPLOY.md](DEPLOY.md) "Going live" section.
   **Follow-up fix (commit bd07b88, same day):** order-response fields
   (`executedQty`/`cummulativeQuoteQty`) are the GROSS trade amount, not
   fee-net — fixed to read the real balance delta before/after each order
   instead, which is correct regardless of which asset pays the fee (BTC/USDT
   vs BNB discount). Trade *sizing* was never affected (always balance-based),
   only logged/state precision was.
3. ~~Rotate Binance API keys~~ ✅ **DONE 2026-07-29**, confirmed by user:
   Withdrawals disabled + IP-restricted (to the droplet that has since been
   destroyed — **the new droplet's IP must be added to this key's restriction
   when resuming**, see Deployment status above).
4. Go live with the $200. Expectation set with user: ~1–3%/month average,
   lumpy months, −50%+ historical drawdowns, possibly months in cash.
   The #1 risk is abandoning the system mid-drawdown — remind, don't tinker.
5. Grow capital externally ($500–1k/month goal needs ~$30–60k at 1–2%/month);
   the engine scales as-is.

## Conventions

- Never commit or push unless the user asks.
- `.env` holds Binance + Telegram creds. **`.env` is tracked in git history —
  keys should be rotated and the file untracked (git rm --cached).** Never
  print or commit secrets.
- Public Binance endpoints need no keys — paper mode runs without secrets.
- **ISP DNS block (2026-12-06):** the user's Malaysian ISP DNS (1.9.1.9 / 202.188.x)
  resolves `api.binance.com` to a dead IP (175.139.142.25), so every script and watcher
  times out while the rest of the internet works. The user switched the Mac's DNS to
  1.1.1.1 / 8.8.8.8. If Binance calls time out again, check `dig +short api.binance.com`
  first. `data-api.binance.vision` (public market data only) stayed reachable.
- Any new strategy idea goes through the gauntlet before touching the bot:
  real data → train/test split → profitable OOS (PF > ~1.3) → paper → live.
