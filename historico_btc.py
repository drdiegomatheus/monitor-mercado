"""Baixa candles de 1h do BTC em volta de uma data (uso pontual, roda no GitHub Actions) e grava CSVs por corretora."""
import csv, datetime as dt, json, sys, urllib.request

ini = dt.datetime.fromisoformat(sys.argv[1]).replace(tzinfo=dt.timezone.utc)   # início (UTC)
fim = dt.datetime.fromisoformat(sys.argv[2]).replace(tzinfo=dt.timezone.utc)   # fim (UTC)
T = lambda d: int(d.timestamp())

def get(u):
    r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    return json.load(urllib.request.urlopen(r, timeout=40))

def bitstamp():
    d = get(f"https://www.bitstamp.net/api/v2/ohlc/btcusd/?step=3600&limit=1000&start={T(ini)}&end={T(fim)}")["data"]["ohlc"]
    return [(int(x["timestamp"]), float(x["open"]), float(x["high"]), float(x["low"]), float(x["close"]), float(x["volume"])) for x in d]

def coinbase():
    out, t = [], ini
    while t < fim:
        e = min(fim, t + dt.timedelta(hours=290))
        d = get(f"https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600&start={t.strftime('%Y-%m-%dT%H:%M:%SZ')}&end={e.strftime('%Y-%m-%dT%H:%M:%SZ')}")
        out += [(x[0], x[3], x[2], x[1], x[4], x[5]) for x in d]; t = e
    return sorted(set(out))

def binance():
    d = get(f"https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1h&startTime={T(ini)*1000}&endTime={T(fim)*1000}&limit=1000")
    return [(int(x[0]) // 1000, float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[5])) for x in d]

def kraken():
    d = get(f"https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=60&since={T(ini)}")["result"]
    k = [v for kk, v in d.items() if kk != "last"][0]
    return [(int(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[6])) for x in k if T(ini) <= int(x[0]) <= T(fim)]

def cryptocompare():
    d = get(f"https://min-api.cryptocompare.com/data/v2/histohour?fsym=BTC&tsym=USD&limit=400&toTs={T(fim)}")["Data"]["Data"]
    return [(x["time"], x["open"], x["high"], x["low"], x["close"], x["volumefrom"]) for x in d if T(ini) <= x["time"] <= T(fim)]

for nome, f in (("bitstamp", bitstamp), ("coinbase", coinbase), ("binance", binance), ("kraken", kraken), ("cryptocompare", cryptocompare)):
    try:
        rows = [r for r in f() if T(ini) <= r[0] <= T(fim)]
        rows.sort()
        with open(f"{nome}.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["time_utc", "open", "high", "low", "close", "volume"])
            for r in rows: w.writerow([dt.datetime.fromtimestamp(r[0], dt.timezone.utc).strftime("%Y-%m-%d %H:%M")] + list(r[1:]))
        m = min(rows, key=lambda r: r[3])
        print(nome, len(rows), "candles | menor mínima", m[3], "na vela de", dt.datetime.fromtimestamp(m[0], dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    except Exception as e:
        print(nome, "falhou:", repr(e)[:150])
