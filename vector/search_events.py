"""Flow 6 (pgvector -> PostgreSQL): search events by meaning, then add the
relational details (date, venue, price, rating) to every result.
Events that are not really related to the search are removed.
Usage: python search_events.py outdoor jazz concert"""
import sys
from functools import lru_cache

import psycopg
from fastembed import TextEmbedding
from psycopg.rows import dict_row

from embed_events import MODEL_NAME, SECRETS, to_pgvector

# Chosen by testing 91 searches, both sensible and unrelated ones
MIN_SIMILARITY = 0.32  # below this, the event is not related to the search
MAX_GAP = 0.10         # an event this far behind the best match is also removed

SEARCH_SQL = """
WITH matches AS (                       -- 1. the closest events by meaning
    SELECT event_id, embedding <=> %(query)s::extensions.vector AS distance
    FROM citywide_events.event_embeddings
    ORDER BY distance
    LIMIT %(limit)s
)
SELECT e.event_id, e.event_name, e.category, e.event_date, e.venue_name, e.description,
       e.review_count, e.avg_rating,    -- 2. the details from the normal tables
       (SELECT MIN(price) FROM citywide_events.ticket_type t
        WHERE t.event_id = e.event_id) AS price_from,
       1 - m.distance AS similarity
FROM matches m
JOIN citywide_events.event e ON e.event_id = m.event_id
ORDER BY m.distance
"""


@lru_cache(maxsize=1)
def get_model():
    """Load the model once and keep it, so later searches are fast."""
    return TextEmbedding(MODEL_NAME)


def search_events(text, limit=5):
    """Return the matching events, best first. The list is empty if nothing matches."""
    text = text.strip()
    if not text:
        raise ValueError("Please type something to search for")
    # The search text must use the same model as the descriptions
    query = to_pgvector(next(iter(get_model().query_embed(text))))
    with psycopg.connect(SECRETS["postgres"]["url"], row_factory=dict_row) as pg:
        results = pg.execute(SEARCH_SQL, {"query": query, "limit": limit}).fetchall()
    if not results:
        return []
    cutoff = max(MIN_SIMILARITY, results[0]["similarity"] - MAX_GAP)
    return [r for r in results if r["similarity"] >= cutoff]


if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or "outdoor jazz concert"
    print("Search:", text, "\n")
    results = search_events(text)
    if not results:
        print("No matching events found. Try different words.")
    for r in results:
        rating = f"{r['avg_rating']}/5 ({r['review_count']} reviews)" if r["review_count"] else "no reviews yet"
        print(f"{r['similarity']:.2f}  {r['event_name']}  [{r['category']}]")
        print(f"      {r['event_date']}, {r['venue_name']}, from {r['price_from']} BHD, {rating}")
