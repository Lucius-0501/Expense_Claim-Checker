"""Seeded synthetic data. Labels come from how each scenario is built, not from app/rules.py."""
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

from reportlab.pdfgen import canvas

HERE = Path(__file__).parent
VENDORS = {"meal": ["Blue Lantern Cafe", "Green Bowl", "Spice Orbit"],
           "cab": ["QuickCab Demo", "Zipride Demo"],
           "hotel": ["Hill Stay Demo", "Harbour Rooms Demo"],
           "train": ["RailDesk Demo"]}


def bill_text(rng, b, layout):
    """Four layouts. 'receipt' appears only in the test split."""
    d = date.fromisoformat(b["date"])
    day = {"plain": b["date"], "invoice": d.strftime("%d/%m/%Y"),
           "retail": d.strftime("%d-%m-%Y"), "receipt": d.strftime("%d %b %Y")}[layout]
    number, when, total_label = {
        "plain": ("Bill No", "Date", "Total"),
        "invoice": ("Invoice No", "Invoice Date", "Grand Total"),
        "retail": ("Receipt No", "Dated", "Amount Payable"),
        "receipt": ("Bill #", "Txn Date", "You Paid"),
    }[layout]
    day = b.get("date_text", day)
    lines = [f"Vendor: {b['vendor']}" if layout in ("plain", "invoice") else b["vendor"],
             "GSTIN: DEMO-NOT-REAL",
             f"{number}: {b['no']}" if number != "Bill #" else f"{number} {b['no']}",
             f"{when}: {day}", f"Category: {b['category']}"]
    for key, label in (("time", "Time"), ("nights", "Nights"), ("cls", "Class")):
        if b.get(key) is not None:
            lines.append(f"{label}: {b[key]}")
    if b.get("items"):
        lines += [f"- {name}  {amount:.2f}" for name, amount in b["items"]]
        lines.append(f"GST: {b['gst']:.2f}")
    if b.get("total") is not None:
        total = b["total"]
        money = rng.choice([f"{total:.2f}", f"Rs. {total:,.2f}", f"INR {total:.2f}",
                            f"{total:.0f}/-" if total == int(total) else f"{total:.2f}"])
        lines.append(f"{total_label}: {b.get('total_text', money)}")
    lines += b.get("extra", [])
    # Noise that does not change the answer.
    if rng.random() < 0.3:
        lines.insert(1, rng.choice(["Ph: 00000 00000", "12, Demo Street", "*** TAX INVOICE ***"]))
    if rng.random() < 0.3:
        lines.append(rng.choice(["Thank you, visit again", "Paid by UPI", "E&OE"]))
    if rng.random() < 0.2:
        lines = [line.replace(": ", " :  ", 1) for line in lines]
    return "\n".join(lines)


MEAL_CAP = {"G1": 1125, "G2": 1250, "G3": 1500}
HOTEL_CAP = {"G1": 2813, "G2": 5625, "G3": 9375}


