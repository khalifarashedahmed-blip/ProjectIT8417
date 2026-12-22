"""CRUD examples, aggregations and the indexing strategy for event_reviews.
The CRUD part uses its own test event and deletes it at the end."""
from datetime import datetime

from import_events import mongo_db

TEST_ID = 9999


def crud_demo(events):
    print("=== CRUD ===")
    try:
        events.insert_one({"_id": TEST_ID, "event_id": TEST_ID, "name": "Test Event", "category": "Test",
                           "date": datetime(2026, 1, 1), "venue_name": "Test Venue", "reviews": [], "likes": 0})
        print("Create:", events.find_one({"_id": TEST_ID}, {"name": 1, "likes": 1}))
        print("Read:  ", events.count_documents({"category": "Music"}), "music events found")
        events.update_one({"_id": TEST_ID}, {"$inc": {"likes": 1}, "$set": {"name": "Test Event (edited)"}})
        print("Update:", events.find_one({"_id": TEST_ID}, {"name": 1, "likes": 1}))
    finally:  # always remove the test event, even if something above fails
        print("Delete:", events.delete_one({"_id": TEST_ID}).deleted_count, "test event removed")


def rating_by_category(events):
    """Average rating and number of reviews in each category."""
    return list(events.aggregate([
        {"$unwind": "$reviews"},                              # one row per review
        {"$group": {"_id": "$category",
                    "avg_rating": {"$avg": "$reviews.rating"},
                    "review_count": {"$sum": 1}}},
        {"$project": {"_id": 0, "category": "$_id", "review_count": 1,
                      "avg_rating": {"$round": ["$avg_rating", 2]}}},
        {"$sort": {"avg_rating": -1, "category": 1}},
    ]))


def top_events(events, min_reviews=5, limit=5):
    """Best rated events, counting only events with enough reviews to be fair."""
    return list(events.aggregate([
        {"$project": {"_id": 0, "name": 1, "likes": 1,
                      "review_count": {"$size": "$reviews"},
                      "avg_rating": {"$round": [{"$avg": "$reviews.rating"}, 2]}}},
        {"$match": {"review_count": {"$gte": min_reviews}}},
        {"$sort": {"avg_rating": -1, "likes": -1}},
        {"$limit": limit},
    ]))


def create_indexes(events):
    # Finds events of one category, already sorted by date
    events.create_index([("category", 1), ("date", 1)], name="category_date")
    # Finds every event that one attendee has reviewed
    events.create_index("reviews.attendee_id", name="reviews_attendee")


def documents_checked(cursor):
    return cursor.explain()["executionStats"]["totalDocsExamined"]


def index_demo(events):
    print("\n=== Indexes ===")
    create_indexes(events)
    print("Indexes:", ", ".join(events.index_information()))
    for label, query in [("Comedy events", {"category": "Comedy"}),
                         ("Reviews by attendee 30", {"reviews.attendee_id": 30})]:
        without = documents_checked(events.find(query).hint([("$natural", 1)]))  # force a full scan
        with_index = documents_checked(events.find(query))
        print(f"{label}: {without} documents checked without index, {with_index} with index")


if __name__ == "__main__":
    collection = mongo_db().event_reviews
    crud_demo(collection)
    print("\n=== Average rating by category ===")
    for row in rating_by_category(collection):
        print(f"{row['category']:<12} {row['avg_rating']:.2f}  ({row['review_count']} reviews)")
    print("\n=== Top rated events (5+ reviews) ===")
    for row in top_events(collection):
        print(f"{row['name']:<35} {row['avg_rating']:.2f}  ({row['review_count']} reviews, {row['likes']} likes)")
    index_demo(collection)
