"""Flow 2 (Import): copy the core event records from PostgreSQL into MongoDB,
keeping the same IDs. Reviews and likes are added later, only in MongoDB."""
import sys
from datetime import datetime, time
from functools import lru_cache
from pathlib import Path

import psycopg
from pymongo import MongoClient, UpdateOne

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))
from project_secrets import SECRETS  # noqa: E402


@lru_cache(maxsize=1)  # connect once and reuse it, the dashboard asks for it on every click
def mongo_db():
    client = MongoClient(SECRETS["mongodb"]["uri"], serverSelectionTimeoutMS=15000)
    return client["event_ticketing"]


def import_events():
    # Read the core records from PostgreSQL
    with psycopg.connect(SECRETS["postgres"]["url"]) as pg:
        rows = pg.execute("""SELECT event_id, event_name, event_date, category, venue_name
                             FROM citywide_events.event ORDER BY event_id""").fetchall()

    # Write them to MongoDB. "Upsert" = update the document if it exists, insert it if not.
    operations = []
    for event_id, name, event_date, category, venue_name in rows:
        operations.append(UpdateOne(
            {"_id": event_id},                      # same ID as PostgreSQL
            {
                "$set": {                           # refreshed on every import
                    "event_id": event_id,
                    "name": name,
                    # MongoDB has no date-only type, so the date is stored as midnight
                    "date": datetime.combine(event_date, time.min),
                    "category": category,
                    "venue_name": venue_name,
                },
                # only when the document is new, so a re-import never wipes reviews
                "$setOnInsert": {"reviews": [], "likes": 0},
            },
            upsert=True))
    result = mongo_db().event_reviews.bulk_write(operations)
    return {"read": len(rows), "inserted": result.upserted_count, "already_there": result.matched_count}


if __name__ == "__main__":
    print(import_events())
    print("Example document:", mongo_db().event_reviews.find_one({"_id": 1}))
