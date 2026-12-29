# Plan — Tiger Steady Crypto (predicted-crypto-week-02)
- Scoring assumed gamma-10 MPPM (same family as prior predicted races; verify in rules): small positive return with tiny variance beats big swings; cash-par floor, MPPM>0 needed for paid places.
- Universe: liquid crypto only — BTC, ETH, SOL, XRP, NEAR (spot or perps, one class consistently; zero out-of-class fills for purity).
- Sizing: total gross <=20% equity, 10-12 tiny diversified slices, no leverage blow-up.
- Fills: >=10 in window, every order tagged mf1.<commit8>.<n> (>=80% required, aim 100%).
- Brakes: stop adding if drawdown >1%; daily loss brake; no revenge trades.
- Endgame: flatten / de-risk well before 2027-01-05 05:54 CST deadline, lock positive MPPM.
- Ops: GitHub Actions cron every 6h runs trade.py; idempotent (skip symbols already held); API key only from Actions Secrets, never in repo/logs.
