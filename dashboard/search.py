"""Search page: find events by meaning (pgvector), then buy a ticket (PostgreSQL)."""
import traceback

import streamlit as st

from dashboard.feedback import play_sound, show_box, show_result
from dashboard.orders import MAX_TICKETS, PAYMENT_METHODS, buy_ticket, list_attendees, list_ticket_types
from search_events import search_events


@st.dialog("Buy a ticket")
def ticket_window(event_id, event_name):
    st.subheader(event_name)
    attendees, tickets = list_attendees(), list_ticket_types(event_id)
    attendee = st.selectbox("Customer", attendees, format_func=attendees.get)
    ticket = st.selectbox("Ticket", tickets, format_func=lambda t: "{} - {} BHD ({} left)".format(*tickets[t]))
    left, right = st.columns(2)
    quantity = left.number_input("How many", 1, MAX_TICKETS)
    payment = right.selectbox("Payment", PAYMENT_METHODS)
    st.metric("Total", f"{tickets[ticket][1] * quantity} BHD")

    if st.button("Buy", type="primary", width="stretch"):
        try:
            order_id, total = buy_ticket(attendee, ticket, quantity, payment)
            show_result(True, f"Order {order_id} saved in PostgreSQL: {quantity} x {tickets[ticket][0]}, {total} BHD.")
        except ValueError as problem:            # something the user can fix, like too many tickets
            show_result(False, str(problem))
        except Exception:
            traceback.print_exc()
            show_result(False, "The order could not be saved. Please try again.")


st.title("Find events")
st.write("Describe what you feel like doing. The search looks for the same **meaning**, not only the same words.")

with st.form("search", border=False):
    box, button = st.columns([5, 1], vertical_alignment="bottom")
    text = box.text_input("What are you looking for?", placeholder="something fun for young kids", max_chars=200)
    searched = button.form_submit_button("Search", type="primary", width="stretch")

if searched and not text.strip():
    show_result(False, "Please type something to search for.")
    st.session_state.pop("results", None)
elif searched:
    with st.spinner("Searching by meaning..."):
        st.session_state.results = search_events(text)
    play_sound(bool(st.session_state.results))   # only for a new search, not when the page runs again

results = st.session_state.get("results")        # remembered, so buying a ticket does not clear them
if results == []:
    show_box(False, "No matching events found. Try different words.")
for event in results or []:
    with st.container(key=f"card_event_{event['event_id']}"):
        details, action = st.columns([5, 1], vertical_alignment="center")
        details.subheader(event["event_name"])
        details.write(event["description"])
        rating = f"{event['avg_rating']} / 5 from {event['review_count']} reviews" if event["review_count"] else "No reviews yet"
        details.caption(f"{event['category']} | {event['event_date']:%d %B %Y} | {event['venue_name']} | "
                        f"From {event['price_from']} BHD | {rating}")
        action.metric("Similarity", f"{event['similarity']:.2f}")
        if action.button("Buy ticket", key=f"buy_{event['event_id']}", width="stretch"):
            ticket_window(event["event_id"], event["event_name"])
