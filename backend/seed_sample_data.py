"""Populate MemoryVerse AI with a realistic sample student journey.

Usage:
    python seed_sample_data.py            # add sample documents
    python seed_sample_data.py --reset    # clear everything first, then seed

Great for demos / evaluation: run it and the whole system lights up instantly.
"""
from __future__ import annotations

import sys

from sqlalchemy import select

from app.database import SessionLocal, init_db
from app.models import Document
from app.sample_data import seed


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        reset = "--reset" in sys.argv
        if reset:
            print("Resetting existing documents…")
        print("Seeding sample documents…")
        added = seed(db, reset=reset)
        for doc in db.execute(select(Document).order_by(Document.event_date)).scalars().all():
            print(f"  [{doc.category:14s}] {doc.title}  ({doc.event_date}) skills={doc.skills}")
        print(f"\nDone. {added} documents in your MemoryVerse.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
