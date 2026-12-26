"""LeadPilot backend (pure Python stdlib + SQLite).

Provides CRUD operations for sales leads, quotations with line-item totals,
follow-up tracking, and pipeline summary analytics.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import sqlite3
from typing import Dict, List, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    company TEXT DEFAULT '',
    email TEXT DEFAULT '',
    stage TEXT NOT NULL DEFAULT 'new',
    estimated_value REAL NOT NULL DEFAULT 0.0,
    follow_up_date TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quotations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    items_json TEXT NOT NULL,
    total_amount REAL NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE
);
"""


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class LeadPilotStore:
    """SQLite storage engine for LeadPilot sales workspace."""

    def __init__(self, db_path: str = "leadpilot.db") -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def add_lead(
        self,
        name: str,
        company: str = "",
        email: str = "",
        stage: str = "new",
        estimated_value: float = 0.0,
        follow_up_date: str = "",
    ) -> int:
        cur = self.conn.execute(
            """
            INSERT INTO leads (name, company, email, stage, estimated_value, follow_up_date, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name, company, email, stage, float(estimated_value), follow_up_date, _now_iso()),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def list_leads(self, stage: Optional[str] = None) -> List[Dict]:
        if stage:
            rows = self.conn.execute(
                "SELECT * FROM leads WHERE stage = ? ORDER BY id DESC", (stage,)
            ).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM leads ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]

    def update_lead_stage(self, lead_id: int, stage: str) -> bool:
        cur = self.conn.execute("UPDATE leads SET stage = ? WHERE id = ?", (stage, lead_id))
        self.conn.commit()
        return cur.rowcount > 0

    def create_quotation(
        self,
        lead_id: int,
        title: str,
        items: List[Dict],
        status: str = "draft",
    ) -> Dict:
        total = round(sum(float(i["qty"]) * float(i["unit_price"]) for i in items), 2)
        cur = self.conn.execute(
            """
            INSERT INTO quotations (lead_id, title, status, items_json, total_amount, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (lead_id, title, status, json.dumps(items), total, _now_iso()),
        )
        self.conn.commit()
        return {
            "id": int(cur.lastrowid),
            "lead_id": lead_id,
            "title": title,
            "status": status,
            "items": items,
            "total_amount": total,
        }

    def list_quotations(self, lead_id: Optional[int] = None) -> List[Dict]:
        if lead_id is not None:
            rows = self.conn.execute(
                "SELECT * FROM quotations WHERE lead_id = ? ORDER BY id DESC", (lead_id,)
            ).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM quotations ORDER BY id DESC").fetchall()
        result: List[Dict] = []
        for row in rows:
            item = dict(row)
            item["items"] = json.loads(item.pop("items_json"))
            result.append(item)
        return result

    def pipeline_summary(self) -> Dict:
        rows = self.conn.execute(
            """
            SELECT stage, COUNT(*) AS count, COALESCE(SUM(estimated_value), 0.0) AS value
            FROM leads
            GROUP BY stage
            """
        ).fetchall()
        by_stage = {r["stage"]: {"count": r["count"], "value": round(r["value"], 2)} for r in rows}
        quote_total = self.conn.execute(
            "SELECT COALESCE(SUM(total_amount), 0.0) FROM quotations"
        ).fetchone()[0]
        return {
            "total_leads": sum(v["count"] for v in by_stage.values()),
            "pipeline_value": round(sum(v["value"] for v in by_stage.values()), 2),
            "quoted_total": round(float(quote_total), 2),
            "by_stage": by_stage,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="LeadPilot SQLite sales tracker CLI")
    parser.add_argument("--db", default="leadpilot.db", help="Path to SQLite database file")
    sub = parser.add_subparsers(dest="command", required=True)

    add_cmd = sub.add_parser("add-lead", help="Add a new sales lead")
    add_cmd.add_argument("--name", required=True)
    add_cmd.add_argument("--company", default="")
    add_cmd.add_argument("--email", default="")
    add_cmd.add_argument("--stage", default="new")
    add_cmd.add_argument("--value", type=float, default=0.0)
    add_cmd.add_argument("--follow-up", default="")

    list_cmd = sub.add_parser("list-leads", help="List leads")
    list_cmd.add_argument("--stage", default=None)

    sub.add_parser("summary", help="Show pipeline summary")

    args = parser.parse_args()
    store = LeadPilotStore(args.db)
    try:
        if args.command == "add-lead":
            lead_id = store.add_lead(
                name=args.name,
                company=args.company,
                email=args.email,
                stage=args.stage,
                estimated_value=args.value,
                follow_up_date=args.follow_up,
            )
            print(json.dumps({"id": lead_id, "status": "created"}))
        elif args.command == "list-leads":
            print(json.dumps(store.list_leads(stage=args.stage), indent=2))
        elif args.command == "summary":
            print(json.dumps(store.pipeline_summary(), indent=2))
    finally:
        store.close()


if __name__ == "__main__":
    main()
