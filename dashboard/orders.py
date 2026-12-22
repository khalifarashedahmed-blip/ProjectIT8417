"""Buying a ticket: writes a new order to PostgreSQL (citywide_events.order_header)."""
import uuid

import psycopg

from embed_events import SECRETS

PAYMENT_METHODS = ["Card", "BenefitPay", "Cash"]
MAX_TICKETS = 10


def list_attendees():
    """{attendee_id: "Name (email)"} for the customer menu."""
    with psycopg.connect(SECRETS["postgres"]["url"]) as pg:
        return dict(pg.execute("""SELECT attendee_id, first_name || ' ' || last_name || ' (' || email || ')'
                                  FROM citywide_events.attendee ORDER BY first_name, last_name""").fetchall())


def list_ticket_types(event_id):
    """{ticket_type_id: (type name, price, tickets left)} for one event."""
    with psycopg.connect(SECRETS["postgres"]["url"]) as pg:
        rows = pg.execute("""SELECT t.ticket_type_id, t.type_name, t.price,
                                    t.capacity - COALESCE(SUM(o.quantity), 0)
                             FROM citywide_events.ticket_type t
                             LEFT JOIN citywide_events.order_header o ON o.ticket_type_id = t.ticket_type_id
                             WHERE t.event_id = %s
                             GROUP BY t.ticket_type_id ORDER BY t.price""", (event_id,)).fetchall()
    return {ticket_id: (name, price, left) for ticket_id, name, price, left in rows}


def buy_ticket(attendee_id, ticket_type_id, quantity, payment_method):
    """Save one order and return its number and total price."""
    if not 1 <= quantity <= MAX_TICKETS or payment_method not in PAYMENT_METHODS:
        raise ValueError("Please check the number of tickets and the payment method")
    with psycopg.connect(SECRETS["postgres"]["url"]) as pg:   # one transaction: all of it is saved, or none
        # FOR UPDATE locks this ticket type, so two people can't both buy the last ticket
        ticket = pg.execute("""SELECT price, capacity FROM citywide_events.ticket_type
                               WHERE ticket_type_id = %s FOR UPDATE""", (ticket_type_id,)).fetchone()
        if ticket is None:
            raise ValueError("This ticket type does not exist")
        price, capacity = ticket
        sold = pg.execute("""SELECT COALESCE(SUM(quantity), 0) FROM citywide_events.order_header
                             WHERE ticket_type_id = %s""", (ticket_type_id,)).fetchone()[0]
        if sold + quantity > capacity:
            raise ValueError(f"Not enough tickets. Left: {capacity - sold}")
        order_id = pg.execute("""INSERT INTO citywide_events.order_header
                                     (attendee_id, ticket_type_id, quantity, payment_method,
                                      box_office_terminal_id, payment_reference)
                                 VALUES (%s, %s, %s, %s, 'WEB', %s) RETURNING order_id""",
                              (attendee_id, ticket_type_id, quantity, payment_method,
                               f"PAY-{uuid.uuid4().hex[:12]}")).fetchone()[0]
    return order_id, price * quantity
