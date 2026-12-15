"""Synthetic receipts as .txt, styled like common printed layouts. Names and numbers invented."""
import csv
import json
import random
import sys
from datetime import date, timedelta

from generate import HERE, scenarios

SHOPS = {"blue lantern cafe": "RESTAURANT LOTUS LEAF", "green bowl": "NEEM TREE KITCHEN",
         "spice orbit": "COPPER PAN FOOD COURT", "quickcab demo": "METRO DEMO CABS",
         "zipride demo": "SWIFTWAY DEMO TAXI", "hill stay demo": "PALM COURT DEMO INN",
         "harbour rooms demo": "LAKEVIEW DEMO LODGE", "raildesk demo": "DEMO RAIL TICKETING"}


def items_block(b, rng):
    if not b.get("items"):
        return []
    rows = ["ITEM            QTY    PRICE   AMOUNT"]
    for name, amount in b["items"]:
        dish = rng.choice(["Veg Meals", "Masala Dosa", "Fried Rice"]) if name == "Main" else \
            rng.choice(["Lime Soda", "Filter Coffee", "Butter Milk"])
        rows.append(f"{dish:<15}   1  {amount:7.2f}  {amount:7.2f}")
    subtotal = sum(a for _, a in b["items"])
    return rows + [f"Sub Total : {subtotal:.2f}", f"GST : {b['gst']:.2f}"]


def render(rng, b, style):
    shop = SHOPS[b["vendor"].lower()]
    day = b.get("date_text", date.fromisoformat(b["date"]).strftime(
        {"invoice": "%d/%m/%Y", "table": "%d-%m-%Y", "slip": "%d/%m/%Y"}[style]))
    total = None
    if b.get("total") is not None:
        total = b.get("total_text", f"{b['total']:.2f}")
    extra = [f"{label}: {b[key]}" for key, label in
             (("time", "Time"), ("nights", "Nights"), ("cls", "Class")) if b.get(key) is not None]
    head = [shop, "(DEMO-000000-X)", f"{rng.randrange(1, 90)}, Sample Road, Demo Nagar",
            "GSTIN: DEMO-NOT-REAL", "-" * 38]
    if style == "invoice":
        lines = head + ["TAX INVOICE", f"Invoice No : {b['no']}", f"Date : {day}", "Cashier : USER",
                        *extra, *items_block(b, rng)]
        if total:
            lines.append(f"Grand Total : Rs {total}")
    elif style == "table":
        lines = head + [f"Bill No: {b['no']}", f"Dated: {day}", f"Table : {rng.randrange(1, 30)}",
                        *extra, *items_block(b, rng), "=" * 38]
        if total:
            lines.append(f"TOTAL :     Rs. {total}")
        lines.append("*" * 38)
    else:
        lines = [shop, f"ST# {rng.randrange(1000, 9999)}  TE# {rng.randrange(1, 20)}",
                 f"Receipt No: {b['no']}", f"Date: {day}", *extra, *items_block(b, rng)]
        if total:
            lines.append(f"Total: {total}")
        lines.append("# THANK YOU #")
    return "\n".join(lines + b.get("extra", [])) + "\n"


def build(seed=31, count=60, name="receipts", start=date(2026, 3, 1), days=None):
    rng = random.Random(seed)
    out = HERE / name
    (out / "txt").mkdir(parents=True, exist_ok=True)
    claims, labels, order, group = [], [], [], 0
    while len(claims) < count:
        day = start + timedelta(group % days if days else group)
        if not order:
            order = list(range(len(scenarios(random.Random(0), day))))
            rng.shuffle(order)
        grade = rng.choice(["G1", "G2", "G3"])
        for bill, override, expected in scenarios(rng, day, grade)[order.pop()]():
            claim_id = f"rc-{len(claims):03d}"
            claim = {"claim_id": claim_id, "employee_id": f"E-rc-{group:03d}", "grade": grade,
                     "trip_purpose": "Client visit", "travel_start": day, "travel_end": day,
                     "submitted_on": day + timedelta(3), "prior_approval": False,
                     "category": bill["category"], **override}
            claim = {k: v.isoformat() if isinstance(v, date) else v for k, v in claim.items()}
            claim["bill_text"] = render(rng, bill, rng.choice(["invoice", "table", "slip"]))
            (out / "txt" / f"{claim_id}.txt").write_text(claim["bill_text"])
            claims.append(claim)
            labels.append({"claim_id": claim_id, "decision": expected[0], "rule": expected[1]})
        group += 1
    (out / "claims.jsonl").write_text("".join(json.dumps(c) + "\n" for c in claims))
    with (out / "labels.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, ["claim_id", "decision", "rule"])
        writer.writeheader()
        writer.writerows(labels)
    print(f"wrote {len(claims)} receipts to data/{name}")


if __name__ == "__main__":
    if sys.argv[1:] == ["huge"]:
        build(seed=83, count=100_000, name="receipts_huge", start=date(2024, 1, 1), days=700)
        sys.exit()
    build()
    build(seed=57, count=1000, name="receipts_bulk", start=date(2024, 1, 1))
