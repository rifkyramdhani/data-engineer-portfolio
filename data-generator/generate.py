"""Generate a synthetic Indonesian quick-commerce dataset (standard library only).

The raw files contain deliberate quality problems. The expected/ folder holds the
correct answers, computed before those problems are added, so every platform
pipeline can be checked against the same numbers.
"""
import argparse
import csv
import json
import random
import shutil
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

WIB = timezone(timedelta(hours=7))  # every store is in a WIB city

# store_id, name, city, area, relative demand, rider speed factor (>1 is slower)
STORES = [
    ("DS01", "Tebet Hub", "Jakarta", "Tebet", 1.5, 1.10),
    ("DS02", "Kemang Express", "Jakarta", "Kemang", 1.4, 1.20),
    ("DS03", "Kelapa Gading Central", "Jakarta", "Kelapa Gading", 1.3, 1.00),
    ("DS04", "Kebon Jeruk Store", "Jakarta", "Kebon Jeruk", 1.1, 1.05),
    ("DS05", "BSD Hub", "Tangerang Selatan", "BSD", 1.2, 0.90),
    ("DS06", "Margonda Express", "Depok", "Margonda", 1.0, 1.15),
    ("DS07", "Dago Hub", "Bandung", "Dago", 0.9, 1.05),
    ("DS08", "Buah Batu Store", "Bandung", "Buah Batu", 0.7, 0.95),
    ("DS09", "Gubeng Hub", "Surabaya", "Gubeng", 1.0, 0.90),
    ("DS10", "Darmo Central", "Surabaya", "Darmo", 0.8, 0.95),
    ("DS11", "Seturan Express", "Yogyakarta", "Seturan", 0.6, 0.85),
    ("DS12", "Medan Baru Hub", "Medan", "Medan Baru", 0.7, 1.00),
]

# name, category, starting price in rupiah, popularity
PRODUCTS = [
    ("Susu UHT 1L", "Dairy", 19500, 9), ("Yogurt Stroberi 200g", "Dairy", 12500, 4),
    ("Keju Cheddar 165g", "Dairy", 24500, 3), ("Telur Ayam 10 butir", "Dairy", 29000, 10),
    ("Roti Tawar", "Bakery", 17500, 8), ("Roti Sobek Cokelat", "Bakery", 18500, 5),
    ("Pisang Cavendish 1kg", "Fruits & Vegetables", 26000, 5),
    ("Bawang Merah 250g", "Fruits & Vegetables", 13500, 7),
    ("Bawang Putih 250g", "Fruits & Vegetables", 11500, 6),
    ("Cabai Rawit 100g", "Fruits & Vegetables", 9500, 7),
    ("Tomat 500g", "Fruits & Vegetables", 9000, 5),
    ("Bayam 1 ikat", "Fruits & Vegetables", 5000, 5),
    ("Beras Premium 5kg", "Staples", 77000, 6), ("Minyak Goreng 2L", "Staples", 38500, 8),
    ("Gula Pasir 1kg", "Staples", 18500, 7), ("Tepung Terigu 1kg", "Staples", 13000, 4),
    ("Kecap Manis 520ml", "Staples", 23500, 4), ("Garam 250g", "Staples", 4000, 3),
    ("Mi Instan Goreng 5pk", "Instant Food", 16000, 12),
    ("Mi Instan Kuah 5pk", "Instant Food", 15500, 9),
    ("Sarden Kaleng 155g", "Instant Food", 13000, 3), ("Bubur Instan 4pk", "Instant Food", 14000, 2),
    ("Air Mineral 1.5L", "Beverages", 6500, 11), ("Teh Botol 350ml", "Beverages", 5000, 8),
    ("Kopi Sachet 10pk", "Beverages", 16500, 8), ("Kopi Susu Botol 250ml", "Beverages", 11000, 6),
    ("Teh Celup 25pk", "Beverages", 8500, 4), ("Minuman Isotonik 500ml", "Beverages", 7500, 5),
    ("Keripik Singkong 150g", "Snacks", 12000, 7), ("Kerupuk Udang 200g", "Snacks", 15000, 4),
    ("Cokelat Batang 60g", "Snacks", 14500, 6), ("Biskuit Kelapa 300g", "Snacks", 11500, 5),
    ("Es Krim Vanila 350ml", "Snacks", 27500, 5), ("Kacang Panggang 200g", "Snacks", 18000, 3),
    ("Sabun Mandi Cair 400ml", "Personal Care", 24500, 4),
    ("Sampo 170ml", "Personal Care", 26500, 4), ("Pasta Gigi 190g", "Personal Care", 15500, 4),
    ("Deterjen Cair 750ml", "Household", 19500, 4),
    ("Sabun Cuci Piring 650ml", "Household", 14500, 5), ("Tisu Wajah 250 lembar", "Household", 13500, 7),
]

