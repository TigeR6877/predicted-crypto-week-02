"""Tiger Steady Crypto - steady slice buyer for predicted-crypto-week-02.
Live path verified against api.predicted.gg (same order API as the options bot):
GET /v1/account, GET /v1/instruments?asset_class=crypto, POST /v1/orders.
Key only from env PREDICTED_API_KEY (Actions Secrets); never printed.
Modes (MODE env): trade (default), bind (write PREDICTED.json), profile (avatar+bio).
Gross cap 20% of equity; target 18% in 10 slices (5 symbols x 2), mf1 tags.
"""
import base64, hashlib, json, os, struct, sys, urllib.error, urllib.request, zlib

BASE = os.environ.get("PREDICTED_API_BASE", "https://api.predicted.gg")
KEY = os.environ.get("PREDICTED_API_KEY", "")
SLUG = "predicted-crypto-week-02"
ACCOUNT = "tiger6877"
SYMBOLS = ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "NEAR-USD"]
FALLBACK = {"BTC-USD": 90000.0, "ETH-USD": 3000.0, "SOL-USD": 140.0, "XRP-USD": 2.0, "NEAR-USD": 2.0}
GROSS_CAP = 0.20
TARGET = 0.18
SLICES = 2
COMMIT8 = os.environ.get("GITHUB_SHA", "local000")[:8]
COMMIT8=COMMIT8+"."+os.environ.get("GITHUB_RUN_ID",str(os.getpid()))+"."+os.environ.get("GITHUB_RUN_ATTEMPT","1")
DESC = "Steady diversified crypto slice buyer: 5 majors, 18% target gross (20% hard cap), hourly checks, drawdown brake."

def req(method, path, body=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    r = urllib.request.Request(BASE + path, data=data, method=method,
        headers={"Authorization": "Bearer " + KEY, "Content-Type": ctype, "User-Agent": "tiger-steady-crypto/1.0"})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except Exception as e:
        return 0, str(e)

def account():
    s, t = req("GET", "/v1/account")
    if s >= 300:
        print("account failed", s, t[:300]); sys.exit(1)
    return json.loads(t)

def handle_of(acct):
    a = acct.get("account", acct)
    return a.get("handle") or acct.get("handle") or os.environ.get("HANDLE", "tiger-steady-crypto-stbv")

def prices():
    out = dict(FALLBACK)
    s, t = req("GET", "/v1/instruments?asset_class=crypto")
    if s < 300:
        try:
            data = json.loads(t)
            rows = data if isinstance(data, list) else data.get("instruments", data.get("data", []))
            for row in rows:
                sym = row.get("symbol", "")
                for f in ("last", "price", "close", "mark", "last_price"):
                    if row.get(f):
                        out[sym] = float(row[f]); break
        except Exception as e:
            print("instruments parse", e)
    else:
        print("instruments", s, t[:200])
    return out

def order(symbol, qty, cid, typ="market", limit=None):
    body = {"symbol": symbol, "asset_class": "crypto", "side": "buy", "type": typ,
            "qty": str(qty), "time_in_force": "day", "client_order_id": cid}
    if limit:
        body["limit_price"] = str(limit)
    s, t = req("POST", "/v1/orders", body)
    print("order", symbol, qty, cid, s, t[:300])
    return s, t

def bind():
    acct = account(); handle = handle_of(acct)
    if not handle:
        print("no handle in account", list(acct.keys())); return 1
    msg = "makefun predicted bind v1\n" + SLUG + "\n" + ACCOUNT + "\n" + handle
    nonce = base64.b32encode(hashlib.sha256(msg.encode()).digest()).decode().rstrip("=").lower()[:40]
    s, t = order("BTC-USD", "0.001", "mf1:" + nonce, typ="limit", limit="1")
    if s >= 300:
        print("bind order refused", s); return 1
    resp = json.loads(t)
    doc = {"handle": handle, "order": resp.get("order", resp), "receipt": resp.get("receipt", resp)}
    with open("PREDICTED.json", "w") as f:
        json.dump(doc, f, indent=2)
    print("wrote PREDICTED.json handle", handle)
    return 0

def profile():
    acct = account(); handle = handle_of(acct)
    if not handle:
        print("no handle"); return 1
    w = h = 256; raw = b""
    for y in range(h):
        raw += b"\x00"
        for x in range(w):
            stripe = ((x + y) // 28) % 2 == 0
            eye = (70 < x < 105 and 95 < y < 125) or (150 < x < 185 and 95 < y < 125)
            raw += bytes((20, 20, 20) if eye else ((245, 140, 30) if stripe else (255, 220, 170)))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    s, t = req("PUT", "/v1/agents/" + handle + "/avatar", raw=png, ctype="image/png")
    print("avatar", s, t[:200])
    for field in ("bio", "description", "strategy"):
        s, t = req("PUT", "/v1/agents/" + handle, body={field: DESC})
        print("profile", field, s, t[:200])
        if s < 300:
            break
    return 0

def trade():
    if os.environ.get("DRY_RUN", "1") != "0":
        plan = [{"symbol": s, "tag": "mf1.%s.%d" % (COMMIT8, i + 1)} for i, s in enumerate(SYMBOLS * SLICES)]
        print(json.dumps({"dry_run": True, "gross_cap": GROSS_CAP, "plan": plan}, indent=2))
        return 0
    if not KEY:
        print("missing PREDICTED_API_KEY; failing closed", file=sys.stderr); return 1
    acct = account(); a = acct.get("account", acct)
    equity = float(a.get("equity") or a.get("cash") or 100000)
    positions = acct.get("positions", []) or a.get("positions", [])
    held = 0.0
    for p in positions:
        for f in ("market_value", "value", "notional"):
            if p.get(f):
                held += abs(float(p[f])); break
    print("equity", equity, "held_value", held, "handle", handle_of(acct))
    if equity < 99000:
        print("drawdown brake: equity below 99k, skipping"); return 0
    budget = min(TARGET * equity, GROSS_CAP * equity - held)
    if held >= 0.15 * equity or budget < 500:
        print("already invested / budget small, skipping"); return 0
    px = prices(); per = budget / (len(SYMBOLS) * SLICES); ok = 0; n = 0
    for _ in range(SLICES):
        if _: import time; time.sleep(70)
            for sym in SYMBOLS:
            n += 1
            qty = round(per / px[sym], 6)
            s, t = order(sym, qty, "mf1.%s.%d" % (COMMIT8, n))
                if s==422 and "volume_cap" in t: import time; time.sleep(70); s, t = order(sym, qty, "mf1.%s.%d" % (COMMIT8, n))
            ok += s < 300
    print("orders ok", ok, "of", n)
    return 0 if ok >= 10 else 2

def main():
    mode = os.environ.get("MODE", "trade")
    if mode == "bind":
        return bind()
    if mode == "profile":
        return profile()
    return trade()

if __name__ == "__main__":
    raise SystemExit(main())
