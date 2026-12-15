from datetime import date

import pytest
from fastapi.testclient import TestClient

from app import config, db, explain, llm
from app.api import app
from app.extract import tolerant_reader
from app.rules import decide, evaluate, payable, risk_flags

RULES = config.load_rules()
CLAIM = {"grade": "G1", "trip_purpose": "Client visit", "travel_start": date(2026, 3, 1),
         "travel_end": date(2026, 3, 2), "submitted_on": date(2026, 3, 5),
         "prior_approval": False}


def bill(**kw):
    return {"vendor": "V", "bill_no": "1", "bill_date": "2026-03-01", "category": "meal",
            "total": 500.0, **kw}


@pytest.mark.parametrize("fields,extra,expected", [
    ({}, {}, ("approve", "R1")),
    ({"total": 1125.0}, {}, ("approve", "R1")),
    ({"total": 1126.0}, {}, ("reject", "R1")),
    ({}, {"meals_before": 700.0}, ("reject", "R1")),
    ({}, {"duplicate": True}, ("reject", "R4")),
    ({"total": None}, {}, ("needs_info", "R0")),
    ({"items_total": 300.0, "gst": 15.0}, {}, ("needs_info", "R7")),
    ({"category": "cab", "time": "21:00"}, {}, ("approve", "R2")),
    ({"category": "cab", "time": "20:59"}, {}, ("reject", "R2")),
    ({"category": "hotel", "total": 4001.0}, {}, ("needs_info", "R3")),
    ({"category": "train", "train_class": "2A"}, {}, ("approve", "R6")),
    ({"category": "train", "train_class": "1A"}, {}, ("reject", "R6")),
    ({"bill_date": "2026-03-09"}, {}, ("reject", "R5")),
])
def test_rules(fields, extra, expected):
    assert decide(CLAIM, bill(**fields), RULES, **extra)[:2] == expected


def test_reader_handles_synonyms():
    out = tolerant_reader("Green Bowl\nInvoice No: A1\nDated: 03-04-2026\n"
                          "Category: meal\nAmount Payable: Rs. 1,200.50")
    assert (out["vendor"], out["bill_date"], out["total"]) == ("Green Bowl", "2026-04-03", 1200.5)


def test_empty_field_is_missing():
    assert tolerant_reader("Vendor: V\nBill No: \nTotal: 5")["bill_no"] is None


def test_two_totals_are_flagged():
    assert tolerant_reader("V\nTotal: 100\nTotal: 180 (corrected)")["total_conflict"]


def test_subtotal_is_checked():
    text = "V\nBill No: 1\nDate: 2026-03-01\nSub Total : 100.00\nGST : 5.00\nTotal: 300"
    assert tolerant_reader(text)["items_total"] == 100.0


def test_api_smoke():
    """Needs PostgreSQL, set up with scripts/setup.py."""
    with db.connect() as conn:
        for table in ("reviews", "decisions", "bills", "claims"):
            column = "claim_id"
            conn.execute(f"DELETE FROM {table} WHERE {column} LIKE 'smoke-%'")
    payload = {**{k: str(v) if isinstance(v, date) else v for k, v in CLAIM.items()},
               "claim_id": "smoke-1", "employee_id": "smoke-employee",
               "bill_text": "Vendor: Smoke Cafe\nBill No: S1\nDate: 2026-03-01\n"
                            "Category: meal\nTotal: 500"}
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert "commit" in client.get("/version").json()
        first = client.post("/claims", json=payload).json()
        assert first["decision"] == "approve"
        assert client.post("/claims", json=payload).json()["already_processed"]
        second = client.post("/claims", json={**payload, "claim_id": "smoke-2"}).json()
        assert (second["decision"], second["rule"]) == ("reject", "R4")
        hotel = {**payload, "claim_id": "smoke-3", "bill_text":
                 "Vendor: Smoke Inn\nBill No: S2\nDate: 2026-03-01\nCategory: hotel\nTotal: 5000"}
        assert client.post("/claims", json=hotel).json()["decision"] == "needs_info"
        fixed = {**hotel, "claim_id": "smoke-4", "prior_approval": True}
        assert client.post("/claims", json=fixed).json()["decision"] == "approve"
        assert client.post("/claims", json={**payload, "grade": "G9"}).status_code == 422


