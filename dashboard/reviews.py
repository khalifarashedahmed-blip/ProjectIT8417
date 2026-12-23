"""Reviews page: events imported into MongoDB, with the reviews and likes that exist only there."""
import traceback

import altair as alt
import pandas as pd
import psycopg
import streamlit as st

from crud_and_queries import rating_by_category, top_events
from dashboard.feedback import show_result
from extend_reviews import add_like, add_review
from import_events import SECRETS, mongo_db
from sync_to_postgres import sync_reviews_to_postgres


def list_buyers(event_id):
    """{attendee_id: name} of everyone with a ticket for this event. Only they can review it."""
    with psycopg.connect(SECRETS["postgres"]["url"]) as pg:
        return dict(pg.execute("""SELECT DISTINCT a.attendee_id, a.first_name || ' ' || a.last_name AS name
                                  FROM citywide_events.order_header o
                                  JOIN citywide_events.ticket_type t ON t.ticket_type_id = o.ticket_type_id
                                  JOIN citywide_events.attendee a    ON a.attendee_id = o.attendee_id
                                  WHERE t.event_id = %s ORDER BY name""", (event_id,)).fetchall())


def finish(ok, message):
    """Remember the message and run the page again, so it shows the new data from MongoDB."""
    st.session_state.review_message = (ok, message)
    st.rerun()


def save_review(event_id, attendee_id, name, rating, comment):
    try:
        add_review(event_id, attendee_id, name, rating, comment)
    except ValueError as problem:                # for example an empty comment
        finish(False, f"{problem}.")
    except Exception:
        traceback.print_exc()
        finish(False, "The review could not be saved. Please try again.")
    st.session_state.review_number = st.session_state.get("review_number", 0) + 1   # empties the form
    try:
        sync_reviews_to_postgres()
    except Exception:                            # the review itself is safe in MongoDB
        traceback.print_exc()
        finish(False, "The review is saved in MongoDB, but the totals in PostgreSQL were not updated.")
    finish(True, "Review saved in MongoDB, and the new totals were sent to PostgreSQL.")


def like(event_id):
    try:
        add_like(event_id)
    except Exception:
        traceback.print_exc()
        finish(False, "The like could not be saved. Please try again.")
    finish(True, "Like saved in MongoDB.")


st.title("Reviews")
st.write("The events were imported from PostgreSQL with the same IDs. Reviews, ratings and likes exist only in MongoDB.")

events = mongo_db().event_reviews
names = {e["_id"]: e["name"] for e in events.find({}, {"name": 1}).sort("name")}
event_id = st.selectbox("Event", names, format_func=names.get)
event = events.find_one({"_id": event_id})
reviews = event["reviews"]

if "review_message" in st.session_state:
    show_result(*st.session_state.pop("review_message"))

left, right = st.columns([3, 2], gap="large")
with left:
    st.caption(f"Imported from PostgreSQL: event {event['event_id']} | {event['category']} | "
               f"{event['date']:%d %B %Y} | {event['venue_name']}")
    average = f"{sum(r['rating'] for r in reviews) / len(reviews):.2f} / 5" if reviews else "None yet"
    numbers = st.columns(3)
    numbers[0].metric("Average rating", average)
    numbers[1].metric("Reviews", len(reviews))
    numbers[2].metric("Likes", event["likes"])
    if st.button("Like this event", icon=":material/thumb_up:"):
        like(event_id)

    for number, review in enumerate(sorted(reviews, key=lambda r: r["created_at"], reverse=True)):
        with st.container(key=f"card_review_{number}"):
            st.write(f":material/star: **{review['rating']} / 5** by {review['attendee_name']}")
            st.text(review["comment"])           # plain text, so a comment can't change the page
            st.caption(f"{review['created_at']:%d %B %Y}")

with right:
    st.subheader("Write a review")
    reviewed = {r["attendee_id"] for r in reviews}
    buyers = {i: name for i, name in list_buyers(event_id).items() if i not in reviewed}
    if not buyers:
        st.info("Everyone with a ticket has already reviewed this event.")
    else:
        with st.form(f"review_{event_id}_{st.session_state.get('review_number', 0)}"):
            attendee_id = st.selectbox("Customer with a ticket", buyers, format_func=buyers.get)
            st.caption("Rating")
            stars = st.feedback("stars")         # empty until chosen, so nobody gives 5 stars by accident
            comment = st.text_area("Comment", max_chars=500, placeholder="How was it?")
            if st.form_submit_button("Save review", type="primary", width="stretch"):
                if stars is None:
                    finish(False, "Please choose a rating.")
                save_review(event_id, attendee_id, buyers[attendee_id], stars + 1, comment)   # stars count from 0

st.subheader("Average rating by category")
ratings = pd.DataFrame(rating_by_category(events))
base = alt.Chart(ratings).encode(
    x=alt.X("avg_rating:Q", title="Average rating", scale=alt.Scale(domain=[0, 5]), axis=alt.Axis(tickCount=5)),
    y=alt.Y("category:N", sort=list(ratings["category"]), title=None,
            axis=alt.Axis(labelOverlap=False, ticks=False, domain=False)),
    tooltip=[alt.Tooltip("category", title="Category"), alt.Tooltip("avg_rating", title="Average", format=".2f"),
             alt.Tooltip("review_count", title="Reviews")])
st.altair_chart((base.mark_bar(size=18, color="#f0705f", cornerRadiusEnd=4)
                 + base.mark_text(align="left", dx=6, color="#f9eef6").encode(text=alt.Text("avg_rating:Q", format=".2f")))
                .properties(height=34 * len(ratings) + 60), width="stretch")

st.subheader("Top rated events")
st.caption("Only events with at least 5 reviews, so one single review can't win.")
st.dataframe(pd.DataFrame(top_events(events))[["name", "avg_rating", "review_count", "likes"]], hide_index=True,
             width="stretch", column_config={"name": "Event", "review_count": "Reviews", "likes": "Likes",
                                             "avg_rating": st.column_config.NumberColumn("Average rating", format="%.2f")})
with st.expander("See this event as a MongoDB document"):
    st.json(event)
