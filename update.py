"""Rebuilds README.md, data/warnings.csv and the daily data/history.csv from the free CryptoMarkets API. Standard library only: python3 update.py"""
import csv
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SITE = "https://cryptomarkets.cc"
SOURCE = f"{SITE}/v1/notices/rosters"
REPO = "https://github.com/cryptomarkets-cc/exchange-delisting-warnings"
UA = f"exchange-delisting-warnings/1.0 (+{REPO})"
HERE = Path(__file__).resolve().parent
# The lists that warn of a possible delisting; a zone or a tag for new coins is none.
KINDS = {"monitoring-tag": "Monitoring Tag", "investment-warning": "investment warning (유의종목)", "assessment-zone-st": "Assessment Zone and ST warning"}
FIELDS = ["exchange", "list", "coin", "since", "last_day_of_trading", "marked_by_exchange_api", "notice", "read_at"]


def fetch() -> dict:
    with urllib.request.urlopen(urllib.request.Request(SOURCE, headers={"User-Agent": UA}), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def rows_of(data: dict) -> list:
    """One row a coin and list: since when (its notice, when one is held), the announced last day, whether the exchange's own API marks it."""
    out = []
    for r in data["rosters"]:
        if r["family"] not in KINDS:
            continue
        own = r.get("exchangeMarks")
        for d in sorted(r["nowDetails"], key=lambda d: d["asset"]):
            out.append({"exchange": r["exchange"], "list": KINDS[r["family"]], "coin": d["asset"], "since": (d["since"] or "")[:10], "last_day_of_trading": (d["tradingEnds"] or "")[:10],
                        "marked_by_exchange_api": "yes" if own else "", "notice": d["notice"] or "", "read_at": own["readAt"] if own else data["updatedAt"]})
    return out


def day(iso: str) -> str:
    return datetime.fromisoformat(iso).strftime("%b %-d, %Y") if iso else ""


def readme(rows: list, data: dict) -> str:
    when = datetime.fromisoformat(data["updatedAt"].replace("Z", "+00:00")).strftime("%B %-d, %Y, %H:%M UTC")
    lists = {}
    for r in rows:
        lists.setdefault((r["exchange"], r["list"]), []).append(r)
    order = sorted(lists, key=lambda k: (k[0] not in ("Binance", "Upbit", "Bithumb"), k[0]))
    leaving = sorted((r for r in rows if r["last_day_of_trading"]), key=lambda r: (r["last_day_of_trading"], r["coin"], r["exchange"]))
    lead = f"As of {when}, coins under an exchange's delisting warning: " + "; ".join(f"{len(lists[k])} on {k[0]}" for k in order) + "."
    out = ["# Coins under a delisting warning on crypto exchanges", "", lead, "",
           "Binance's Monitoring Tag, the investment warnings of Upbit, Bithumb and GOPAX (유의종목), MEXC's Assessment Zone and ST warning: which coins are under them now, since when, and which already have a last day of trading. "
           "Upbit and Bithumb: the exchanges' own marks from their public API, read every hour. The others: rebuilt from their notices. Updated here every three hours.", "",
           f"Live: [coins at delisting risk]({SITE}/delistings/risk) · [Upbit]({SITE}/notices/tags/upbit-investment-warning) · [Bithumb]({SITE}/notices/tags/bithumb-investment-warning) · [Binance]({SITE}/notices/tags/binance-monitoring-tag) · "
           f"[업비트 유의종목]({SITE}/ko/notices/tags/upbit-investment-warning) · [빗썸 유의종목]({SITE}/ko/notices/tags/bithumb-investment-warning)", ""]
    if leaving:
        out += ["## Last day of trading already announced", "", "| Last day | Coin | Exchange |", "|---|---|---|", *[f"| {day(r['last_day_of_trading'])} | {r['coin']} | {r['exchange']} |" for r in leaving], ""]
    for k in order:
        out += [f"## {k[0]}: {k[1]}, {len(lists[k])} coins", "", "| Coin | Since | Last day of trading |", "|---|---|---|",
                *[f"| [{r['coin']}]({SITE}/listings/asset/{r['coin'].lower()}) | {f'[{day(r['since'])}]({r['notice']})' if r['notice'] else ''} | {day(r['last_day_of_trading'])} |" for r in lists[k]], ""]
    out += ["An empty \"since\": the coin is under the warning and CryptoMarkets holds no notice about the start. A coin that has left the exchange is taken out.", "",
            "## What a warning means", "", "- The exchange is reviewing the coin. It can lift the warning, extend it or end trading; a warning is not a delisting.",
            f"- When trading ends, withdrawals usually stay open for some weeks more: [deadlines by coin]({SITE}/delistings/withdrawals).", f"- Do you hold one of them? [Check your coins at once]({SITE}/check), or get a [free message]({SITE}/alerts) when an exchange warns about or removes one.", "",
            "## Files", "", "- [`data/warnings.csv`](data/warnings.csv): the tables above, one line a coin and exchange", "- [`data/history.csv`](data/history.csv): one reading a day, so that you can see when a coin came under a warning or left it",
            f"- The same as JSON, no key: [{SOURCE.replace('https://', '')}]({SOURCE})", "",
            "## More open data", "", "- [crypto-delistings](https://github.com/cryptomarkets-cc/crypto-delistings): every announced delisting, with dates", "- [crypto-new-listings](https://github.com/cryptomarkets-cc/crypto-new-listings): new listings on 22 exchanges",
            "- [crypto-withdrawals-suspended](https://github.com/cryptomarkets-cc/crypto-withdrawals-suspended): coins with closed deposits or withdrawals", "",
            f"Data: [CryptoMarkets]({SITE}). Free to use with this link beside it.", ""]
    return "\n".join(out)


def history(rows: list, path: Path) -> None:
    """One reading a day is kept: the first of the day."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    old = path.read_text(encoding="utf-8").splitlines() if path.exists() else ["date,exchange,list,coin"]
    if any(x.startswith(today) for x in old):
        return
    path.write_text("\n".join(old + [f"{today},{r['exchange']},{r['list']},{r['coin']}" for r in rows]) + "\n", encoding="utf-8")


def main() -> int:
    data = fetch()
    rows = rows_of(data)
    if len({r["exchange"] for r in rows}) < 4 or not any(r["marked_by_exchange_api"] for r in rows):
        print(f"only {len(rows)} rows, or no marks of an exchange's own: nothing written")
        return 0
    (HERE / "data").mkdir(exist_ok=True)
    with (HERE / "data" / "warnings.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    history(rows, HERE / "data" / "history.csv")
    (HERE / "README.md").write_text(readme(rows, data), encoding="utf-8")
    print(f"{len(rows)} rows, {len({r['coin'] for r in rows})} coins")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
