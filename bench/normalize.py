"""Turn oha round files into one schema 1 result file per server.

CLI: python3 bench/normalize.py <work-dir> <meta.json> <out.json>
meta.json holds every schema field except "results" (a group with fewer round files than "rounds" is not ok), plus "id" (the folder under <work-dir>).
Round files: <work-dir>/<id>/<slug>.<mode>.<n>.json, slug health (200) or hello (201),
mode keepalive or newconn.
"""
import glob
import json
import os
import statistics
import sys

ENDPOINTS = [("health", "GET /health", 200), ("hello", "POST /hello", 201)]
ERROR_TOLERANCE = 0.0005
MODES = [("keepalive", "keep-alive"), ("newconn", "new-connection")]


def summarize_round(oha, expect):
    """One oha JSON report to rps, p50_ms, p99_ms and ok (at most 0.05% errors, every status equals expect)."""
    m = oha["metrics"]
    codes = oha.get("statusCodeDistribution") or {}
    errors = sum((oha.get("errorDistribution") or {}).values())
    total = errors + sum(codes.values())
    # a few dropped connections are expected when the load generator itself is the limit: tolerate up to 0.05%
    ok = (errors <= total * ERROR_TOLERANCE
          and bool(codes) and all(str(k) == str(expect) for k in codes))
    return {
        "rps": float(m["requests_per_sec"]),
        "p50_ms": float(m["latency_ms"]["p50"]),
        "p99_ms": float(m["latency_ms"]["p99"]),
        "ok": ok,
    }


def median_result(endpoint, mode, rounds):
    """Median of each metric independently; ok only when every round is ok."""
    return {
        "endpoint": endpoint,
        "mode": mode,
        "rps": statistics.median(r["rps"] for r in rounds),
        "p50_ms": statistics.median(r["p50_ms"] for r in rounds),
        "p99_ms": statistics.median(r["p99_ms"] for r in rounds),
        "ok": all(r["ok"] for r in rounds),
    }


def build(work_dir, meta):
    """Schema 1 document for meta["id"]: meta (minus id) plus results in endpoint, then mode order."""
    doc = {k: v for k, v in meta.items() if k != "id"}
    folder = os.path.join(work_dir, meta["id"])
    results = []
    for slug, endpoint, expect in ENDPOINTS:
        for mode_slug, mode in MODES:
            rounds = []
            for path in sorted(glob.glob(os.path.join(folder, "%s.%s.*.json" % (slug, mode_slug)))):
                with open(path) as f:
                    rounds.append(summarize_round(json.load(f), expect))
            if rounds:
                result = median_result(endpoint, mode, rounds)
                if len(rounds) < int(meta.get("rounds", 0)):
                    result["ok"] = False
                results.append(result)
    doc["results"] = results
    return doc


def main(argv):
    if len(argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    with open(argv[2]) as f:
        meta = json.load(f)
    doc = build(argv[1], meta)
    with open(argv[3], "w") as f:
        json.dump(doc, f, indent=2)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
