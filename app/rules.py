"""Pure policy checks: no database, no LLM. Facts that need SQL are passed in.

Every rule reports pass, fail, hold or skipped. The first rule in order that does not pass
decides the claim; the rest stay in the audit trail so the employee sees every problem at once.
"""
from datetime import date

OUTCOME = {"fail": "reject", "hold": "needs_info"}


def check(rule: str, status: str, detail: str) -> dict:
    return {"rule": rule, "status": status, "detail": detail}


def complete_bill(bill, rules):
    missing = [f for f in rules["required_fields"] if not bill.get(f)]
    if missing:
        return check("R0", "hold", "missing or unreadable: " + ", ".join(missing))
    if bill["total"] <= 0:
        return check("R0", "hold", "total must be positive")
    if bill["category"] not in ("meal", "cab", "hotel", "train"):
        return check("R0", "hold", f"unknown category: {bill['category']}")
    return check("R0", "pass", "all required details present")


def amounts(bill, rules, disagree, enabled):
    if disagree:
        return check("R7", "hold", "two readers disagree on the total or date")
    if bill.get("total_conflict"):
        return check("R7", "hold", "the bill shows two different totals")
    if enabled and bill.get("items_total") is not None and bill.get("total"):
        expected = bill["items_total"] + (bill.get("gst") or 0)
        if abs(expected - bill["total"]) > rules["amount_tolerance"]:
            return check("R7", "hold",
                         f"items + GST = {expected:.2f}, total = {bill['total']:.2f}")
    return check("R7", "pass", "amounts are consistent")


def dates(claim, bill, rules):
    if not bill.get("bill_date"):
        return [check("R5", "skipped", "no bill date"), check("R8", "skipped", "no bill date")]
    day = date.fromisoformat(bill["bill_date"])
    inside = claim["travel_start"] <= day <= claim["travel_end"]
    age, window = (claim["submitted_on"] - day).days, rules["claim_window_days"]
    return [
        check("R5", "pass", "bill date is within the trip") if inside else
        check("R5", "fail", "bill date is outside the travel dates"),
        check("R8", "pass", f"submitted {age} days after the bill") if age <= window else
        check("R8", "fail", f"submitted over {window} days after the bill"),
    ]


def category_rule(claim, bill, rules, meals_before):
    category, total = bill.get("category"), bill.get("total")
    number = {"meal": "R1", "cab": "R2", "hotel": "R3", "train": "R6"}.get(category)
    if not number:
        return None
    if not total or total <= 0:
        return check(number, "skipped", "no readable total")
    grade = claim["grade"]
    if category == "meal":
        day_total, cap = meals_before + total, rules["meal_daily_cap"][grade]
        status = "pass" if day_total <= cap else "fail"
        return check("R1", status, f"day's meals Rs {day_total:.0f} against cap Rs {cap}")
    if category == "cab":
        if "airport" in claim["trip_purpose"].lower():
            return check("R2", "pass", "airport trip")
        time = bill.get("time")
        if not time or len(time) != 5 or time[2] != ":":
            return check("R2", "hold", "trip time missing or unreadable")
        status = "pass" if time >= rules["cab_after"] else "fail"
        return check("R2", status, f"trip at {time}; allowed from {rules['cab_after']}")
    if category == "hotel":
        per_night = total / max(bill.get("nights") or 1, 1)
        if per_night > rules["hotel_night_cap"][grade] and not claim["prior_approval"]:
            return check("R3", "hold", f"Rs {per_night:.0f} per night needs prior approval")
        return check("R3", "pass", f"Rs {per_night:.0f} per night")
    cls = bill.get("train_class")
    if not cls:
        return check("R6", "hold", "travel class missing")
    status = "pass" if cls in rules["train_classes"][grade] else "fail"
    return check("R6", status, f"class {cls} for grade {grade}")


def evaluate(claim: dict, bill: dict, rules: dict, *, duplicate: bool = False,
             near_duplicate: str | None = None, meals_before: float = 0.0,
             disagree: bool = False, check_amounts: bool = True) -> list[dict]:
    """All checks, in the order the policy applies them."""
    checks = [
        complete_bill(bill, rules),
        amounts(bill, rules, disagree, check_amounts),
        check("R4", "fail", "same vendor, bill number, date and amount already submitted")
        if duplicate else check("R4", "pass", "no matching bill found"),
        check("R9", "hold", f"same vendor, date and amount as bill {near_duplicate}, "
              "with a different bill number") if near_duplicate and not duplicate else
        check("R9", "pass", "no look-alike bill"),
        *dates(claim, bill, rules),
    ]
    last = category_rule(claim, bill, rules, meals_before)
    return checks + ([last] if last else [])


def verdict(checks: list[dict]) -> tuple[str, str, str]:
    for c in checks:
        if c["status"] in OUTCOME:
            return OUTCOME[c["status"]], c["rule"], c["detail"]
    return "approve", checks[-1]["rule"], checks[-1]["detail"]


def decide(claim: dict, bill: dict, rules: dict, **facts) -> tuple[str, str, str]:
    return verdict(evaluate(claim, bill, rules, **facts))


def payable(claim, bill, rules, decision, rule, meals_before: float = 0.0) -> float:
    """Amount within the limits, for the reviewer. It never changes the decision."""
    total = bill.get("total") or 0
    if decision == "approve":
        return total
    if rule == "R1":
        return max(0, min(total, rules["meal_daily_cap"][claim["grade"]] - meals_before))
    if rule == "R3":
        return min(total, rules["hotel_night_cap"][claim["grade"]] * (bill.get("nights") or 1))
    return 0


def risk_flags(claim, bill, rules, *, meals_before: float = 0.0,
               near_limit_count: int = 0) -> list[str]:
    """Things worth a second look. Flags never change the decision."""
    flags, total, share = [], bill.get("total"), rules["near_limit_share"]
    if total and bill.get("category") in ("meal", "hotel"):
        if bill["category"] == "meal":
            used, cap = meals_before + total, rules["meal_daily_cap"][claim["grade"]]
        else:
            used = total / max(bill.get("nights") or 1, 1)
            cap = rules["hotel_night_cap"][claim["grade"]]
        if cap * share <= used <= cap:
            flags.append(f"Amount is just under the limit (Rs {used:.0f} of Rs {cap})")
    if near_limit_count >= rules["near_limit_repeat"]:
        flags.append(f"{near_limit_count} recent meals by this employee were just under the limit")
    if bill.get("bill_date") and date.fromisoformat(bill["bill_date"]).weekday() >= 5:
        flags.append("Bill is dated on a weekend")
    return flags
