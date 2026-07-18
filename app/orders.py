import sqlite3
from pathlib import Path

from .config import settings


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
    conn = _connect()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            status TEXT NOT NULL,
            eta TEXT NOT NULL
        )
        """
    )
    seed = [
        ("1001", "Enviado", "2026-07-20"),
        ("1002", "Em separacao", "2026-07-19"),
        ("1003", "Entregue", "2026-07-15"),
        ("1004", "Processando pagamento", "2026-07-22"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO orders (order_id, status, eta) VALUES (?, ?, ?)",
        seed,
    )
    conn.commit()
    conn.close()


def get_order(order_id: str) -> dict | None:
    conn = _connect()
    row = conn.execute(
        "SELECT * FROM orders WHERE order_id = ?", (order_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None
