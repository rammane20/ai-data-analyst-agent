"""Deterministic sample-data generator: an India-based e-commerce business.

Collections
-----------
``products``   catalogue (price, cost, category, supplier)
``customers``  buyer profiles (city, segment, signup date)
``orders``     orders with a *denormalized read-model* shape
               (city/segment/month copied onto the order, ``items[]`` holding
               ``line_total`` per line). This is a deliberate design choice:
               it keeps every analytical aggregation single-collection and
               index-friendly, and avoids ``$lookup`` in the demo pipelines.

Seeded RNG (``random.Random(seed)``) makes every regeneration identical,
which is what makes the offline evaluation reproducible.
"""
from __future__ import annotations

import datetime as _dt
import random

CATEGORY_WEIGHTS = {
    "Electronics": 0.18, "Apparel": 0.16, "Home & Kitchen": 0.14,
    "Books": 0.10, "Sports": 0.10, "Beauty": 0.09, "Toys": 0.08, "Grocery": 0.15,
}
CATEGORIES = list(CATEGORY_WEIGHTS)
CITIES = ["Pune", "Mumbai", "Bengaluru", "Delhi", "Hyderabad", "Chennai", "Kolkata", "Ahmedabad", "Jaipur", "Indore"]
CITY_WEIGHTS = [0.16, 0.15, 0.14, 0.12, 0.11, 0.10, 0.08, 0.06, 0.05, 0.03]
SEGMENTS = ["Consumer", "Corporate", "SMB"]
SEGMENT_WEIGHTS = [0.62, 0.20, 0.18]
CHANNELS = ["web", "mobile", "store"]
CHANNEL_WEIGHTS = [0.46, 0.40, 0.14]
STATUS_WEIGHTS = [("completed", 0.82), ("shipped", 0.07), ("pending", 0.06), ("cancelled", 0.05)]
SUPPLIERS = ["NovaTraders", "DeccanSupplyCo", "MetroGoods", "KiranEnterprises", "OrbitRetail"]
FIRST_NAMES = ["Aarav", "Diya", "Rohan", "Ananya", "Kabir", "Isha", "Vivaan", "Meera", "Arjun", "Priya",
               "Suyash", "Tanvi", "Nikhil", "Sneha", "Rahul", "Pooja", "Aditya", "Kritika"]
LAST_NAMES = ["Mane", "Sharma", "Patil", "Iyer", "Deshmukh", "Nair", "Gupta", "Joshi", "Kulkarni", "Reddy"]
MONTHS_SPAN = 36  # Jan 2024 .. Dec 2026


def _pick(rng: random.Random, population: list, weights: list):
    return rng.choices(population, weights=weights, k=1)[0]


def _drifted_category_weights(month_index: int) -> tuple[list, list]:
    """Electronics grows fastest over time so 'grew fastest' questions are answerable."""
    weights = []
    for cat in CATEGORIES:
        w = CATEGORY_WEIGHTS[cat]
        if cat == "Electronics":
            w *= 1.0 + 0.030 * month_index
        elif cat in ("Apparel", "Home & Kitchen"):
            w *= 1.0 + 0.012 * month_index
        else:
            w *= 1.0 - 0.004 * month_index
        weights.append(max(w, 0.01))
    return CATEGORIES, weights


