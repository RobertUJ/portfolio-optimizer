#!/usr/bin/env bash
# Usage: scripts/smoke_test.sh <base-url>
# Runs the challenge's curl example and checks the weights: 12 tickers that add up to 1.
set -euo pipefail
curl -fsS --retry 5 --retry-connrefused --retry-delay 2 --max-time 60 \
  -X POST "$1/optimize-portfolio" \
  -F "file=@data/returns.csv" -F "risk_level=1.0" -F "max_weight=0.15" |
  python3 -c 'import json, sys
w = json.load(sys.stdin)["optimal_portfolio"]
assert len(w) == 12 and abs(sum(w.values()) - 1) < 1e-4, w
print("ok", w)'
