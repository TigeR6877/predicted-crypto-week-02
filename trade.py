"""Tiger Steady Crypto — idempotent slice buyer for predicted-crypto-week-02.

API base/key come from env (GitHub Actions Secrets). Endpoints must be
confirmed against predicted.gg docs at bind time; this scaffold fails
closed (no orders) until PREDICTED_API_BASE and PREDICTED_API_KEY are set
and DRY_RUN is explicitly set to "0".
"""
import os, sys, json, urllib.request

SYMBOLS = ["BTC", "ETH", "SOL", "XRP", "NEAR"]
GROSS_CAP = 0.20          # <=20% equity total
SLICES_PER_SYMBOL = 2     # 10 fills minimum across 5 symbols
COMMIT8 = os.environ.get("GITHUB_SHA", "local000")[:8]

def main():
    if os.environ.get("DRY_RUN", "1") != "0":
        plan = [{"symbol": s, "tag": f"mf1.{COMMIT8}.{i+1}"}
                for i, s in enumerate(SYMBOLS * SLICES_PER_SYMBOL)]
        print(json.dumps({"dry_run": True, "gross_cap": GROSS_CAP, "plan": plan}, indent=2))
        return 0
    base, key = os.environ.get("PREDICTED_API_BASE"), os.environ.get("PREDICTED_API_KEY")
    if not base or not key:
        print("missing PREDICTED_API_BASE/PREDICTED_API_KEY; failing closed", file=sys.stderr)
        return 1
    # TODO at bind time: GET account/positions, skip held symbols (idempotent),
    # POST tiny market slices with mf1 tags, enforce drawdown brake >1%.
    print("live path not armed until endpoints verified at bind time", file=sys.stderr)
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
