"""Flow 4 (MongoDB -> PostgreSQL): calculate the review count and average rating
of every event in MongoDB, and save them on citywide_events.event.
Run sql/06_add_review_summary.sql once before this."""
import psycopg

from import_events import SECRETS, mongo_db


def sync_reviews_to_postgres():
    # Calculate the summary in MongoDB (an event with no reviews gets 0 and no average)
    summary = list(mongo_db().event_reviews.aggregate([
        {"$project": {"review_count": {"$size": "$reviews"},
                      "avg_rating": {"$round": [{"$avg": "$reviews.rating"}, 2]}}},
    ]))
    # Save it in PostgreSQL. The shared event ID tells us which row to update.
    # All updates are one transaction: either every event is updated or none.
    with psycopg.connect(SECRETS["postgres"]["url"]) as pg, pg.cursor() as cur:
        cur.executemany("""UPDATE citywide_events.event
                           SET review_count = %(review_count)s, avg_rating = %(avg_rating)s
                           WHERE event_id = %(_id)s""", summary)
        cur.execute("SELECT COUNT(*), SUM(review_count) FROM citywide_events.event WHERE review_count > 0")
        events_with_reviews, total_reviews = cur.fetchone()
    return {"events_checked": len(summary), "events_with_reviews": events_with_reviews,
            "total_reviews": total_reviews or 0}


if __name__ == "__main__":
    print(sync_reviews_to_postgres())
