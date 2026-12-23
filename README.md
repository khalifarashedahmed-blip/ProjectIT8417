# Event Ticketing - IT8417 Group Project

We made a system for two companies that sell event tickets: **Citywide Events** and **Partner Venue**.
Their data is stored in four databases. One dashboard shows everything.

**Open the dashboard:** https://projectit8417-eg3bzpifm6trggqnh3kl55.streamlit.app/

You need an access code. The code and all the logins are in a second README file, **README - Tutor Access**.
We send that file only to the tutor. It is not on GitHub, because everyone can see this page.

## Our group

| Name | Work |
|---|---|
| Khalifa Alhashel | PostgreSQL, pgvector search, dashboard design, Home, Operational data and Find events pages |
| Ahmed Abbas | Databricks, Sales warehouse page, Sync now, online version |
| Rashed Ramadhan | MongoDB, Reviews page and README files |

## The four databases

| Database | Where | What it does |
|---|---|---|
| PostgreSQL | Supabase | Saves customers, events and orders |
| Databricks | Databricks Free Edition | Cleans the data and joins it for charts |
| MongoDB | MongoDB Atlas | Saves reviews, ratings and likes |
| pgvector | Inside PostgreSQL | Finds events by meaning |

## How to open each database

All the emails and passwords are in the Tutor Access file. We made these accounts only for this project.

### 1. PostgreSQL
1. Open https://supabase.com and sign in with our project account.
2. Open our project and click **Table Editor**. Choose the schema `citywide_events` or `partner_venue`.
3. Click **SQL Editor** and try this query:

```sql
SELECT event_name, event_date, review_count, avg_rating FROM citywide_events.event;
```

More queries are in `sql/05_crud_and_queries.sql`.

### 2. Databricks
1. Open the Databricks link from the Tutor Access file and sign in with our project account.
2. Click **SQL Editor**. The first query can be slow, because the warehouse must start.
3. Look at the three schemas in `workspace`: `bronze`, `staging` and `gold`.
4. Try this query:

```sql
SELECT COUNT(*) AS sales, SUM(amount) AS revenue FROM workspace.gold.fact_ticket_sale;
```

More queries are in `etl/sql/analytics.sql`.

### 3. MongoDB
1. Open https://cloud.mongodb.com and sign in with our project account.
2. Open our cluster and click **Browse Collections**.
3. Open the database `event_ticketing`, then the collection `event_reviews`.
4. Try this filter:

```json
{ "category": "Music" }
```

### 4. pgvector
1. It is in the same place as PostgreSQL, so stay in Supabase.
2. The table is `citywide_events.event_embeddings`.
3. In the **SQL Editor**, this query finds the 5 events most similar to event 1 (Summer Jazz Nights):

```sql
SELECT e.event_name, 1 - (v.embedding <=> j.embedding) AS similarity
FROM citywide_events.event_embeddings v
JOIN citywide_events.event_embeddings j ON j.event_id = 1
JOIN citywide_events.event e ON e.event_id = v.event_id
WHERE v.event_id <> 1
ORDER BY v.embedding <=> j.embedding
LIMIT 5;
```

To search with your own words, use the **Find events** page in the dashboard.

## How to use the dashboard

1. Open the link and type the access code.
2. **Home:** click **Check all connections**. You should see four green messages.
3. **Operational data:** see the tables of both companies.
4. **Find events:** search for something, for example `something fun for young kids`. Then buy a ticket.
5. **Sales warehouse:** click **Sync now** and wait about one minute. The new sale appears. Then try the filters.
6. **Reviews:** choose an event, write a review and add a like.

If the page says the app is sleeping, click the button to wake it up and wait a little.

## How the data moves

| Flow | From | To | File |
|---|---|---|---|
| 1 | PostgreSQL | Databricks | `etl/run_etl.py` |
| 2 | PostgreSQL | MongoDB (copy the events) | `mongo/import_events.py` |
| 3 | New data | MongoDB (add reviews and likes) | `mongo/extend_reviews.py` |
| 4 | MongoDB | PostgreSQL (review totals) | `mongo/sync_to_postgres.py` |
| 5 | PostgreSQL | pgvector | `vector/embed_events.py` |
| 6 | pgvector | PostgreSQL (add price, date, venue) | `vector/search_events.py` |
| 7 | All four databases | Dashboard | `app.py` and the `dashboard` folder |

## Folders

| Folder | What is inside |
|---|---|
| `sql` | Makes the PostgreSQL tables and adds the data |
| `etl` | Moves and cleans the data for Databricks |
| `mongo` | MongoDB import, reviews, queries and indexes |
| `vector` | Makes the embeddings and does the search |
| `dashboard` | The pages and the design of the dashboard |
| `docs` | When and how we refresh the warehouse |

## How to run it on your own computer

You need Windows and Python 3.12.

1. Download this project and open the folder in Command Prompt.
2. Install the libraries:

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

3. Make a file called `.streamlit\secrets.toml`. The Tutor Access file shows what to write in it.
4. Start the dashboard:

```
.venv\Scripts\streamlit run app.py
```

## Thank you to

- GSAP, for the animations.
- all-MiniLM-L6-v2 (sentence-transformers), the free model for our search.