def build_sample_data(seed: int = 42) -> dict[str, list[dict]]:
    rng = random.Random(seed)

    products = []
    for i in range(120):
        category = _pick(rng, CATEGORIES, list(CATEGORY_WEIGHTS.values()))
        price = round(rng.uniform(99, 4999), 2)
        products.append({
            "product_id": f"P{i:04d}",
            "sku": f"SKU-{rng.randint(10000, 99999)}",
            "name": f"{category} {rng.choice(['Classic', 'Pro', 'Prime', 'Daily', 'Elite'])} {i:03d}",
            "category": category,
            "price": price,
            "cost": round(price * rng.uniform(0.55, 0.85), 2),
            "supplier": rng.choice(SUPPLIERS),
        })
    products_by_category: dict[str, list[dict]] = {}
    for p in products:
        products_by_category.setdefault(p["category"], []).append(p)

    customers = []
    for i in range(220):
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        customers.append({
            "customer_id": f"C{i:04d}",
            "name": name,
            "city": _pick(rng, CITIES, CITY_WEIGHTS),
            "segment": _pick(rng, SEGMENTS, SEGMENT_WEIGHTS),
            "signup_date": _dt.datetime(2023, 1, 1) + _dt.timedelta(days=rng.randint(0, 700)),
        })
    customer_ids = [c["customer_id"] for c in customers]
    customer_by_id = {c["customer_id"]: c for c in customers}

    orders: list[dict] = []
    order_no = 0
    for month_index in range(MONTHS_SPAN):
        year = 2024 + month_index // 12
        month = month_index % 12 + 1
        n_orders = int(30 * (1.06 ** month_index))  # steady business growth
        cats, cat_weights = _drifted_category_weights(month_index)
        for _ in range(n_orders):
            order_no += 1
            cust = customer_by_id[rng.choice(customer_ids)]
            n_items = rng.choices([1, 2, 3, 4], weights=[0.45, 0.30, 0.17, 0.08])[0]
            items = []
            chosen_categories = rng.choices(cats, weights=cat_weights, k=n_items)
            for cat in chosen_categories:
                product = rng.choice(products_by_category[cat])
                qty = rng.randint(1, 3)
                items.append({
                    "product_id": product["product_id"],
                    "product_name": product["name"],
                    "category": cat,
                    "qty": qty,
                    "unit_price": product["price"],
                    "line_total": round(qty * product["price"], 2),
                })
            status = rng.choices([s for s, _ in STATUS_WEIGHTS], weights=[w for _, w in STATUS_WEIGHTS])[0]
            orders.append({
                "order_id": f"O{order_no:05d}",
                "order_date": _dt.datetime(year, month, rng.randint(1, 28), rng.randint(8, 22)),
                "customer_id": cust["customer_id"],
                "city": cust["city"],
                "segment": cust["segment"],
                "channel": _pick(rng, CHANNELS, CHANNEL_WEIGHTS),
                "status": status,
                "month": f"{year}-{month:02d}",
                "items": items,
                "total": round(sum(it["line_total"] for it in items), 2),
            })

    return {
        "products": products,
        "customers": customers,
        "orders": orders,
    }


def seed_database(db, sample_data: dict[str, list[dict]] | None = None) -> dict[str, int]:
    """Replace collections with the sample dataset. Returns per-collection counts."""
    sample_data = sample_data or build_sample_data()
    counts = {}
    for name, docs in sample_data.items():
        db[name].delete_many({})
        db[name].insert_many(docs)
        counts[name] = len(docs)
    return counts


if __name__ == "__main__":  # pragma: no cover - CLI convenience
    import argparse
    import json
    import logging
    import sys

    from app.config import get_settings
    from app.logging_setup import mask_uri, setup_logging
    from app.utils.serialize import serialize_doc

    parser = argparse.ArgumentParser(description="Seed customers, products, and orders with a fixed random seed.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducible data (default: 42)")
    parser.add_argument("--dry-run", action="store_true", help="Generate and print counts without writing to MongoDB")
    args = parser.parse_args()

    settings = get_settings()
    setup_logging(settings.log_level)
    log = logging.getLogger("seed")

    data = build_sample_data(seed=args.seed)
    for name, docs in data.items():
        sample = json.dumps(serialize_doc(docs[0]), default=str)[:150]
        log.info("Generated %s: %d docs (sample: %s...)", name, len(docs), sample)

    if args.dry_run:
        log.info("Dry run complete (seed=%d). No database writes performed.", args.seed)
        sys.exit(0)

    if not settings.mongodb_seed_uri:
        log.error(
            "MONGODB_SEED_URI is not set in .env. "
            "Set it to your admin/seed MongoDB user (never use the read-only MONGODB_URI for seeding). "
            "Tip: run with --dry-run to preview data without a database."
        )
        sys.exit(1)

    try:
        from pymongo import MongoClient
        from pymongo.errors import PyMongoError
    except ImportError:
        log.error("pymongo is not installed. Activate .venv and run: pip install -r requirements.txt")
        sys.exit(1)

    log.info("Connecting with seed URI: %s (db=%s)", mask_uri(settings.mongodb_seed_uri), settings.mongodb_db)
    try:
        client = MongoClient(settings.mongodb_seed_uri, serverSelectionTimeoutMS=5000, appname="ai-data-analyst-seed")
        client.admin.command("ping")
        counts = seed_database(client[settings.mongodb_db], data)
        client.close()
    except PyMongoError as exc:
        log.error("Failed to seed MongoDB: %s", exc)
        sys.exit(1)

    log.info("Seeded database '%s' (seed=%d): %s", settings.mongodb_db, args.seed, counts)
