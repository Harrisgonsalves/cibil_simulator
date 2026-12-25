from engine import colour, simulate

BASE = dict(score=720, income=60000, budget=20000,
            missed=1, age=3, inquiries=1)
ACCOUNTS = [dict(type="Card", balance=65000, limit=100000,
                 monthly=6000, rate=40)]


def test_starts_at_current_score():
    rows = simulate(BASE, ACCOUNTS, {}, 12)
    assert rows[0]["score"] == 720
    assert len(rows) == 13


def test_missed_payments_lower_score():
    normal = simulate(BASE, ACCOUNTS, {}, 6)
    missed = simulate(BASE, ACCOUNTS, {"miss": 3}, 6)
    assert missed[3]["score"] < normal[3]["score"]


def test_score_stays_in_range():
    low = {**BASE, "score": 310}
    rows = simulate(low, ACCOUNTS, {"miss": 12, "guarantor": True}, 12)
    assert all(300 <= r["score"] <= 900 for r in rows)


def test_low_score_colour():
    assert colour(500) == "#ff2d2d"