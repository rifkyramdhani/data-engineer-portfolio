"""Clean the raw files independently and compare the result with expected/."""
import csv
import json
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generate import PAYMENTS, generate


def read_csv(root, pattern):
    for path in sorted(root.glob(pattern)):
        with path.open(encoding="utf-8", newline="") as f:
            yield from csv.DictReader(f)


def read_jsonl(root, pattern):
    for path in sorted(root.glob(pattern)):
        with path.open(encoding="utf-8") as f:
            yield from map(json.loads, f)


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class GenerateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.out = Path(cls.tmp.name) / "a"
        cls.args = dict(start=date(2025, 12, 8), days=7, orders_per_day=400, customers=500)
        cls.manifest = generate(cls.out, seed=7, **cls.args)
        cls.raw, cls.expected = cls.out / "raw", cls.out / "expected"
        cls.order_rows = list(read_csv(cls.raw, "orders/*/*.csv"))
        cls.orders = {r["order_id"]: r for r in cls.order_rows}
        cls.event_rows = list(read_jsonl(cls.raw, "delivery_events/*/*.jsonl"))
        cls.events = {e["event_id"]: e for e in cls.event_rows}
        cls.items = list(read_csv(cls.raw, "order_items/*/*.csv"))
        cls.payments = list(read_jsonl(cls.raw, "payments/*/*.jsonl"))
        cls.delivered = {e["order_id"]: e for e in cls.events.values() if e["status"] == "DELIVERED"}

    def test_store_answers_can_be_rebuilt_from_raw(self):
        stats = defaultdict(Counter)
        for oid, event in self.delivered.items():
            o = self.orders[oid]
            seconds = int((datetime.fromisoformat(event["event_time"])
                           - datetime.fromisoformat(o["ordered_at"])).total_seconds())
            stats[o["store_id"]].update(n=1, revenue=int(o["subtotal"]) - int(o["discount"]), seconds=seconds,
                                        late=int(seconds > int(o["promised_minutes"]) * 60))
        revenue = {r["store_id"]: (int(r["total_orders"]), int(r["total_revenue"]))
                   for r in read_csv(self.expected, "revenue_by_store.csv")}
        delivery = {r["store_id"]: (int(r["late_orders"]), int(r["total_delivery_seconds"]))
                    for r in read_csv(self.expected, "delivery_performance.csv")}
        self.assertEqual(revenue, {s: (v["n"], v["revenue"]) for s, v in stats.items()})
        self.assertEqual(delivery, {s: (v["late"], v["seconds"]) for s, v in stats.items()})

    def test_peak_products_can_be_rebuilt_from_raw(self):
        stats = defaultdict(Counter)
        for i in self.items:
            hour = datetime.fromisoformat(self.orders[i["order_id"]]["ordered_at"]).hour
            if i["order_id"] in self.delivered and 18 <= hour <= 21:
                q = int(i["quantity"])
                stats[i["product_id"]].update(units=q, sales=q * int(i["unit_price"]))
        expected = {r["product_id"]: (int(r["units_sold"]), int(r["gross_sales"]))
                    for r in read_csv(self.expected, "peak_hour_products.csv")}
        self.assertEqual(expected, {p: (v["units"], v["sales"]) for p, v in stats.items()})

    def test_price_history_matches_snapshots_and_items(self):
        daily = {}
        for path in self.raw.glob("products/*/products.csv"):
            day = path.parent.name.split("=")[1]
            with path.open(encoding="utf-8") as f:
                daily.update({(r["product_id"], day): r["price"] for r in csv.DictReader(f)})
        history = list(read_csv(self.expected, "product_price_history.csv"))
        self.assertGreater(len(history), 40)
        for (pid, day), price in daily.items():
            match = [h["price"] for h in history if h["product_id"] == pid
                     and h["valid_from"] <= day and (not h["valid_to"] or day < h["valid_to"])]
            self.assertEqual(match, [price])
        for i in self.items:
            day = self.orders[i["order_id"]]["ordered_at"][:10]
            self.assertEqual(i["unit_price"], daily[i["product_id"], day])

    def test_amounts_and_keys_are_consistent(self):
        subtotals = Counter()
        for i in self.items:
            subtotals[i["order_id"]] += int(i["quantity"]) * int(i["unit_price"])
        self.assertEqual(subtotals, {k: int(o["subtotal"]) for k, o in self.orders.items()})
        self.assertEqual(len(self.payments), len(self.orders))
        for p in self.payments:
            o = self.orders[p["order_id"]]
            self.assertEqual(p["amount"], int(o["subtotal"]) - int(o["discount"]) + int(o["delivery_fee"]))
        customers = {c["customer_id"] for c in read_csv(self.raw, "customers.csv")}
        self.assertLessEqual({o["customer_id"] for o in self.orders.values()}, customers | {""})

    def test_injected_issues_match_manifest(self):
        late = sum(e["ingested_at"][:10] > e["event_time"][:10] for e in self.events.values())
        found = {
            "duplicate_orders": len(self.order_rows) - len(self.orders),
            "missing_customer_id": sum(not o["customer_id"] for o in self.orders.values()),
            "messy_payment_method": sum(p["payment_method"] not in PAYMENTS for p in self.payments),
            "duplicate_events": len(self.event_rows) - len(self.events),
            "late_events": late,
        }
        self.assertEqual(found, self.manifest["injected_issues"])
        self.assertTrue(all(found.values()), found)
        self.assertLessEqual({p["payment_method"].strip().upper() for p in self.payments}, set(PAYMENTS))

    def test_same_seed_gives_identical_files(self):
        base = Path(self.tmp.name)
        generate(base / "b", seed=7, **self.args)
        generate(base / "c", seed=8, **self.args)
        self.assertEqual(snapshot(self.out), snapshot(base / "b"))
        self.assertNotEqual(snapshot(self.out), snapshot(base / "c"))

    def test_refuses_to_overwrite_a_foreign_folder(self):
        folder = Path(self.tmp.name) / "mine"
        folder.mkdir()
        (folder / "notes.txt").write_text("keep")
        with self.assertRaises(SystemExit):
            generate(folder, seed=7, **self.args)
        self.assertTrue((folder / "notes.txt").exists())


if __name__ == "__main__":
    unittest.main()