def submit(client, claim_id, bill_text, **extra):
    payload = {**{k: str(v) if isinstance(v, date) else v for k, v in CLAIM.items()},
               "claim_id": claim_id, "employee_id": "smoke-reviewer", "bill_text": bill_text,
               **extra}
    return client.post("/claims", json=payload).json()


def clear():
    with db.connect() as conn:
        for table in ("reviews", "decisions", "bills", "claims"):
            conn.execute(f"DELETE FROM {table} WHERE claim_id LIKE 'smoke-%'")


HOTEL = "Vendor: Review Inn\nBill No: RV1\nDate: 2026-03-01\nCategory: hotel\nTotal: 9000"


def test_explanation_retrieves_the_deciding_rule(monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: None)
    clear()
    with TestClient(app) as client:
        assert submit(client, "smoke-10", HOTEL)["rule"] == "R3"
        out = client.post("/claims/smoke-10/explain").json()
        assert out["source"] == "template" and out["clauses"][0]["rule"] == "R3"
        assert "R3" in out["message"]
        # A model reply that ignores the deciding rule is thrown away.
        monkeypatch.setattr(explain.llm, "chat", lambda *a, **k: "Approved, enjoy!")
        assert client.post("/claims/smoke-10/explain").json()["source"] == "template"
        monkeypatch.setattr(explain.llm, "chat", lambda *a, **k: "On hold under R3.")
        assert client.post("/claims/smoke-10/explain").json()["message"] == "On hold under R3."


def test_reviewer_approval_blocks_a_second_claim(monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: None)
    clear()
    ok = {"action": "approve", "reviewer": "asha", "note": "approval mail seen"}
    with TestClient(app) as client:
        submit(client, "smoke-20", HOTEL)
        submit(client, "smoke-21", HOTEL)
        queue = [r["claim_id"] for r in client.get("/review-queue").json()]
        assert {"smoke-20", "smoke-21"} <= set(queue)
        assert client.post("/claims/smoke-20/review", json=ok).status_code == 200
        assert client.post("/claims/smoke-20/review", json=ok).status_code == 409
        assert client.post("/claims/smoke-21/review", json=ok).status_code == 409
        assert client.get("/claims/smoke-20").json()["review"]["action"] == "approve"
        assert submit(client, "smoke-22", HOTEL)["rule"] == "R4"
        no = {**ok, "action": "reject"}
        assert client.post("/claims/smoke-21/review", json=no).status_code == 200
    clear()


def test_image_upload_is_checked(monkeypatch):
    with TestClient(app) as client:
        monkeypatch.setattr(llm, "configured", lambda: False)
        files = {"file": ("a.png", b"\x89PNG123", "image/png")}
        assert client.post("/image-text", files=files).status_code == 503
        monkeypatch.setattr(llm, "configured", lambda: True)
        monkeypatch.setattr(llm, "chat", lambda *a, **k: "Vendor: X")
        assert client.post("/image-text", files=files).json()["bill_text"] == "Vendor: X"
        bad = {"file": ("a.png", b"hello", "image/png")}
        assert client.post("/image-text", files=bad).status_code == 422


def test_every_problem_is_listed():
    checks = evaluate(CLAIM, bill(total=2000.0, bill_date="2026-03-09"), RULES)
    failed = [c["rule"] for c in checks if c["status"] == "fail"]
    assert failed == ["R5", "R1"]


def test_payable_and_flags():
    assert payable(CLAIM, bill(total=900.0), RULES, "reject", "R1", meals_before=700) == 425
    flags = risk_flags(CLAIM, bill(total=1100.0), RULES, near_limit_count=3)
    assert any("just under" in f for f in flags) and any("3 recent" in f for f in flags)


def test_changed_bill_number_is_held(monkeypatch):
    monkeypatch.setattr(llm, "chat", lambda *a, **k: None)
    clear()
    text = "Vendor: Lookalike Cafe\nBill No: {}\nDate: 2026-03-01\nCategory: meal\nTotal: 300"
    with TestClient(app) as client:
        assert submit(client, "smoke-30", text.format("A1"))["decision"] == "approve"
        second = submit(client, "smoke-31", text.format("A2"))
        assert (second["decision"], second["rule"]) == ("needs_info", "R9")
    clear()
