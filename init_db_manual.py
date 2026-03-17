"""Initialize the database with tables."""
import sys
from app.db.init_db import init_db

if __name__ == "__main__":
    try:
        init_db()
        print("Database initialized successfully")
        sys.exit(0)
    except Exception as e:
        print(f"Error initializing database: {e}")
        sys.exit(1)
