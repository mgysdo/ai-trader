"""Plain LIMIT BUY orders (no stop, no TP) — for long-term DCA buys, not trades. Binance Spot.

Run by the user, never by Claude. Dry run by default: checks balance, filters and
price sanity and prints exactly what would be sent. --confirm places every order.

    ./venv/bin/python scripts/place_limit_buys.py 44400:0.00027 40000:0.00030 37000:0.00032
    ./venv/bin/python scripts/place_limit_buys.py 44400:0.00027 ... --confirm
    ./venv/bin/python scripts/place_entry.py --cancel     # cancels ALL open BUY orders

Each argument is PRICE:QTY. A price above the market would fill at once as a taker,
so anything more than 0.3% above the current price is refused.
"""
import argparse
import os
import sys
from decimal import Decimal

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from main import (  # noqa: E402
    API_KEY,
    API_SECRET,
    _binance_public_get,
    _binance_signed_request,
    get_free_balance,
    get_symbol_filters,
    round_down_step,
)

SYMBOL = "BTCUSDT"
FEE = 0.00075
TICK = Decimal("0.01")  # BTCUSDT price tick


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("orders", nargs="+", metavar="PRICE:QTY")
    ap.add_argument("--confirm", action="store_true", help="actually place the buys")
    a = ap.parse_args()
    if not API_KEY or not API_SECRET:
        sys.exit("BINANCE_API_KEY / BINANCE_API_SECRET missing from .env")

    price = float(_binance_public_get("/api/v3/ticker/price", {"symbol": SYMBOL})["price"])
    usdt = get_free_balance("USDT")
    filt = get_symbol_filters(SYMBOL)
    print(f"BTC now {price:,.2f} | free USDT {usdt:.2f}")

    orders, problems, total = [], [], 0.0
    for spec in a.orders:
        try:
            px, qty = spec.split(":")
            p, q = float(px), float(qty)
        except ValueError:
            sys.exit(f"Bad order '{spec}', expected PRICE:QTY")
        cost = p * q * (1 + FEE)
        total += cost
        print(f"BUY  {qty} BTC LIMIT {px} (GTC) ≈ {cost:.2f} USDT")
        if p > price * 1.003:
            problems.append(f"{px}: more than 0.3% above the market")
        if Decimal(qty) != round_down_step(qty, filt["step_size"]):
            problems.append(f"{qty}: qty must be a multiple of {filt['step_size']}")
        if Decimal(px) != round_down_step(px, TICK):
            problems.append(f"{px}: price must be a multiple of {TICK}")
        if Decimal(str(p * q)) < filt["min_notional"]:
            problems.append(f"{spec}: below min notional {filt['min_notional']}")
        orders.append((px, qty))
    print(f"Total ≈ {total:.2f} USDT (incl. fees if paid in USDT)")
    if total > usdt:
        problems.append(f"total {total:.2f} > free USDT {usdt:.2f}")
    if problems:
        sys.exit("Refusing:\n  - " + "\n  - ".join(problems))

    if not a.confirm:
        print("\nDry run only — nothing sent. Re-run with --confirm to place them.")
        return

    for px, qty in orders:
        try:
            o = _binance_signed_request("POST", "/api/v3/order", {
                "symbol": SYMBOL, "side": "BUY", "type": "LIMIT", "timeInForce": "GTC",
                "quantity": qty, "price": px,
            })
            print(f"Placed {px}: order {o['orderId']} {o['status']} (filled {o['executedQty']})")
        except requests.HTTPError as e:
            sys.exit(f"Binance error on {px}: {e.response.text} — earlier orders (if any) stay open")


if __name__ == "__main__":
    main()
