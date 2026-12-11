from tests.test_transactions import make_tx


def test_summary_for_a_month(client, auth):
    make_tx(client, auth, type="income", category="salary", amount="5000", date="2026-12-01")
    make_tx(client, auth, category="rent", amount="1500", date="2026-12-02")
    make_tx(client, auth, category="food", amount="100.10", date="2026-12-03")
    make_tx(client, auth, category="food", amount="0.20", date="2026-12-04")
    make_tx(client, auth, category="food", amount="999", date="2026-11-30")  # other month

    body = client.get("/reports/summary?month=2026-12", headers=auth).json()
    assert body["income"] == "5000.00"
    assert body["expenses"] == "1600.30"  # no float rounding errors
    assert body["balance"] == "3399.70"
    assert body["expenses_by_category"] == [
        {"category": "rent", "total": "1500.00"},
        {"category": "food", "total": "100.30"},
    ]


def test_summary_rejects_bad_month(client, auth):
    assert client.get("/reports/summary?month=2026-13", headers=auth).status_code == 422


def test_monthly_breakdown(client, auth):
    make_tx(client, auth, type="income", category="salary", amount="100", date="2026-01-15")
    make_tx(client, auth, category="food", amount="40", date="2026-01-20")
    make_tx(client, auth, category="food", amount="10", date="2026-03-01")
    make_tx(client, auth, category="food", amount="10", date="2025-03-01")  # other year

    months = client.get("/reports/monthly?year=2026", headers=auth).json()
    assert len(months) == 12
    assert months[0] == {"month": 1, "income": "100.00", "expenses": "40.00", "balance": "60.00"}
    assert months[2]["expenses"] == "10.00"
    assert months[1]["balance"] == "0.00"
