from tests.conftest import register_and_login


def make_tx(client, headers, **overrides):
    payload = {
        "type": "expense",
        "amount": "12.50",
        "category": "Food",
        "description": "Lunch",
        "date": "2026-12-01",
    }
    payload.update(overrides)
    response = client.post("/transactions", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_fetch_transaction(client, auth):
    created = make_tx(client, auth)
    assert created["amount"] == "12.50"
    assert created["category"] == "food"  # normalized

    fetched = client.get(f"/transactions/{created['id']}", headers=auth).json()
    assert fetched == created


def test_amount_must_be_positive_with_two_decimals(client, auth):
    for bad in ["0", "-5", "1.999"]:
        response = client.post(
            "/transactions",
            json={"type": "expense", "amount": bad, "category": "x", "date": "2026-01-01"},
            headers=auth,
        )
        assert response.status_code == 422, bad


def test_list_filters_and_ordering(client, auth):
    make_tx(client, auth, date="2026-11-01", category="rent", amount="900")
    make_tx(client, auth, date="2026-12-05", category="food")
    make_tx(client, auth, date="2026-12-10", type="income", category="salary", amount="5000")

    everything = client.get("/transactions", headers=auth).json()
    assert [t["date"] for t in everything] == ["2026-12-10", "2026-12-05", "2026-11-01"]

    incomes = client.get("/transactions?type=income", headers=auth).json()
    assert [t["category"] for t in incomes] == ["salary"]

    december = client.get(
        "/transactions?date_from=2026-12-01&date_to=2026-12-31", headers=auth
    ).json()
    assert len(december) == 2

    rent = client.get("/transactions?category=RENT", headers=auth).json()
    assert len(rent) == 1


def test_pagination(client, auth):
    for day in range(1, 6):
        make_tx(client, auth, date=f"2026-12-0{day}")
    page = client.get("/transactions?limit=2&offset=2", headers=auth).json()
    assert [t["date"] for t in page] == ["2026-12-03", "2026-12-02"]


def test_partial_update(client, auth):
    tx = make_tx(client, auth)
    response = client.patch(
        f"/transactions/{tx['id']}", json={"amount": "20.00"}, headers=auth
    )
    assert response.status_code == 200
    body = response.json()
    assert body["amount"] == "20.00"
    assert body["description"] == "Lunch"  # untouched


def test_delete(client, auth):
    tx = make_tx(client, auth)
    assert client.delete(f"/transactions/{tx['id']}", headers=auth).status_code == 204
    assert client.get(f"/transactions/{tx['id']}", headers=auth).status_code == 404


def test_users_cannot_access_each_others_data(client, auth):
    tx = make_tx(client, auth)
    other = register_and_login(client, "mihai@example.com")

    assert client.get(f"/transactions/{tx['id']}", headers=other).status_code == 404
    assert client.delete(f"/transactions/{tx['id']}", headers=other).status_code == 404
    assert client.get("/transactions", headers=other).json() == []
