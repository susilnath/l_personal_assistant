"""
Run this once to create the SQLite database and tables.

Usage:
    python database/init_db.py
"""

import os
import sys

# Allow running from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
from sqlalchemy import create_engine
from database.models import Base

load_dotenv()

DB_PATH = os.getenv("DB_PATH", "productivity.db")


def init_db():
    engine = create_engine(f"sqlite:///{DB_PATH}", echo=True)
    Base.metadata.create_all(engine)
    print(f"\n✓ Database initialised at: {DB_PATH}")
    print("✓ Tables created: tasks")


if __name__ == "__main__":
    init_db()
