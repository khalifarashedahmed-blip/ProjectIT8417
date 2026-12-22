-- Vector database: one embedding (a list of 384 numbers) for each event description.
-- 384 is the output size of our embedding model, BAAI/bge-small-en-v1.5.
-- Safe to re-run: existing objects are skipped.

CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;

CREATE TABLE IF NOT EXISTS citywide_events.event_embeddings (
    event_id    INT PRIMARY KEY REFERENCES citywide_events.event(event_id) ON DELETE CASCADE,
    description TEXT NOT NULL,                  -- the exact text that was embedded
    embedding   extensions.vector(384) NOT NULL
);

-- Check: 0 rows before the embedding script runs, 30 rows after
SELECT COUNT(*) AS embedded_events FROM citywide_events.event_embeddings;
