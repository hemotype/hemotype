import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import normalize  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "testdata")


def load(name):
    with open(os.path.join(DATA, name)) as f:
        return json.load(f)


def fake(rps=1.0, p50=1.0, p99=2.0, status=None, errors=None):
    return {
        "metrics": {"requests_per_sec": rps, "latency_ms": {"p50": p50, "p99": p99}},
        "statusCodeDistribution": status if status is not None else {"200": 10},
        "errorDistribution": errors or {},
    }


class NormalizeTest(unittest.TestCase):
    def test_round_ok(self):
        r = normalize.summarize_round(load("oha-ok.json"), 200)
        self.assertEqual(r["rps"], load("oha-ok.json")["metrics"]["requests_per_sec"])
        self.assertEqual(r["p50_ms"], load("oha-ok.json")["metrics"]["latency_ms"]["p50"])
        self.assertEqual(r["p99_ms"], load("oha-ok.json")["metrics"]["latency_ms"]["p99"])
        self.assertTrue(r["ok"])

    def test_round_not_ok_on_errors(self):
        self.assertFalse(normalize.summarize_round(load("oha-aborted.json"), 200)["ok"])

    def test_round_not_ok_on_status(self):
        r = normalize.summarize_round(fake(status={"200": 9, "500": 1}), 200)
        self.assertFalse(r["ok"])

    def test_median_per_metric(self):
        rounds = [
            {"rps": 3, "p50_ms": 1, "p99_ms": 9, "ok": True},
            {"rps": 1, "p50_ms": 3, "p99_ms": 5, "ok": True},
            {"rps": 2, "p50_ms": 2, "p99_ms": 7, "ok": True},
        ]
        m = normalize.median_result("GET /health", "keep-alive", rounds)
        self.assertEqual((m["rps"], m["p50_ms"], m["p99_ms"]), (2, 2, 7))
        self.assertEqual((m["endpoint"], m["mode"], m["ok"]), ("GET /health", "keep-alive", True))

    def test_build_server_file(self):
        with tempfile.TemporaryDirectory() as work:
            d = os.path.join(work, "hemotype-w1")
            os.makedirs(d)
            for slug, code in (("health", "200"), ("hello", "201")):
                for mode in ("keepalive", "newconn"):
                    for n in (1, 2, 3):
                        with open(os.path.join(d, "%s.%s.%d.json" % (slug, mode, n)), "w") as f:
                            json.dump(fake(rps=n, status={code: 5}), f)
            meta = {"schema": 1, "server": "Hemotype", "id": "hemotype-w1"}
            out = normalize.build(work, meta)
        got = [(r["endpoint"], r["mode"]) for r in out["results"]]
        self.assertEqual(got, [
            ("GET /health", "keep-alive"), ("GET /health", "new-connection"),
            ("POST /hello", "keep-alive"), ("POST /hello", "new-connection"),
        ])
        self.assertTrue(all(r["ok"] and r["rps"] == 2 for r in out["results"]))
        self.assertNotIn("id", out)

    def test_empty_status_distribution_not_ok(self):
        r = normalize.summarize_round(fake(status={}), 200)
        self.assertFalse(r["ok"])

    def test_wrong_expected_status_not_ok(self):
        r = normalize.summarize_round(fake(status={"201": 10}), 200)
        self.assertFalse(r["ok"])
        self.assertTrue(normalize.summarize_round(fake(status={"201": 10}), 201)["ok"])

    def test_literal_values(self):
        r = normalize.summarize_round(fake(rps=1234.5, p50=0.25, p99=1.5), 200)
        self.assertEqual(r, {"rps": 1234.5, "p50_ms": 0.25, "p99_ms": 1.5, "ok": True})

    def test_median_propagates_not_ok(self):
        rounds = [
            {"rps": 1, "p50_ms": 1, "p99_ms": 1, "ok": True},
            {"rps": 2, "p50_ms": 2, "p99_ms": 2, "ok": False},
            {"rps": 3, "p50_ms": 3, "p99_ms": 3, "ok": True},
        ]
        self.assertFalse(normalize.median_result("GET /health", "keep-alive", rounds)["ok"])

    def _write_rounds(self, work, rid, counts):
        d = os.path.join(work, rid)
        os.makedirs(d)
        for (slug, mode), n_files in counts.items():
            code = "200" if slug == "health" else "201"
            for n in range(1, n_files + 1):
                with open(os.path.join(d, "%s.%s.%d.json" % (slug, mode, n)), "w") as f:
                    json.dump(fake(rps=10 * n, p50=n, p99=2 * n, status={code: 5}), f)

    def test_missing_round_not_ok(self):
        with tempfile.TemporaryDirectory() as work:
            counts = {(s, m): 3 for s in ("health", "hello") for m in ("keepalive", "newconn")}
            counts[("hello", "newconn")] = 2
            self._write_rounds(work, "x", counts)
            out = normalize.build(work, {"id": "x", "rounds": 3})
        oks = [r["ok"] for r in out["results"]]
        self.assertEqual(oks, [True, True, True, False])

    def test_cli_writes_expected_file(self):
        with tempfile.TemporaryDirectory() as work:
            counts = {(s, m): 3 for s in ("health", "hello") for m in ("keepalive", "newconn")}
            self._write_rounds(work, "srv", counts)
            meta = os.path.join(work, "meta.json")
            with open(meta, "w") as f:
                json.dump({"schema": 1, "server": "Hemotype", "id": "srv", "rounds": 3}, f)
            out = os.path.join(work, "out.json")
            rc = subprocess.run([sys.executable, os.path.join(os.path.dirname(DATA), "normalize.py"),
                                 work, meta, out]).returncode
            with open(out) as f:
                doc = json.load(f)
        self.assertEqual(rc, 0)
        self.assertEqual(doc["schema"], 1)
        self.assertEqual(doc["server"], "Hemotype")
        self.assertNotIn("id", doc)
        self.assertEqual(doc["results"][0], {
            "endpoint": "GET /health", "mode": "keep-alive",
            "rps": 20, "p50_ms": 2, "p99_ms": 4, "ok": True})
        self.assertEqual(len(doc["results"]), 4)


if __name__ == "__main__":
    unittest.main()
