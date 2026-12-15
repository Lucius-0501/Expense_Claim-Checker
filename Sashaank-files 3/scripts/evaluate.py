"""Decision accuracy for the baseline and the system, each in a scratch schema."""
import argparse
import csv
import json
from collections import Counter
from datetime import date

from app import config, db, service

parser = argparse.ArgumentParser()
parser.add_argument("split", choices=["dev", "test", "receipts", "receipts_bulk"])
args = parser.parse_args()
folder = config.ROOT / "data" / args.split
claims = [json.loads(x) for x in (folder / "claims.jsonl").read_text().splitlines()]
labels = {r["claim_id"]: r for r in csv.DictReader((folder / "labels.csv").open())}
rules = config.load_rules()


def run(mode):
    with db.connect() as conn:
        conn.execute("DROP SCHEMA IF EXISTS eval CASCADE; CREATE SCHEMA eval")
        conn.execute("SET search_path TO eval")
        db.apply_sql(conn, "schema.sql")
        db.apply_sql(conn, "indexes.sql")
        out = {}
        for item in claims:
            claim = dict(item)
            text = claim.pop("bill_text")
            for key in ("travel_start", "travel_end", "submitted_on"):
                claim[key] = date.fromisoformat(claim[key])
            out[claim["claim_id"]] = service.process(conn, claim, text, rules, mode)
        conn.execute("DROP SCHEMA eval CASCADE")
        conn.commit()
    return out


for name, mode in (("baseline", "strict"), ("system", "auto")):
    results = run(mode)
    right = sum(results[c]["decision"] == labels[c]["decision"] for c in labels)
    both = sum((results[c]["decision"], results[c]["rule"]) ==
               (labels[c]["decision"], labels[c]["rule"]) for c in labels)
    n = len(labels)
    needs = sum(r["decision"] == "needs_info" for r in results.values())
    readers = dict(Counter(r["reader"] for r in results.values()))
    print(f"{name:8} decision {right}/{n} ({right / n:.1%})  decision+rule {both}/{n}"
          f"  needs_info {needs}  readers {readers}")
    wrong = Counter((labels[c]["rule"], results[c]["rule"]) for c in labels
                    if results[c]["decision"] != labels[c]["decision"])
    if wrong:
        print("  errors (expected rule, got rule):", dict(wrong))
    with (config.ROOT / "eval" / f"{args.split}_{name}_predictions.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["claim_id", "decision", "rule"])
        writer.writerows([c, results[c]["decision"], results[c]["rule"]] for c in labels)
