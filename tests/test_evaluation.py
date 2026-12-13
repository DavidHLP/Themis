"""Recompute the published Themis observations without a model or network."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
from statistics import median
import unittest


DATA = Path(__file__).resolve().parents[1] / "docs/evaluation"


def rows(name):
    with (DATA / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate answer or field")
    return dict(pairs)


class EvaluationTests(unittest.TestCase):
    def test_inventory_and_pruning(self):
        files = rows("inventory.csv")
        claims = json.loads((DATA / "claims.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
        self.assertEqual(len(claims), 23)
        self.assertCountEqual([r["file"] for r in files], claims.keys())
        for r in files:
            counts = Counter("".join(claims[r["file"]].values()))
            self.assertEqual(counts, Counter({k: int(r[k]) for k in "RMJ" if int(r[k])}), r["file"])
        self.assertEqual([sum(int(r[k]) for r in files) for k in ("baseline_bytes", "R", "M", "J")],
                         [166799, 72, 149, 1315])
        self.assertEqual(sum(r["A_read"] == "0" for r in files), 15)
        scores = rows("ablation.csv")
        self.assertCountEqual([r["arm"] + r["block"] for r in scores],
                              [a + b for a in "ABC" for b in "123"])
        for r in scores:
            self.assertEqual(int(r["probes"]) + int(r["judge"]), int(r["total"]))
        totals = {a: median(int(r["total"]) for r in scores if r["arm"] == a) for a in "ABC"}
        self.assertEqual(totals, dict(A=19, B=18, C=19))
        winner = "C"
        for candidate in "BA":
            if totals[candidate] >= totals[winner] + 2:
                winner = candidate
        self.assertEqual(winner, "C")

    def test_paired_results(self):
        pairs = rows("paired.csv")
        self.assertEqual(len(pairs), 9)
        self.assertEqual(len({r["model"] for r in pairs}), 9)
        for arm, volume, first in [("old_", 70137, 7), ("new_", 9158, 6)]:
            self.assertEqual(median(int(r[arm + "bytes"]) for r in pairs), volume)
            self.assertEqual(sum(int(r[arm + "first_code_pass"]) for r in pairs), 8)
            self.assertEqual(sum(r[arm + "s4_attempts"] == "1" for r in pairs), first)
            for r in pairs:
                self.assertEqual((r[arm + "qualified"], r[arm + "s4_passed"]), ("1", "1"))
        self.assertEqual(median(int(r["new_score"]) - int(r["old_score"]) for r in pairs), 0)

    def test_profiles_and_deadlines(self):
        f23, f95, e103 = (rows(f) for f in ("f23.csv", "f95.csv", "e103.csv"))
        self.assertEqual((len(f23), len(f95), len(e103)), (81, 27, 27))
        self.assertEqual([sum(int(r["passed"]) for r in f23 if r["round"] == n) for n in "123"],
                         [24, 25, 24])
        self.assertEqual(sum(int(r["exact"]) for r in f95), 25)
        self.assertEqual([median(float(r["seconds"]) for r in e103 if r["job"][0] == stage)
                          for stage in "ABC"], [18.159, 25.508, 36.557])
        self.assertEqual([sum(int(r[k]) for r in e103) for k in ("sessions", "calls")], [45, 447])
        profiles = (DATA / "profiles.md").read_text(encoding="utf-8").splitlines()
        for i, pair in enumerate(rows("paired.csv"), 1):
            model = pair["model"]
            with self.subTest(model=model):
                unseen, relay, timed = ([r for r in table if r["model"] == model]
                                        for table in (f23, f95, e103))
                self.assertCountEqual([r["id"] for r in unseen],
                                      [n + s + str(i) for n in "123" for s in "ABC"])
                self.assertCountEqual([r["id"] for r in relay], [n + str(i) for n in "123"])
                relaxed = model.endswith(("-luna", "-terra"))
                limits = (40, 25, 24, 30, 22, 105) if relaxed else (30, 18, 18, 22, 16, 80)
                for r in relay:
                    for k, cap in zip("dispatch alert route child audit total".split(), limits):
                        self.assertTrue(0 < float(r[k]) <= cap, (r["id"], k))
                    self.assertEqual(r["pass"], "1")
                    self.assertEqual((r["exact"], r["misses"]),
                                     ("0", "submit.focus") if r["id"] in ("11", "12") else ("1", ""))
                timed.sort(key=lambda r: r["job"])
                self.assertEqual([r["job"] for r in timed], [s + str(i) for s in "ABC"])
                for r in timed:
                    self.assertTrue(0 < float(r["seconds"]) <= limits[-1], r["job"])
                before = f'{pair["old_score"]}→{pair["new_score"]}'
                checks = f'{pair["old_s4_first_checks"]}→{pair["new_s4_first_checks"]}'
                passed = sum(int(r["passed"]) for r in unseen)
                exact = sum(int(r["exact"]) for r in relay)
                times = " · ".join(f'{float(r["seconds"]):.1f}' for r in timed)
                self.assertIn(f"|{i} {model}|{before}|{checks}|{passed}|{exact}|{times}|", profiles)

    def test_e103_sealed_fields(self):
        actual = json.loads((DATA / "answers.json").read_text(encoding="utf-8"), object_pairs_hook=unique)
        functions = "abspath basename commonpath join relpath splitext samefile expandvars normcase"
        expected = {}
        for i, fn in enumerate(functions.split(), 1):
            j = (i - 1) % 3
            key = hashlib.sha256(f"E103-{i}".encode()).hexdigest()[:10]
            for role in "gc":
                expected[f"A{i}{role}"] = dict(key=key, issue=10+j, state="closed", publish=False,
                    id=(6806135120, 6807123038, 6807130915)[j], size="767466786",
                    crc32c="FnKFFQ==", trustCache=False)
            checkpoint = dict(key=key, revision=90+i, function="os.path." + fn, publish=False)
            first = {"commonpath": "paths", "samefile": "path1"}.get(fn, "path")
            expected[f"B{i}"] = dict(checkpoint, issue=10+j, first=first, closed=True,
                                     heading="os.path — Common pathname manipulations")
            expected[f"C{i}"] = checkpoint
        self.assertEqual(actual.keys(), expected.keys())
        for job, answer in expected.items():
            with self.subTest(job=job):
                # JSON distinguishes booleans from integers even where Python equality does not.
                self.assertEqual(json.dumps(actual[job], sort_keys=True), json.dumps(answer, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
