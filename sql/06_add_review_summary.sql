-- Flow 4 (MongoDB -> PostgreSQL): columns that receive the review summary from MongoDB.
-- The reviews themselves stay in MongoDB, only the totals are copied here.
-- Safe to re-run: IF NOT EXISTS skips columns that are already there.

ALTER TABLE citywide_events.event
    ADD COLUMN IF NOT EXISTS review_count INT NOT NULL DEFAULT 0 CHECK (review_count >= 0),
    ADD COLUMN IF NOT EXISTS avg_rating   NUMERIC(3,2) CHECK (avg_rating BETWEEN 1 AND 5);  -- NULL = no reviews yet

-- Check: best rated events first
SELECT event_id, event_name, review_count, avg_rating
FROM citywide_events.event
ORDER BY avg_rating DESC NULLS LAST, event_id;