FIRST = ("Adi Agus Ayu Bayu Budi Citra Dewi Dian Eka Fajar Fitri Gita Hadi Indah Joko Kartika "
         "Lestari Made Maya Nadia Nur Putri Rizal Sari Sinta Tono Wahyu Wulan Yudi Yuni").split()
LAST = ("Anggraini Firmansyah Gunawan Hidayat Kurniawan Kusuma Lubis Maulana Nasution Nugroho "
        "Permata Pratama Purnama Rahayu Ramadhan Santoso Saputra Setiawan Siregar Wibowo Wijaya").split()

PAYMENTS = {"QRIS": 34, "GOPAY": 18, "OVO": 11, "SHOPEEPAY": 12, "VIRTUAL_ACCOUNT": 13, "COD": 12}
# Relative demand for opening hours 06:00-22:59, peaking in the evening
HOURS = dict(zip(range(6, 23), [3, 5, 6, 5, 5, 7, 8, 6, 5, 5, 6, 8, 11, 13, 12, 9, 5]))
CAMPAIGNS = {(10, 10): 1.8, (11, 11): 2.2, (12, 12): 2.8}
PEAK_HOURS = range(18, 22)  # 18:00-21:59

ORDER_COLS = ["order_id", "customer_id", "store_id", "ordered_at", "promised_minutes",
              "subtotal", "discount", "delivery_fee"]
ITEM_COLS = ["order_id", "line_number", "product_id", "quantity", "unit_price"]
PRODUCT_COLS = ["product_id", "product_name", "category", "price"]


def demand(day):
    factor = CAMPAIGNS.get((day.month, day.day), 1.0)
    if day.weekday() >= 5:
        factor *= 1.2
    if day.day >= 25 or day.day <= 2:  # payday
        factor *= 1.15
    return factor