def scenarios(rng, day, grade="G1"):
    """Each returns a list of (bill, claim overrides, (decision, rule)) processed in order."""
    def base(category, total, **extra):
        return {"category": category, "vendor": rng.choice(VENDORS[category]),
                "no": f"B{rng.randrange(10**7):07d}", "date": day.isoformat(),
                "total": total, **extra}

    def meal(total, **extra):
        gst = round(total * 5 / 105, 2)
        first = round((total - gst) * 0.6, 2)
        items = [("Main", first), ("Drink", round(total - gst - first, 2))]
        return base("meal", float(total), items=items, gst=gst, **extra)

    cap_meal, cap_hotel = MEAL_CAP[grade], HOTEL_CAP[grade]

    def one(bill, expected, **claim):
        return [(bill, claim, expected)]

    def dup():
        b = meal(rng.randrange(150, 500))
        return [(b, {}, ("approve", "R1")), (dict(b), {}, ("reject", "R4"))]

    def cap():
        low, high = cap_meal * 55 // 100, cap_meal * 75 // 100
        a, b = rng.randrange(low, high), rng.randrange(low, high)
        return [(meal(a), {}, ("approve", "R1")), (meal(b), {}, ("reject", "R1"))]

    def missing():
        b = meal(rng.randrange(150, 500))
        b[rng.choice(["total", "no"])] = None
        if b["no"] is None:
            b["no"] = ""
        return one(b, ("needs_info", "R0"))

    def mismatch():
        b = meal(rng.randrange(200, 500))
        b["total"] += rng.randrange(50, 200)
        return one(b, ("needs_info", "R7"))

    def reformatted_dup():
        b = meal(rng.randrange(150, 500))
        again = {**b, "no": b["no"].lower(), "vendor": b["vendor"].upper()}
        return [(b, {}, ("approve", "R1")), (again, {}, ("reject", "R4"))]

    def colleague_dup():
        b = meal(rng.randrange(150, 500))
        other = {"employee_id": f"E-other-{b['no']}"}
        return [(b, {}, ("approve", "R1")), (dict(b), other, ("reject", "R4"))]

    def two_totals():
        total = rng.randrange(200, 600)
        b = meal(total, extra=[f"Total: {total + rng.randrange(40, 200)}.00 (corrected)"])
        return one(b, ("needs_info", "R7"))

    def smudged_total():
        b = meal(rng.randrange(200, 700))
        b["total_text"] = rng.choice(["4?0.00", "approx 500", "---", "as per card slip"])
        return one(b, ("needs_info", "R0"))

    def bad_date():
        b = meal(rng.randrange(150, 500))
        b["date_text"] = rng.choice(["3?/0?/2026", "yesterday", ""])
        return one(b, ("needs_info", "R0"))

    def train_2a():
        b = base("train", float(rng.randrange(900, 2500)), cls="2A")
        return one(b, ("approve", "R6"))

    def train_1a():
        verdict = "reject" if grade == "G1" else "approve"
        b = base("train", float(rng.randrange(1500, 4000)), cls="1A")
        return one(b, (verdict, "R6"))

    def long_stay():
        nights = rng.randrange(2, 4)
        b = base("hotel", float(nights * rng.randrange(1500, 2700)), nights=nights)
        return one(b, ("approve", "R3"))

    hour = rng.randrange(7, 20)
    return [
        reformatted_dup, colleague_dup, two_totals, smudged_total, bad_date,
        train_2a, train_1a, long_stay,
        lambda: one(meal(rng.randrange(100, cap_meal)), ("approve", "R1")),
        lambda: one(meal(rng.randrange(cap_meal + 50, cap_meal + 700)),
                    ("reject", "R1")),
        cap, dup, missing, mismatch,
        lambda: one(base("cab", float(rng.randrange(150, 900)), time=f"{rng.randrange(21, 24)}:15"),
                    ("approve", "R2")),
        lambda: one(base("cab", float(rng.randrange(150, 900)), time=f"{hour:02d}:30"),
                    ("reject", "R2")),
        lambda: one(base("cab", float(rng.randrange(150, 900)), time=f"{hour:02d}:45"),
                    ("approve", "R2"), trip_purpose="Airport transfer for client visit"),
        lambda: one(base("cab", float(rng.randrange(150, 900))), ("needs_info", "R2")),
        lambda: one(base("hotel", float(rng.randrange(1500, cap_hotel)), nights=1),
                    ("approve", "R3")),
        lambda: one(base("hotel", float(rng.randrange(cap_hotel + 500, cap_hotel + 4500)),
                         nights=1),
                    ("needs_info", "R3")),
        lambda: one(base("hotel", float(rng.randrange(cap_hotel + 500, cap_hotel + 4500)),
                         nights=1), ("approve", "R3"),
                    prior_approval=True),
        lambda: one(base("train", float(rng.randrange(300, 1500)), cls="3A"), ("approve", "R6")),
        lambda: one(meal(rng.randrange(100, 700)), ("reject", "R5"),
                    travel_start=day + timedelta(1), travel_end=day + timedelta(3),
                    submitted_on=day + timedelta(5)),
        lambda: one(meal(rng.randrange(100, 700)), ("reject", "R8"),
                    submitted_on=day + timedelta(rng.randrange(65, 120))),
    ]


def build(split, seed, count, layouts):
    """Keeps whole groups, so a split can end one claim above count."""
    rng = random.Random(seed)
    claims, labels, group = [], [], 0
    order = []
    while len(claims) < count:
        day = date(2026, 1 if split == "dev" else 7, 1) + timedelta(group)
        if not order:
            order = list(range(len(scenarios(random.Random(0), day))))
            rng.shuffle(order)
        employee = f"E-{split}-{group:03d}"
        grade = rng.choice(["G1", "G2", "G3"])
        for bill, override, expected in scenarios(rng, day, grade)[order.pop()]():
            claim_id = f"{split}-{len(claims):03d}"
            claim = {"claim_id": claim_id, "employee_id": employee, "grade": grade,
                     "trip_purpose": "Client visit", "travel_start": day, "travel_end": day,
                     "submitted_on": day + timedelta(3), "prior_approval": False, **override}
            claim = {k: v.isoformat() if isinstance(v, date) else v for k, v in claim.items()}
            claim["bill_text"] = bill_text(rng, bill, rng.choice(layouts))
            claims.append(claim)
            labels.append({"claim_id": claim_id, "decision": expected[0], "rule": expected[1]})
        group += 1
    out = HERE / split
    out.mkdir(exist_ok=True)
    (out / "claims.jsonl").write_text("".join(json.dumps(c) + "\n" for c in claims))
    with (out / "labels.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, ["claim_id", "decision", "rule"])
        writer.writeheader()
        writer.writerows(labels)


def pdfs(split, every=5):
    """Every fifth bill as a PDF, for trying the /pdf-text endpoint."""
    out = HERE / split / "pdfs"
    out.mkdir(exist_ok=True)
    lines = (HERE / split / "claims.jsonl").read_text().splitlines()
    for line in lines[::every]:
        claim = json.loads(line)
        page = canvas.Canvas(str(out / f"{claim['claim_id']}.pdf"), invariant=1)
        for i, text in enumerate(claim["bill_text"].splitlines()):
            page.drawString(60, 780 - 16 * i, text)
        page.save()


def history(path, rows=50_000, seed=7):
    rng = random.Random(seed)
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        for i in range(rows):
            category = rng.choice(list(VENDORS))
            writer.writerow([f"H-{rng.randrange(500):03d}",
                             date(2025, 1, 1) + timedelta(rng.randrange(365)),
                             rng.choice(VENDORS[category]), f"H{i:07d}",
                             round(rng.uniform(80, 6000), 2), category])


if __name__ == "__main__":
    build("dev", 11, 100, ["plain", "invoice", "retail"])
    build("test", 2024, 45, ["plain", "invoice", "retail", "receipt"])
    history(HERE / "history.csv")
    pdfs("dev")
    pdfs("test")
    print("wrote data/dev, data/test, data/history.csv")
