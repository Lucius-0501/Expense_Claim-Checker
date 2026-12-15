"""Process one claim in one transaction: store, check, decide, audit."""
import json
import logging

from psycopg.types.json import Jsonb

from . import db
from .extract import read_bill
from .rules import evaluate, payable, risk_flags, verdict

log = logging.getLogger("service")


def process(conn, claim: dict, bill_text: str, rules: dict, mode: str = "auto") -> dict:
    bill, reader, disagree = read_bill(bill_text, mode)  # outside the transaction: may be slow
    bill["category"] = bill["category"] or claim.get("category")
    with conn.transaction():
        # One claim at a time per employee, so two requests cannot both pass the meal cap.
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (claim["employee_id"],))
        done = conn.execute("SELECT * FROM decisions WHERE claim_id = %s",
                            (claim["claim_id"],)).fetchone()
        if done:
            return {**done, "already_processed": True}
        conn.execute(
            """INSERT INTO claims VALUES (%(claim_id)s, %(employee_id)s, %(grade)s,
               %(trip_purpose)s, %(travel_start)s, %(travel_end)s, %(submitted_on)s,
               %(prior_approval)s)""", claim)

        key = (bill["vendor"], bill["bill_no"], bill["bill_date"], bill["total"])
        complete = all(key) and bill["total"] > 0
        duplicate = False
        if complete:
            conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",
                         (json.dumps(key).lower(),))
            v, n, d, t = key
            duplicate = bool(conn.execute(db.BILL_DUP_SQL, (v, n, d, t)).fetchone()
                             or conn.execute(db.HISTORY_DUP_SQL, (n, v, d, t)).fetchone())
        meals = 0.0
        if complete and bill["category"] == "meal":
            meals = float(conn.execute(
                db.MEAL_SQL, (claim["employee_id"], bill["bill_date"])).fetchone()["spent"])

        near, near_limit = None, 0
        if complete:
            v, n, d, t = key
            row = conn.execute(db.NEAR_DUP_SQL, (claim["employee_id"], d, v, t, n)).fetchone()
            near = row["bill_no"] if row else None
            cap = rules["meal_daily_cap"][claim["grade"]]
            near_limit = conn.execute(db.NEAR_LIMIT_SQL, (
                claim["employee_id"], d, d, cap * rules["near_limit_share"], cap)).fetchone()["n"]

        checks = evaluate(
            claim, bill, rules, duplicate=duplicate, near_duplicate=near, meals_before=meals,
            disagree=disagree, check_amounts=mode != "strict")
        decision, rule, reason = verdict(checks)
        details = {
            "checks": checks,
            "flags": risk_flags(claim, bill, rules, meals_before=meals,
                                near_limit_count=near_limit),
            "payable": payable(claim, bill, rules, decision, rule, meals),
        }
        conn.execute(
            """INSERT INTO bills VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (claim["claim_id"], claim["employee_id"], bill["vendor"], bill["bill_no"],
             bill["bill_date"], bill["category"],
             bill["total"] if bill["total"] and bill["total"] > 0 else None,
             bill["gstin"], Jsonb({"text": bill_text, "fields": bill}), decision == "approve"))
        row = conn.execute(
            """INSERT INTO decisions (claim_id, decision, rule, reason, policy_version, reader,
               details) VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING *""",
            (claim["claim_id"], decision, rule, reason, rules["version"], reader,
             Jsonb(details))).fetchone()
    log.info("claim=%s decision=%s rule=%s reader=%s", claim["claim_id"], decision, rule, reader)
    return {**row, "already_processed": False, "fields": bill}