def write_csv(path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(cols)
        writer.writerows(rows)


def write_jsonl(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def price_changes(rng, start, days):
    """Return {product_id: [(valid_from, price), ...]} with zero to three changes each."""
    history = {}
    for i, (_, _, price, _) in enumerate(PRODUCTS, 1):
        versions = [(start, price)]
        count = min(rng.choice([0, 1, 1, 2, 3]), days - 1)
        for offset in sorted(rng.sample(range(1, days), count)):
            new_price = round(price * rng.uniform(0.92, 1.12) / 500) * 500
            if new_price != price:
                price = new_price
                versions.append((start + timedelta(days=offset), price))
        history[f"P{i:03d}"] = versions
    return history


def messy_payment(rng, method):
    return rng.choice([method.lower(), method.title(), f" {method}", f"{method.lower()}  "])


def delivery_events(rng, order_id, store, ordered, promised, cancelled):
    def event(status, at):
        return {"event_id": f"{order_id}-{status}", "order_id": order_id, "store_id": store[0],
                "status": status, "event_time": at.isoformat()}

    events = [event("PLACED", ordered)]
    if cancelled:
        events.append(event("CANCELLED", ordered + timedelta(seconds=rng.randint(30, 480))))
        return events, None
    total = rng.gauss(promised * 0.7, promised * 0.18) * store[5]
    if ordered.hour in PEAK_HOURS:
        total *= 1.12
    seconds = int(max(total, 4) * 60)
    for status, share in (("PACKED", 0.3), ("PICKED_UP", 0.45), ("DELIVERED", 1)):
        events.append(event(status, ordered + timedelta(seconds=int(seconds * share))))
    return events, seconds


def generate(out, start, days, orders_per_day, customers, seed):
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        if not (out / "manifest.json").exists():
            raise SystemExit(f"{out} is not empty and was not created by this script; choose another --out")
        shutil.rmtree(out)

    rng = random.Random(seed)
    raw, expected = out / "raw", out / "expected"
    prices = price_changes(rng, start, days)
    product_ids = list(prices)
    popularity = [p[3] for p in PRODUCTS]

    write_csv(raw / "stores.csv", ["store_id", "store_name", "city", "area"], [s[:4] for s in STORES])
    customer_rows = []
    for i in range(1, customers + 1):
        signup = start - timedelta(days=rng.randint(1, 720))
        customer_rows.append((f"C{i:06d}", f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                              f"customer{i:06d}@example.com", signup.isoformat()))
    write_csv(raw / "customers.csv", ["customer_id", "customer_name", "email", "signup_date"], customer_rows)

    issues = Counter()
    issues.update(dict.fromkeys(["duplicate_orders", "missing_customer_id", "messy_payment_method",
                                 "duplicate_events", "late_events"], 0))
    totals = Counter()
    store_stats = defaultdict(Counter)
    product_stats = defaultdict(Counter)
    resent_orders = []                 # duplicates that land in the next day's file
    event_files = defaultdict(list)    # arrival date -> events
    sequence = 0

    for offset in range(days):
        day = start + timedelta(days=offset)
        today = {pid: [p for since, p in versions if since <= day][-1] for pid, versions in prices.items()}
        write_csv(raw / "products" / f"snapshot_date={day}" / "products.csv", PRODUCT_COLS,
                  [(pid, p[0], p[1], today[pid]) for pid, p in zip(product_ids, PRODUCTS)])

        count = max(1, round(orders_per_day * demand(day) * rng.uniform(0.93, 1.07)))
        times = sorted(datetime(day.year, day.month, day.day, h, rng.randrange(60), rng.randrange(60), tzinfo=WIB)
                       for h in rng.choices(list(HOURS), list(HOURS.values()), k=count))
        orders, items, payments = resent_orders, [], []
        resent_orders = []

        for ordered in times:
            sequence += 1
            order_id = f"ORD{sequence:08d}"
            store = rng.choices(STORES, [s[4] for s in STORES])[0]
            # Squaring skews orders towards a group of loyal customers
            customer = f"C{int(rng.random() ** 2 * customers) + 1:06d}"
            basket = dict.fromkeys(rng.choices(product_ids, popularity, k=rng.choice([1, 2, 2, 3, 3, 4, 5, 7])))
            lines = [(pid, rng.choice([1, 1, 1, 2, 2, 3]), today[pid]) for pid in basket]
            subtotal = sum(q * p for _, q, p in lines)
            promo = 0.35 if (day.month, day.day) in CAMPAIGNS else 0.12
            discount = min(subtotal // 10 // 100 * 100, 25000) if rng.random() < promo else 0
            fee = 0 if subtotal >= 100000 else rng.choice([5000, 7000, 9000])
            promised = rng.choice([10, 15, 15, 20])
            cancelled = rng.random() < 0.04
            method = rng.choices(list(PAYMENTS), list(PAYMENTS.values()))[0]

            events, seconds = delivery_events(rng, order_id, store, ordered, promised, cancelled)
            totals.update(orders=1, order_items=len(lines), payments=1, events=len(events))
            if seconds is None:
                totals["cancelled_orders"] += 1
            else:
                store_stats[store[0]].update(orders=1, revenue=subtotal - discount, seconds=seconds,
                                             late=int(seconds > promised * 60))
                if ordered.hour in PEAK_HOURS:
                    for pid, quantity, price in lines:
                        product_stats[pid].update(units=quantity, sales=quantity * price)

            # Quality problems are added from here on
            if rng.random() < 0.01:
                customer = ""
                issues["missing_customer_id"] += 1
            row = (order_id, customer, store[0], ordered.isoformat(), promised, subtotal, discount, fee)
            orders.append(row)
            if rng.random() < 0.015:
                rng.choice([orders, resent_orders]).append(row)
                issues["duplicate_orders"] += 1
            items += [(order_id, n, *line) for n, line in enumerate(lines, 1)]
            raw_method = method
            if rng.random() < 0.15:
                raw_method = messy_payment(rng, method)
                issues["messy_payment_method"] += 1
            payments.append({"payment_id": f"PAY{sequence:08d}", "order_id": order_id,
                             "payment_method": raw_method, "amount": subtotal - discount + fee,
                             "status": "REFUNDED" if cancelled else "PAID"})
            for event in events:
                happened = datetime.fromisoformat(event["event_time"])
                arrived = happened + timedelta(seconds=rng.randint(1, 20))
                if rng.random() < 0.02:
                    arrived = happened + timedelta(days=rng.randint(1, 3), seconds=rng.randint(0, 3600))
                    issues["late_events"] += 1
                copies = [arrived]
                if rng.random() < 0.01:
                    copies.append(arrived + timedelta(seconds=rng.randint(1, 60)))
                    issues["duplicate_events"] += 1
                for at in copies:
                    event_files[at.date()].append({**event, "ingested_at": at.isoformat()})

        write_csv(raw / "orders" / f"load_date={day}" / "orders.csv", ORDER_COLS, orders)
        write_csv(raw / "order_items" / f"load_date={day}" / "order_items.csv", ITEM_COLS, items)
        write_jsonl(raw / "payments" / f"load_date={day}" / "payments.jsonl", payments)
        # Events only ever arrive later than they happen, so this day's file is complete
        for ready in sorted(d for d in event_files if d <= day):
            write_events(raw, ready, event_files.pop(ready))

    last = start + timedelta(days=days)
    if resent_orders:
        write_csv(raw / "orders" / f"load_date={last}" / "orders.csv", ORDER_COLS, resent_orders)
    for ready in sorted(event_files):
        write_events(raw, ready, event_files[ready])

    write_expected(expected, prices, store_stats, product_stats)
    manifest = {"seed": seed, "start_date": str(start), "days": days, "orders_per_day": orders_per_day,
                "customers": customers, "unique_rows": dict(totals), "injected_issues": dict(issues)}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def write_events(raw, day, events):
    events.sort(key=lambda e: (e["ingested_at"], e["event_id"]))
    write_jsonl(raw / "delivery_events" / f"ingest_date={day}" / "events.jsonl", events)


def write_expected(folder, prices, stores, products):
    names = {s[0]: s[1] for s in STORES}
    info = {f"P{i:03d}": p for i, p in enumerate(PRODUCTS, 1)}
    write_csv(folder / "revenue_by_store.csv", ["store_id", "store_name", "total_orders", "total_revenue"],
              [(s, names[s], v["orders"], v["revenue"]) for s, v in sorted(stores.items())])
    write_csv(folder / "delivery_performance.csv",
              ["store_id", "store_name", "total_orders", "late_orders", "total_delivery_seconds"],
              [(s, names[s], v["orders"], v["late"], v["seconds"]) for s, v in sorted(stores.items())])
    write_csv(folder / "peak_hour_products.csv",
              ["product_id", "product_name", "category", "units_sold", "gross_sales"],
              [(p, info[p][0], info[p][1], v["units"], v["sales"]) for p, v in sorted(products.items())])
    rows = []
    for pid, versions in prices.items():
        for i, (since, price) in enumerate(versions):
            until = versions[i + 1][0] if i + 1 < len(versions) else ""
            rows.append((pid, price, since, until))
    write_csv(folder / "product_price_history.csv", ["product_id", "price", "valid_from", "valid_to"], rows)


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "output")
    parser.add_argument("--start", type=date.fromisoformat, default=date(2025, 10, 1))
    parser.add_argument("--days", type=positive, default=92)
    parser.add_argument("--orders-per-day", type=positive, default=3000)
    parser.add_argument("--customers", type=positive, default=20000)
    parser.add_argument("--seed", type=int, default=42)
    a = parser.parse_args()
    print(json.dumps(generate(a.out, a.start, a.days, a.orders_per_day, a.customers, a.seed), indent=2))


if __name__ == "__main__":
    main()
