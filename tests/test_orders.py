from app import orders


def test_get_order_returns_seeded_order(tmp_path, monkeypatch):
    db_path = tmp_path / "orders.db"
    monkeypatch.setattr(orders.settings, "database_path", str(db_path))

    orders.init_db()
    order = orders.get_order("1001")

    assert order is not None
    assert order["status"]
    assert order["eta"]


def test_get_order_returns_none_for_unknown_order(tmp_path, monkeypatch):
    db_path = tmp_path / "orders.db"
    monkeypatch.setattr(orders.settings, "database_path", str(db_path))

    orders.init_db()
    order = orders.get_order("9999")

    assert order is None
