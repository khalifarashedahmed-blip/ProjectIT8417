"""Flow 3 (Extend): add reviews, ratings and likes directly in MongoDB.
This data does not exist in PostgreSQL.

Running this file RESETS all reviews and likes to the sample data.
The dashboard uses add_review() and add_like(), which only add new data."""
import random
from datetime import datetime, timedelta, timezone

import psycopg

from import_events import SECRETS, mongo_db

COMMENTS = {
    5: ["Amazing night, I would go again!", "Perfectly organised from start to finish.", "Best event I attended this year."],
    4: ["Really enjoyed it, but parking was difficult.", "Great atmosphere and friendly staff.", "Very good, just a little crowded."],
    3: ["It was okay, but it started late.", "Good idea, but the seats were uncomfortable.", "Average, I expected a bit more."],
    2: ["The queue was too long.", "The sound quality was poor.", "Too expensive for what we got."],
    1: ["Very disappointing, we left early.", "Badly organised and confusing."],
}
REVIEWS_UNTIL = datetime(2026, 12, 1)  # sample reviews only for events before this date


def add_review(event_id, attendee_id, attendee_name, rating, comment):
    """Add one review to an event. Called by the dashboard's review form."""
    comment = comment.strip()
    if rating not in (1, 2, 3, 4, 5):
        raise ValueError("Rating must be a whole number from 1 to 5")
    if not comment:
        raise ValueError("Comment cannot be empty")
    review = {"attendee_id": attendee_id, "attendee_name": attendee_name, "rating": rating,
              "comment": comment, "created_at": datetime.now(timezone.utc)}
    result = mongo_db().event_reviews.update_one({"_id": event_id}, {"$push": {"reviews": review}})
    if result.matched_count == 0:
        raise ValueError(f"Event {event_id} does not exist")


def add_like(event_id):
    """Add one like to an event."""
    result = mongo_db().event_reviews.update_one({"_id": event_id}, {"$inc": {"likes": 1}})
    if result.matched_count == 0:
        raise ValueError(f"Event {event_id} does not exist")


def load_sample_reviews():
    rng = random.Random(42)  # same sample data on every run
    events = mongo_db().event_reviews

    # Only people who really bought a ticket for an event can review it
    with psycopg.connect(SECRETS["postgres"]["url"]) as pg:
        rows = pg.execute("""SELECT DISTINCT t.event_id, a.attendee_id, a.first_name || ' ' || a.last_name
                             FROM citywide_events.order_header o
                             JOIN citywide_events.ticket_type t ON t.ticket_type_id = o.ticket_type_id
                             JOIN citywide_events.attendee a    ON a.attendee_id = o.attendee_id
                             ORDER BY t.event_id, a.attendee_id""").fetchall()
    buyers = {}
    for event_id, attendee_id, name in rows:
        buyers.setdefault(event_id, []).append((attendee_id, name))

    total = 0
    for event in events.find().sort("_id"):
        reviews = []
        if event["date"] < REVIEWS_UNTIL:
            people = buyers.get(event["_id"], [])
            for attendee_id, name in rng.sample(people, min(len(people), rng.randint(3, 8))):
                rating = rng.choices([5, 4, 3, 2, 1], weights=[35, 30, 18, 10, 7])[0]
                reviews.append({"attendee_id": attendee_id, "attendee_name": name, "rating": rating,
                                "comment": rng.choice(COMMENTS[rating]),
                                "created_at": event["date"] + timedelta(days=1, hours=rng.randint(8, 22))})
        events.update_one({"_id": event["_id"]},
                          {"$set": {"reviews": reviews, "likes": rng.randint(5, 120)}})
        total += len(reviews)
    return total


if __name__ == "__main__":
    print("Sample reviews loaded:", load_sample_reviews())
    print("Events with reviews:", mongo_db().event_reviews.count_documents({"reviews.0": {"$exists": True}}))
