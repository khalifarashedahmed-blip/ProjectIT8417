"""Flow 5 (PostgreSQL -> pgvector): turn every event description into an embedding.
Run sql/07_event_embeddings.sql once before this.
The model is free and runs on this PC. It is downloaded on the first run (about 90 MB)."""
import tomllib
from pathlib import Path

import psycopg
from fastembed import TextEmbedding

ROOT = Path(__file__).resolve().parent.parent
SECRETS = tomllib.load(open(ROOT / ".streamlit" / "secrets.toml", "rb"))
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"  # gives 384 numbers for each text


def to_pgvector(numbers):
    """pgvector reads a vector as text, for example [0.12,-0.05,...]"""
    return "[" + ",".join(str(n) for n in numbers) + "]"


def embed_events():
    model = TextEmbedding(MODEL_NAME)
    with psycopg.connect(SECRETS["postgres"]["url"]) as pg, pg.cursor() as cur:
        events = cur.execute("""SELECT event_id, description FROM citywide_events.event
                                WHERE description IS NOT NULL ORDER BY event_id""").fetchall()
        vectors = model.embed([description for _, description in events])
        # Upsert: a new event is added, an event embedded before is updated
        cur.executemany("""INSERT INTO citywide_events.event_embeddings (event_id, description, embedding)
                           VALUES (%s, %s, %s::extensions.vector)
                           ON CONFLICT (event_id) DO UPDATE
                           SET description = EXCLUDED.description, embedding = EXCLUDED.embedding""",
                        [(event_id, description, to_pgvector(vector))
                         for (event_id, description), vector in zip(events, vectors)])
    return len(events)


if __name__ == "__main__":
    print("Events embedded:", embed_events())
